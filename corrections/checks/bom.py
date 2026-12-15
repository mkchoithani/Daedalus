"""Parts list (BOM, CSV) against the parts in the spec: missing, extra, quantity mismatch.

The BOM is --bom, else a provenance file of kind 'bom' (looked up next to the spec, in its source/ folder,
then the repo). Spec parts are grouped: motors by catalog id, other parts by label without side and index
(link_thigh_left + link_thigh_right = 2 × link_thigh), or by source.original_label.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

from common import REPO, finding, snake
from checks import Context, Skip

CHECKS = ("bom_vs_spec",)
NAME_COLS = ("label", "part", "name", "item", "description", "component", "part name")
QTY_COLS = ("qty", "quantity", "count", "amount", "pcs", "number")
CONSUMABLE = re.compile(r"\b(screw|bolt|nut|washer|insert|wire|cable|filament|glue|tape|zip|tie|spring pin|grease|"
                        r"heat ?set|standoff|connector|crimp)s?\b", re.I)
SIDE_IDX = re.compile(r"(_(left|right|center|l|r))?(_\d+)?$")


def find_bom(ctx: Context) -> Path | None:
    if ctx.opts.get("bom"):
        return Path(ctx.opts["bom"])
    base = ctx.spec_path.resolve().parent
    for f in (ctx.spec.get("provenance") or {}).get("files", []):
        if f.get("kind") == "bom":
            for root in (base, base / "source", REPO):
                if (root / f["path"]).exists():
                    return root / f["path"]
            ctx.log.append(("bom", f"parts list {f['path']} is listed in provenance but not on this machine"))
    return None


def base_key(label: str) -> str:
    return SIDE_IDX.sub("", label)


def read_bom(path: Path) -> list[dict]:
    if path.suffix.lower() not in (".csv", ".tsv", ".txt"):
        raise Skip(f"parts list {path.name}: only CSV/TSV are read so far")
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t") if text.strip() else csv.excel
    rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    out = []
    for n, r in enumerate(rows, start=2):
        low = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        name = next((low[c] for c in NAME_COLS if low.get(c)), "")
        if not name:
            continue
        q = next((low[c] for c in QTY_COLS if low.get(c)), "1")
        try:
            qty = float(re.sub(r"[^0-9.]", "", q) or 1)
        except ValueError:
            qty = 1.0
        out.append({"line": n, "name": name, "qty": qty, "keys": {snake(v) for v in low.values() if v}})
    return out


def run(ctx: Context) -> list[dict]:
    path = find_bom(ctx)
    if path is None:
        raise Skip("no parts list for this design")
    rows = read_bom(path)
    cat = ctx.catalog
    groups: dict[str, dict] = {}
    for p in ctx.spec.get("parts", []):
        if p.get("actuator"):
            key = "act:" + p["actuator"]
            a = cat.get(p["actuator"], {})
            names = {snake(p["actuator"]), snake(a.get("model", "")), snake(f"{a.get('vendor', '')} {a.get('model', '')}")}
            names |= {snake(w) for w in re.split(r"[ (]", a.get("model", "")) if len(w) >= 4}
        else:
            orig = (p.get("source") or {}).get("original_label")
            key = base_key(snake(orig)) if orig else base_key(p["label"])
            names = {key, p["label"], snake(p.get("name", "")), base_key(snake(p.get("name", "")))}
            names |= {re.sub(r"^(link|part|bracket)_", "", key)}
            if orig:
                names |= {snake(orig)}
        g = groups.setdefault(key, {"labels": [], "names": set(), "layer": p.get("layer")})
        g["labels"].append(p["label"])
        g["names"] |= {n for n in names if n}

    matched: dict[str, float] = {}
    out = []
    for r in rows:
        hit = None
        for key, g in groups.items():
            words = frozenset(base_key(snake(r["name"])).split("_"))
            if r["keys"] & g["names"] or base_key(snake(r["name"])) in g["names"] \
                    or any(frozenset(n.split("_")) == words for n in g["names"]):
                hit = key
                break
        if hit is None and key_contains(r, groups):
            hit = key_contains(r, groups)
        if hit:
            matched[hit] = matched.get(hit, 0) + r["qty"]
        elif not CONSUMABLE.search(r["name"]):
            out.append(finding(f"bom-extra-{snake(r['name'])[:40]}", "warning", "bom", "bom_item",
                               f"line {r['line']}: {r['name']}",
                               f"The parts list has '{r['name']}' (× {r['qty']:g}) but the design has no part like it. "
                               f"Either the design is missing a part or the parts list has a stale line.",
                               "bom_vs_spec", value=r["qty"], limit=0, unit="pcs", details=f"{path.name} line {r['line']}"))
    for key, g in groups.items():
        n = len(g["labels"])
        name = key.split(":", 1)[-1]
        if key not in matched:
            if g["layer"] in ("fasteners",):
                continue
            out.append(finding(f"bom-missing-{name}", "warning", "bom", "part", g["labels"][0],
                               f"The design has {n} × '{name}' ({', '.join(g['labels'][:4])}) but the parts list "
                               f"doesn't, so someone buying from the list would come up short.", "bom_vs_spec",
                               value=0, limit=n, unit="pcs", details=f"{path.name}"))
        elif abs(matched[key] - n) > 1e-9:
            out.append(finding(f"bom-qty-{name}", "warning", "bom", "bom_item", name,
                               f"The parts list says {matched[key]:g} × '{name}' but the design uses {n} "
                               f"({', '.join(g['labels'][:6])}{'…' if n > 6 else ''}).", "bom_vs_spec",
                               value=matched[key], limit=n, unit="pcs", details=f"{path.name}"))
    ctx.log.append(("bom", f"{len(rows)} lines in {path.name}, {len(groups)} part groups in the spec"))
    return out


def key_contains(r, groups):
    """A BOM name that contains a motor model, e.g. 'MyActuator RMD X8-120 motor'."""
    n = snake(r["name"])
    for key, g in groups.items():
        if key.startswith("act:") and any(len(x) >= 5 and x in n for x in g["names"]):
            return key
    return None
