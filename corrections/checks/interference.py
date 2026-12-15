"""Parts that share volume in the built pose, from the text-to-cad tool (`cad run` + `cad model interference`).

Overlaps with a proxy actuator body (a plain cylinder standing in for a motor) are summarised as one info
finding: the proxy is not the real shape, so they say little until the vendor STEP is used.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess

from common import REPO, finding, resolve_asset
from checks import Context, Skip

CHECKS = ("interference",)
MIN_MM3 = 1.0


def run(ctx: Context) -> list[dict]:
    if shutil.which("cad") is None:
        raise Skip("the text-to-cad `cad` tool is not installed")
    mod = resolve_asset(ctx.spec_path, ctx.spec.get("assets", {}).get("cad_module"))
    if mod is None:
        raise Skip("no CAD module for this design")
    if mod.suffix != ".py":
        raise Skip(f"the CAD asset {mod.name} is not a build123d script")
    r = subprocess.run(["cad", "run", str(mod)], capture_output=True, text=True, cwd=REPO, timeout=1200)
    m = re.search(r"\bid:\s*([0-9a-f-]{36})", r.stdout + r.stderr)
    if not m:
        tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["no output"]
        raise Skip(f"the CAD module did not build: {tail[0][:200]}")
    r = subprocess.run(["cad", "model", "interference", m.group(1), "--json"], capture_output=True, text=True,
                       cwd=REPO, timeout=1800)
    line = next((l for l in r.stdout.splitlines() if l.startswith("{")), None)
    if line is None:
        raise Skip("`cad model interference` gave no result")
    res = json.loads(line)

    parts = {p["label"]: p for p in ctx.spec.get("parts", [])}
    adjacent = {frozenset((j.get("parent"), j.get("child"))) for j in ctx.spec.get("joints", [])}
    pairs = {}
    for f in res.get("findings", []):
        if f.get("code") != "overlapping_parts" or len(f.get("refs", [])) != 2:
            continue
        a, b = (x.split("/")[-1] for x in f["refs"])
        pairs[frozenset((a, b))] = max(pairs.get(frozenset((a, b)), 0), float(f.get("value") or 0))
    out, proxy = [], []
    for pair, vol in sorted(pairs.items(), key=lambda kv: -kv[1]):
        if vol < MIN_MM3:
            continue
        a, b = sorted(pair)
        if any((parts.get(x) or {}).get("cad_fidelity") == "proxy" for x in (a, b)):
            proxy.append(f"{a}/{b} {vol:,.0f} mm³")
            continue
        joined = pair in adjacent
        out.append(finding(f"interference-{a}-{b}", "warning" if joined else "error", "collision", "part", a,
                           f"Parts '{a}' and '{b}' overlap by {vol / 1000:,.1f} cm³ in the built pose"
                           + (", where they are joined to each other. If one is meant to sit inside the other (a "
                              "press fit or a bearing in its bore) that's fine; otherwise one needs reshaping."
                              if joined else ". Two solid parts can't occupy the same space: one must move or be "
                              "reshaped before printing."), "interference", value=vol, limit=0, unit="mm3",
                           details=f"cad model interference: {a} ∩ {b}"))
    if proxy:
        out.append(finding("interference-proxy-bodies", "info", "collision", "spec", "/parts",
                           f"{len(proxy)} overlaps involve simple stand-in shapes for motors, not their real bodies. "
                           f"Re-check with the vendor's 3D model before printing.", "interference",
                           value=len(proxy), unit="pairs", details="; ".join(proxy[:12])))
    ctx.log.append(("interference", f"{len(pairs)} overlapping pairs ({len(proxy)} with proxy bodies)"))
    return out
