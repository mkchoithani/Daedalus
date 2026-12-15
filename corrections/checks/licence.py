"""Licence issues from the spec's provenance (docs/import-and-corrections.md: compatible, copyleft, unknown)."""
from __future__ import annotations

import re

from common import finding, git_tracked, load_json
from checks import Context, Skip

CHECKS = ("licence",)
RANK = {"compatible": 0, "copyleft_local_only": 1, "unknown": 2, "incompatible": 3}
COMPATIBLE = re.compile(r"^(MIT|MIT-0|BSD-[0-9]-Clause.*|0BSD|Apache-2\.0|ISC|Zlib|Unlicense|CC0-1\.0|CC-BY-[0-9.]+|"
                        r"CERN-OHL-P-2\.0|BSL-1\.0|PSF-2\.0)$", re.I)
COPYLEFT = re.compile(r"^(A?GPL-[0-9.]+.*|LGPL-[0-9.]+.*|CC-BY-SA-[0-9.]+|CERN-OHL-[SW]-2\.0|MPL-2\.0|EPL-2\.0|"
                      r"TAPR-OHL-1\.0|OSL-3\.0|EUPL-1\.2)$", re.I)
INCOMPATIBLE = re.compile(r"(NC|ND|proprietary|all rights reserved|commercial)", re.I)
ATTRIBUTION = re.compile(r"^(MIT|BSD|Apache|CC-BY|ISC|Zlib|BSL)", re.I)


def classify(spdx: str) -> str:
    s = (spdx or "").strip()
    if not s or s.upper() in ("NOASSERTION", "NONE", "UNKNOWN", "OTHER"):
        return "unknown"
    ids = [x.strip("() ") for x in re.split(r"\s+(?:AND|OR|WITH)\s+", s)]
    if " OR " in s.upper():
        return min((classify(x) for x in ids), key=RANK.get)   # the user may pick the friendliest
    return max((("incompatible" if INCOMPATIBLE.search(x) else "compatible" if COMPATIBLE.match(x)
                 else "copyleft_local_only" if COPYLEFT.match(x) else "unknown") for x in ids), key=RANK.get)


def run(ctx: Context) -> list[dict]:
    prov = ctx.spec.get("provenance")
    if prov is None:
        if ctx.spec_path.name.endswith(".imported.robot.json"):
            return [finding("licence-no-provenance", "error", "licence", "spec", "/provenance",
                            "This design was imported but doesn't say where it came from or under which licence, so "
                            "we can't tell whether its files may be shared or must stay on your machine.", "licence")]
        raise Skip("designed in Daedalus (no provenance)")
    out = []
    lic = prov.get("license", "")
    derived = classify(lic)
    stated = prov.get("license_compat")
    src = prov.get("source_url", "the source")
    if derived in ("unknown", "incompatible"):
        out.append(finding("licence-blocked", "error", "licence", "spec", "/provenance/license",
                           f"The licence of the original design ({lic or 'none found'}) "
                           + ("is not recognised" if derived == "unknown" else "does not allow reuse here")
                           + ". Daedalus must stop and ask you before using its files: check the licence at "
                           f"{src} or ask the authors.", "licence", details=f"license '{lic}' → {derived}"))
    if stated is None:
        out.append(finding("licence-compat-missing", "warning", "licence", "spec", "/provenance/license_compat",
                           f"The design doesn't record whether its files may be kept in this project. Its licence "
                           f"{lic} means: {derived.replace('_', ' ')}.", "licence",
                           field="/provenance/license_compat", after=derived, details=f"license '{lic}' → {derived}"))
    elif RANK.get(stated, 2) < RANK[derived]:
        out.append(finding("licence-compat-wrong", "error", "licence", "spec", "/provenance/license_compat",
                           f"The design is marked '{stated}', but its licence {lic} is {derived.replace('_', ' ')}. "
                           f"Treating it as more open than it is could publish files we may not share.", "licence",
                           field="/provenance/license_compat", before=stated, after=derived,
                           details=f"license '{lic}' → {derived}"))
    eff = max((stated or derived, derived), key=lambda x: RANK.get(x, 2))
    if eff != "compatible":
        paths = [ctx.spec_path.resolve().parent / "source"]
        paths += [ctx.spec_path.resolve().parent / f["path"] for f in prov.get("files", []) if f.get("path")]
        tracked = sorted(set(git_tracked([p for p in paths if p.exists()])))
        if tracked:
            out.append(finding("licence-files-committed", "error", "licence", "spec", "/provenance/files",
                               f"{len(tracked)} file(s) of this {eff.replace('_', ' ')} design are committed to the "
                               f"repository. They must stay only on your machine (git-ignored).", "licence",
                               value=len(tracked), limit=0, unit="files", details=", ".join(tracked[:10])))
    rep = ctx.spec_path.resolve().parent / "import_report.json"
    if rep.exists():
        try:
            notes = " ".join((load_json(rep).get("licence") or {}).get("notes", []))
        except ValueError:
            notes = ""
        if "found nothing" in notes or "no licence" in notes.lower():
            out.append(finding("licence-not-in-source", "warning", "licence", "spec", "/provenance/license",
                               f"The source has no licence file; {lic} was supplied by hand at import. Without a licence "
                               f"a design is formally 'all rights reserved', so confirm the licence with the authors "
                               f"of {src} before sharing anything derived from it.", "licence",
                               details=f"import_report.json: {notes[:200]}"))
    if not prov.get("commit"):
        out.append(finding("licence-not-pinned", "warning", "licence", "spec", "/provenance/commit",
                           "The design isn't pinned to a version (commit, tag or archive), so the corrections can't "
                           "be matched to the exact files they were made from.", "licence"))
    files = prov.get("files", [])
    nohash = [f["path"] for f in files if not f.get("sha256")]
    if nohash:
        out.append(finding("licence-files-unhashed", "info", "licence", "spec", "/provenance/files",
                           f"{len(nohash)} of {len(files)} source files have no checksum, so later changes to them "
                           f"can't be detected.", "licence", value=len(nohash), limit=0, details=", ".join(nohash[:10])))
    if ATTRIBUTION.match(lic or "") and not prov.get("attribution"):
        out.append(finding("licence-attribution", "warning", "licence", "spec", "/provenance/attribution",
                           f"The {lic} licence requires crediting the original authors, but no credit line is "
                           f"recorded. Add the authors' names and copyright line from {src}.", "licence"))
    return out
