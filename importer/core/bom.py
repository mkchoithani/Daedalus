"""Parts lists (CSV, TSV, XLSX) and KiCad BOM fields (.kicad_sch symbols)."""
from __future__ import annotations

import csv
import io
import re
from collections import OrderedDict
from pathlib import Path

COLUMNS = {
    "item": ["item", "name", "part", "part name", "description", "component", "designation", "title", "value"],
    "qty": ["qty", "quantity", "count", "amount", "pcs", "number", "no. required", "#"],
    "part_number": ["part number", "part no", "part no.", "pn", "p/n", "mpn", "manufacturer part number", "sku",
                    "model", "item number", "lcsc", "lcsc part", "supplier part number", "order code"],
    "price": ["price", "unit price", "cost", "unit cost", "price (usd)", "unit price (usd)", "price each"],
    "link": ["link", "url", "supplier link", "source", "buy", "where to buy", "purchase link", "vendor link"],
    "supplier": ["supplier", "vendor", "manufacturer", "brand", "store"],
    "reference": ["reference", "references", "ref", "refs", "designator", "designators"],
    "footprint": ["footprint", "package"],
}


def _norm(h: str) -> str:
    return re.sub(r"\s+", " ", (h or "").strip().lower())


def map_columns(header: list[str]) -> tuple[dict, list[str]]:
    mapping, used = {}, set()
    for field, names in COLUMNS.items():
        for i, h in enumerate(header):
            if i not in used and _norm(h) in names:
                mapping[field] = i
                used.add(i)
                break
    if "item" not in mapping:  # looser: any header containing a keyword
        for i, h in enumerate(header):
            if i not in used and any(k in _norm(h) for k in ("name", "description", "part")):
                mapping["item"] = i
                used.add(i)
                break
    return mapping, [h for i, h in enumerate(header) if i not in used and h]


def parse_price(s) -> tuple[float | None, str | None]:
    if s is None or s == "":
        return None, None
    if isinstance(s, (int, float)):
        return float(s), None
    cur = {"$": "USD", "€": "EUR", "£": "GBP", "¥": "CNY"}.get(next((c for c in str(s) if c in "$€£¥"), ""), None)
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(s).replace(",", "") if str(s).count(",") and str(s).count(".") else str(s))
    return (float(m.group(0).replace(",", ".")), cur) if m else (None, cur)


def _rows_from(path: Path) -> list[list]:
    ext = path.suffix.lower()
    if ext in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        wb = load_workbook(path, read_only=True, data_only=True)
        rows = []
        for ws in wb.worksheets:  # first sheet with a header we recognise
            rs = [list(r) for r in ws.iter_rows(values_only=True)]
            rs = [r for r in rs if any(c not in (None, "") for c in r)]
            if rs and "item" in map_columns([str(c or "") for c in rs[0]])[0]:
                return [[("" if c is None else c) for c in r] for r in rs]
            rows = rows or rs
        return [[("" if c is None else c) for c in r] for r in rows]
    text = path.read_bytes().decode("utf-8-sig", errors="replace")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel_tab if ext == ".tsv" else csv.excel
    return [r for r in csv.reader(io.StringIO(text), dialect) if any(c.strip() for c in r)]


def read_table(path: Path) -> dict:
    try:
        rows = _rows_from(path)
    except Exception as e:  # noqa: BLE001
        return {"read": False, "error": str(e)}
    if not rows:
        return {"read": False, "error": "empty"}
    # the header is the first of the first 10 rows that maps an item column plus one more
    hi, mapping, unmapped = 0, {}, []
    for k, r in enumerate(rows[:10]):
        mp, um = map_columns([str(c) for c in r])
        if "item" in mp and len(mp) >= 2:
            hi, mapping, unmapped = k, mp, um
            break
    if "item" not in mapping:
        return {"read": False, "error": "no header row with an item/name/description column in the first 10 rows"}
    items, problems = [], []
    for n, r in enumerate(rows[hi + 1:], start=hi + 2):
        get = lambda f: (r[mapping[f]] if f in mapping and mapping[f] < len(r) else "")  # noqa: E731
        name = str(get("item")).strip()
        if not name:
            continue
        it = {"line": n, "item": name}
        q = get("qty")
        if q not in ("", None):
            try:
                it["qty"] = float(q) if not str(q).strip().isdigit() else int(str(q).strip())
            except ValueError:
                problems.append(f"line {n}: quantity {q!r} is not a number")
        else:
            problems.append(f"line {n}: no quantity")
        for f in ("part_number", "link", "supplier", "reference", "footprint"):
            v = str(get(f)).strip()
            if v:
                it[f] = v
        price, cur = parse_price(get("price"))
        if price is not None:
            it["unit_price"] = price
            if cur:
                it["currency"] = cur
        items.append(it)
    return {"read": True, "header_row": hi + 1, "columns": {k: str(rows[hi][v]) for k, v in mapping.items()},
            "unmapped_columns": unmapped, "items": items, "problems": problems,
            "note": "prices as written in the source: unverified, no date"}


# ------------------------------------------------------------------ KiCad

def _sexpr(text: str):
    tokens = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    stack, cur = [], []
    for t in tokens:
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(t[1:-1].replace('\\"', '"') if t.startswith('"') else t)
    return cur


def read_kicad(path: Path) -> dict:
    ext = path.suffix.lower()
    if ext != ".kicad_sch":
        what = {".kicad_pcb": "board layout", ".kicad_pro": "project settings", ".sch": "legacy (KiCad 5) schematic"}
        return {"read": False, "error": f"{what.get(ext, ext)}: only .kicad_sch BOM fields are read for now"}
    try:
        tree = _sexpr(path.read_text(errors="replace"))
    except Exception as e:  # noqa: BLE001
        return {"read": False, "error": f"could not parse: {e}"}
    top = tree[0] if tree and isinstance(tree[0], list) else tree
    groups: "OrderedDict[tuple, dict]" = OrderedDict()
    skipped = 0
    for node in top:
        if not (isinstance(node, list) and node and node[0] == "symbol"):
            continue
        flags = {n[0]: n[1] for n in node if isinstance(n, list) and len(n) == 2 and isinstance(n[1], str)}
        if flags.get("in_bom") == "no":
            skipped += 1
            continue
        props = {n[1]: n[2] for n in node if isinstance(n, list) and len(n) >= 3 and n[0] == "property"}
        ref = props.get("Reference", "?")
        if ref.startswith("#"):  # power symbols and flags
            continue
        extra = {k: v for k, v in props.items() if k not in ("Reference", "Value", "Footprint", "Datasheet", "Description") and v and v != "~"}
        key = (props.get("Value", ""), props.get("Footprint", ""), tuple(sorted(extra.items())))
        g = groups.setdefault(key, {"item": props.get("Value", ""), "footprint": props.get("Footprint", ""),
                                    "references": [], "fields": extra, "lib_id": flags.get("lib_id", "")})
        g["references"].append(ref)
        if props.get("Datasheet") and props.get("Datasheet") != "~":
            g["datasheet"] = props["Datasheet"]
    items = []
    for g in groups.values():
        g["references"] = sorted(set(g["references"]))
        g["qty"] = len(g["references"])
        pn = next((g["fields"][k] for k in g["fields"] if _norm(k) in COLUMNS["part_number"]), None)
        if pn:
            g["part_number"] = pn
        items.append(g)
    return {"read": True, "items": items, "excluded_from_bom": skipped,
            "note": "BOM fields only; nets, footprints placement and sub-sheets not read"}
