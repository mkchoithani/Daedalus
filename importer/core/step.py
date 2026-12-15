"""STEP reader. Always: a text scan of PRODUCT and assembly-usage entities (part names, assembly tree,
instance counts), no CAD kernel needed. Optional (--step-geometry): build123d reads the shapes for
labels, volumes and bounding boxes."""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

ENTITY = re.compile(r"#(\d+)\s*=\s*([A-Z_0-9]+)\s*\((.*?)\)\s*;", re.S)


def _str_args(args: str) -> list[str]:
    return [s.replace("''", "'") for s in re.findall(r"'((?:[^']|'')*)'", args)]


def _refs(args: str) -> list[int]:
    return [int(x) for x in re.findall(r"#(\d+)", args)]


def scan(path: Path) -> dict:
    text = path.read_bytes().decode("latin-1")
    head = re.search(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']+)'", text)
    ents = {int(i): (t, a) for i, t, a in ENTITY.findall(text)}
    products = {i: _str_args(a) for i, (t, a) in ents.items() if t == "PRODUCT"}
    # PRODUCT_DEFINITION -> PRODUCT_DEFINITION_FORMATION -> PRODUCT
    pdf_to_prod = {i: _refs(a)[0] for i, (t, a) in ents.items() if t.startswith("PRODUCT_DEFINITION_FORMATION") and _refs(a)}
    pd_to_prod = {}
    for i, (t, a) in ents.items():
        if t == "PRODUCT_DEFINITION":
            r = _refs(a)
            if r and r[0] in pdf_to_prod:
                pd_to_prod[i] = pdf_to_prod[r[0]]

    def pname(pd: int) -> str:
        p = products.get(pd_to_prod.get(pd, -1), [])
        return (p[1] if len(p) > 1 and p[1] else p[0]) if p else f"#{pd}"

    usages = []
    for i, (t, a) in ents.items():
        if t == "NEXT_ASSEMBLY_USAGE_OCCURRENCE":
            r = _refs(a)
            s = _str_args(a)
            if len(r) >= 2:
                usages.append({"parent": pname(r[0]), "child": pname(r[1]), "instance": s[0] if s else ""})
    counts = Counter(u["child"] for u in usages)
    children = {u["child"] for u in usages}
    names = [(p[1] if len(p) > 1 and p[1] else p[0]) for p in products.values() if p]
    parts = sorted(n for n in set(names) if n not in {u["parent"] for u in usages})
    return {
        "read": True,
        "schema": head.group(1) if head else None,
        "products": len(products),
        "assemblies": sorted({u["parent"] for u in usages}),
        "roots": sorted(set(names) - children) if usages else names[:1],
        "parts": [{"name": n, "instances": counts.get(n, 1)} for n in parts],
        "entities": len(ents),
    }


def geometry(path: Path) -> dict:
    """Labels, volumes (mm³) and bounding boxes (mm) of the top-level children, via build123d."""
    try:
        from build123d import import_step
    except ImportError:
        return {"read": False, "error": "build123d not installed (uv run --with build123d ...)"}
    try:
        shape = import_step(str(path))
    except Exception as e:  # noqa: BLE001
        return {"read": False, "error": f"build123d could not read it: {e}"}
    kids = list(getattr(shape, "children", []) or []) or [shape]
    out = []
    for k in kids:
        bb = k.bounding_box()
        out.append({"label": getattr(k, "label", "") or "", "volume_mm3": round(float(k.volume), 1),
                    "bbox_mm": [round(bb.min.X, 2), round(bb.min.Y, 2), round(bb.min.Z, 2),
                                round(bb.max.X, 2), round(bb.max.Y, 2), round(bb.max.Z, 2)]})
    return {"read": True, "children": out}
