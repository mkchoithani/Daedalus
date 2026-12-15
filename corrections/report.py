# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Write a Markdown corrections report to send upstream: what was wrong, the evidence, the proposed fix.

    uv run corrections/report.py imports/<id>/corrections.json              # -> imports/<id>/corrections.md
    uv run corrections/report.py corrections.json --spec <spec> --out report.md --include-rejected

The spec (default: the corrections file's source_spec) gives the design's name and its provenance, which
the report credits. Rejected corrections are left out unless --include-rejected.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import REPO, load_json, rel  # noqa: E402

SEV = {"error": "Must fix", "warning": "Should fix", "info": "Worth knowing"}
CHECK_NAMES = {"validate": "Daedalus spec validator", "naming": "naming conventions", "kinematics": "joint tree",
               "assets": "asset files", "mass": "mass check", "sizing": "torque sizing (engine/sizing)",
               "sim_load": "MuJoCo load", "sim_sweep": "MuJoCo joint sweep", "sim_hold": "MuJoCo hold test",
               "sim_stand": "MuJoCo stand test", "sim_model": "MuJoCo model", "interference": "CAD interference",
               "bom_vs_spec": "parts list vs design", "licence": "licence"}


def fmt(v) -> str:
    if v is None:
        return "*(none)*"
    return f"`{json.dumps(v, ensure_ascii=False)}`"


def render(corr: dict, spec: dict | None, include_rejected=False) -> str:
    cs = [c for c in corr.get("corrections", []) if include_rejected or c.get("status") != "rejected"]
    name = (spec or {}).get("name") or (spec or {}).get("id") or corr.get("source_spec", "this design")
    prov = (spec or {}).get("provenance") or {}
    L = [f"# Corrections to {name}", ""]
    if prov:
        credit = prov.get("attribution") or "the original authors"
        L += [f"**Original design:** {credit}, from <{prov.get('source_url', '?')}>"
              + (f" at `{prov['commit']}`" if prov.get("commit") else "")
              + f", licensed {prov.get('license', 'unknown')}. All credit for the design is theirs; this report "
              "only lists issues found when checking it, so they can be fixed upstream if useful.", ""]
    L += [f"Checked with [Daedalus](https://github.com/mkchoithani/Daedalus) (MIT): spec validator, torque sizing, "
          "MuJoCo simulation, CAD interference, parts list and licence checks. Numbers come from those tools; "
          "each item says which.", ""]
    counts = {s: sum(c["severity"] == s for c in cs) for s in SEV}
    L += ["| Severity | Count |", "|---|---|"] + [f"| {SEV[s]} ({s}) | {n} |" for s, n in counts.items()] + [""]
    if not cs:
        L += ["No issues found.", ""]
    for sev in SEV:
        group = [c for c in cs if c["severity"] == sev]
        if not group:
            continue
        L += [f"## {SEV[sev]}", ""]
        for c in group:
            t = c["target"]
            L += [f"### {t['kind'].replace('_', ' ').title()} `{t['ref']}`: {c['category']}", ""]
            L += [c["reason"], ""]
            ev = c.get("evidence") or {}
            bits = []
            if "value" in ev:
                bits.append(f"measured **{ev['value']:g}**" + (f" {ev['unit']}" if ev.get("unit") else ""))
            if "limit" in ev:
                bits.append(f"limit **{ev['limit']:g}**")
            L.append(f"- **Evidence** ({CHECK_NAMES.get(ev.get('check'), ev.get('check', '?'))}): "
                     + ("; ".join(bits) if bits else "see details"))
            if ev.get("details"):
                L.append(f"  - {ev['details']}")
            if "after" in c and c.get("field"):
                L.append(f"- **Proposed fix:** set `{c['field']}` from {fmt(c.get('before'))} to {fmt(c['after'])}")
            else:
                L.append("- **Proposed fix:** none automatic; needs a designer's decision")
            status = c["status"] + (f" by {c['decided_by']}" if c.get("decided_by") else "")
            L.append(f"- **Status:** {status} · id `{c['id']}`")
            if c.get("note"):
                L.append(f"- **Note:** {c['note']}")
            L.append("")
    return "\n".join(L).rstrip() + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("corrections", type=Path)
    ap.add_argument("--spec", type=Path, help="the imported spec (default: source_spec in the corrections file)")
    ap.add_argument("--out", type=Path, help="Markdown file (default: corrections.md next to the corrections file)")
    ap.add_argument("--include-rejected", action="store_true")
    a = ap.parse_args(argv)
    corr = load_json(a.corrections)
    sp = a.spec or (REPO / corr["source_spec"] if not Path(corr["source_spec"]).is_absolute() else Path(corr["source_spec"]))
    spec = load_json(sp) if sp and Path(sp).exists() else None
    out = a.out or a.corrections.with_name(a.corrections.name.replace(".json", ".md"))
    out.write_text(render(corr, spec, a.include_rejected))
    print(f"wrote {rel(out)}")
    lc = ((spec or {}).get("provenance") or {}).get("license_compat")
    if lc and lc != "compatible":
        print(f"note: this design is {lc}; keep this report and its corrections file out of git unless they "
              "contain none of the original's material")


if __name__ == "__main__":
    main()
