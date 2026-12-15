"""Licence detection: find licence files and metadata, map them to SPDX ids and to `license_compat`.

`license_compat` (spec provenance) says whether the source's files may be committed to MIT Daedalus:
  compatible          permissive (MIT, BSD, Apache-2.0, CC BY, ...): may be committed with attribution
  copyleft_local_only GPL, LGPL, AGPL, CC BY-SA, CERN-OHL-S/W, MPL: files stay in a git-ignored folder
  incompatible        non-commercial or no-derivatives terms: never committed, ask the user
  unknown             nothing found or nothing recognised: stop and ask the user
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

COMPAT = {
    "MIT": "compatible", "MIT-0": "compatible", "BSD-2-Clause": "compatible", "BSD-3-Clause": "compatible",
    "Apache-2.0": "compatible", "ISC": "compatible", "Zlib": "compatible", "BSL-1.0": "compatible",
    "Unlicense": "compatible", "CC0-1.0": "compatible", "CC-BY-4.0": "compatible", "CC-BY-3.0": "compatible",
    "CERN-OHL-P-2.0": "compatible", "PSF-2.0": "compatible",
    "GPL-2.0-only": "copyleft_local_only", "GPL-2.0-or-later": "copyleft_local_only",
    "GPL-3.0-only": "copyleft_local_only", "GPL-3.0-or-later": "copyleft_local_only",
    "LGPL-2.1-only": "copyleft_local_only", "LGPL-2.1-or-later": "copyleft_local_only",
    "LGPL-3.0-only": "copyleft_local_only", "LGPL-3.0-or-later": "copyleft_local_only",
    "AGPL-3.0-only": "copyleft_local_only", "AGPL-3.0-or-later": "copyleft_local_only",
    "MPL-2.0": "copyleft_local_only", "EPL-2.0": "copyleft_local_only",
    "CC-BY-SA-4.0": "copyleft_local_only", "CC-BY-SA-3.0": "copyleft_local_only",
    "CERN-OHL-S-2.0": "copyleft_local_only", "CERN-OHL-W-2.0": "copyleft_local_only",
    "TAPR-OHL-1.0": "copyleft_local_only",
    "CC-BY-NC-4.0": "incompatible", "CC-BY-NC-SA-4.0": "incompatible", "CC-BY-ND-4.0": "incompatible",
    "CC-BY-NC-ND-4.0": "incompatible", "CC-BY-NC-3.0": "incompatible", "CC-BY-NC-SA-3.0": "incompatible",
}
RANK = {"compatible": 0, "copyleft_local_only": 1, "incompatible": 2, "unknown": 3}

# Short names found in metadata (package.xml, debian/copyright, pyproject, package.json) -> SPDX
ALIASES = {
    "mit": "MIT", "mit license": "MIT", "expat": "MIT",
    "bsd": "BSD-3-Clause", "bsd-3": "BSD-3-Clause", "bsd 3-clause": "BSD-3-Clause", "bsd-3-clause": "BSD-3-Clause",
    "bsd-2": "BSD-2-Clause", "bsd-2-clause": "BSD-2-Clause", "bsd 2-clause": "BSD-2-Clause",
    "apache": "Apache-2.0", "apache-2": "Apache-2.0", "apache-2.0": "Apache-2.0", "apache 2.0": "Apache-2.0",
    "apache license 2.0": "Apache-2.0", "apache license, version 2.0": "Apache-2.0", "apachev2": "Apache-2.0",
    "gpl": "GPL-3.0-only", "gpl-3": "GPL-3.0-only", "gpl-3.0": "GPL-3.0-only", "gplv3": "GPL-3.0-only",
    "gpl-3+": "GPL-3.0-or-later", "gpl-3.0+": "GPL-3.0-or-later", "gplv3+": "GPL-3.0-or-later",
    "gpl-2": "GPL-2.0-only", "gpl-2.0": "GPL-2.0-only", "gplv2": "GPL-2.0-only", "gpl-2+": "GPL-2.0-or-later",
    "lgpl": "LGPL-3.0-only", "lgpl-3": "LGPL-3.0-only", "lgpl-3.0": "LGPL-3.0-only", "lgplv3": "LGPL-3.0-only",
    "lgpl-2.1": "LGPL-2.1-only", "lgplv2.1": "LGPL-2.1-only", "agpl-3.0": "AGPL-3.0-only", "agplv3": "AGPL-3.0-only",
    "mpl-2.0": "MPL-2.0", "isc": "ISC", "zlib": "Zlib", "unlicense": "Unlicense", "cc0": "CC0-1.0",
    "cc-by-4.0": "CC-BY-4.0", "cc by 4.0": "CC-BY-4.0", "cc-by-sa-4.0": "CC-BY-SA-4.0", "cc by-sa 4.0": "CC-BY-SA-4.0",
    "cc-by-nc-4.0": "CC-BY-NC-4.0", "cc-by-nc-sa-4.0": "CC-BY-NC-SA-4.0",
    "cern-ohl-s-2.0": "CERN-OHL-S-2.0", "cern-ohl-w-2.0": "CERN-OHL-W-2.0", "cern-ohl-p-2.0": "CERN-OHL-P-2.0",
}

LICENCE_FILE = re.compile(r"^(licen[cs]e|copying|copyright|unlicense)([._-].*)?$", re.I)


def spdx_from_name(name: str) -> str | None:
    """Map a short licence name from metadata to SPDX; None if not recognised."""
    n = name.strip().strip("\"'").strip()
    if n in COMPAT:
        return n
    key = n.lower().replace("_", "-")
    if key in ALIASES:
        return ALIASES[key]
    for k, v in COMPAT.items():  # SPDX ids in other case
        if k.lower() == key:
            return k
    return None


def spdx_from_text(text: str) -> str | None:
    """Recognise a full licence text by its distinctive phrases."""
    t = re.sub(r"\s+", " ", text).lower()
    if "gnu affero general public license" in t:
        return "AGPL-3.0-only"
    if "gnu lesser general public license" in t or "gnu library general public license" in t:
        return "LGPL-2.1-only" if "version 2.1" in t else "LGPL-3.0-only"
    if "gnu general public license" in t:
        if "version 3" in t:
            return "GPL-3.0-only"
        if "version 2" in t:
            return "GPL-2.0-only"
        return "GPL-3.0-only"
    if "mozilla public license" in t and "2.0" in t:
        return "MPL-2.0"
    if "apache license" in t and "version 2.0" in t:
        return "Apache-2.0"
    if "cern open hardware licence" in t or "cern-ohl" in t:
        if "strongly reciprocal" in t or "cern-ohl-s" in t:
            return "CERN-OHL-S-2.0"
        if "weakly reciprocal" in t or "cern-ohl-w" in t:
            return "CERN-OHL-W-2.0"
        if "permissive" in t or "cern-ohl-p" in t:
            return "CERN-OHL-P-2.0"
    if "creative commons" in t or "creativecommons.org" in t:
        nc, nd, sa = "noncommercial" in t or "by-nc" in t, "noderivatives" in t or "noderivs" in t or "by-nd" in t or "nc-nd" in t, "sharealike" in t or "by-sa" in t
        ver = "3.0" if ("3.0" in t and "4.0" not in t) else "4.0"
        if "cc0" in t or "public domain dedication" in t:
            return "CC0-1.0"
        if nc and sa:
            return f"CC-BY-NC-SA-{ver}"
        if nc and nd:
            return f"CC-BY-NC-ND-{ver}"
        if nc:
            return f"CC-BY-NC-{ver}"
        if nd:
            return f"CC-BY-ND-{ver}"
        if sa:
            return f"CC-BY-SA-{ver}"
        if "attribution" in t:
            return f"CC-BY-{ver}"
    if "permission is hereby granted, free of charge" in t:
        return "MIT"
    if "redistribution and use in source and binary forms" in t:
        return "BSD-3-Clause" if ("neither the name" in t or "names of its contributors" in t) else "BSD-2-Clause"
    if "permission to use, copy, modify, and/or distribute this software for any purpose" in t:
        return "ISC"
    if "this is free and unencumbered software released into the public domain" in t:
        return "Unlicense"
    if "boost software license" in t:
        return "BSL-1.0"
    return None


@dataclass
class Finding:
    file: str
    how: str  # licence_text | package_xml | debian_copyright | pyproject | package_json | spdx_header
    found: str  # as written in the source
    spdx: str | None


@dataclass
class LicenceResult:
    spdx: str | None
    compat: str
    findings: list[Finding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_json(self) -> dict:
        return {
            "spdx": self.spdx, "license_compat": self.compat, "notes": self.notes,
            "findings": [f.__dict__ for f in self.findings],
        }


def _read(p: Path, limit: int = 200_000) -> str:
    try:
        return p.read_bytes()[:limit].decode("utf-8", errors="replace")
    except OSError:
        return ""


def detect(root: Path) -> LicenceResult:
    """Look for licence evidence under `root` (top level, plus metadata files anywhere)."""
    findings: list[Finding] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or any(part.startswith(".") for part in p.relative_to(root).parts):
            continue
        rel = str(p.relative_to(root))
        depth = len(p.relative_to(root).parts)
        name = p.name
        if LICENCE_FILE.match(name) and depth <= 2 and not (p.parent.name == "debian" and name == "copyright"):
            txt = _read(p)
            findings.append(Finding(rel, "licence_text", txt.strip().splitlines()[0][:120] if txt.strip() else "", spdx_from_text(txt)))
        elif name == "package.xml":
            for m in re.finditer(r"<license[^>]*>([^<]+)</license>", _read(p)):
                findings.append(Finding(rel, "package_xml", m.group(1), spdx_from_name(m.group(1))))
        elif name == "copyright" and p.parent.name == "debian":
            for m in re.finditer(r"^License:\s*(.+)$", _read(p), re.M):
                findings.append(Finding(rel, "debian_copyright", m.group(1).strip(), spdx_from_name(m.group(1).split()[0])))
        elif name == "pyproject.toml":
            m = re.search(r"^license\s*=\s*(?:\{\s*text\s*=\s*)?\"([^\"]+)\"", _read(p), re.M)
            if m:
                findings.append(Finding(rel, "pyproject", m.group(1), spdx_from_name(m.group(1))))
        elif name == "package.json" and depth <= 2:
            try:
                lic = json.loads(_read(p)).get("license")
            except (ValueError, AttributeError):
                lic = None
            if isinstance(lic, str):
                findings.append(Finding(rel, "package_json", lic, spdx_from_name(lic)))
        elif name.lower() in ("readme.md", "readme.rst", "readme.txt", "readme") and depth == 1:
            m = re.search(r"SPDX-License-Identifier:\s*([A-Za-z0-9.+-]+)", _read(p))
            if m:
                findings.append(Finding(rel, "spdx_header", m.group(1), spdx_from_name(m.group(1))))
    return decide(findings)


def decide(findings: list[Finding], override: str | None = None) -> LicenceResult:
    notes: list[str] = []
    if override:
        spdx = spdx_from_name(override) or override
        compat = COMPAT.get(spdx, "unknown")
        notes.append(f"licence given with --license {override} (confirmed by the user); detection found "
                     f"{sorted({f.spdx or f.found for f in findings}) or 'nothing'}")
        return LicenceResult(spdx, compat, findings, notes)
    known = [f for f in findings if f.spdx]
    unrecognised = [f for f in findings if not f.spdx]
    for f in unrecognised:
        notes.append(f"{f.file}: licence not recognised ({f.found!r})")
    if not known:
        return LicenceResult(None, "unknown", findings, notes or ["no licence file or licence metadata found"])
    ids = sorted({f.spdx for f in known})
    worst = max(ids, key=lambda s: RANK[COMPAT.get(s, "unknown")])
    compat = COMPAT.get(worst, "unknown")
    if len(ids) > 1:
        notes.append(f"several licences found {ids}; the most restrictive ({worst}) decides what may be committed")
    if unrecognised and compat == "compatible":
        # a file we could not read might be more restrictive: do not commit on partial evidence
        notes.append("some licence evidence was not recognised, so the source is treated as unknown until the user confirms")
        compat = "unknown"
    return LicenceResult(worst, compat, findings, notes)
