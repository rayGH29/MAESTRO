"""Bulk product import from CSV. See docs/specs/import.md."""

import csv
import io
import re

from ..errors import ShopError, ValidationError

REQUIRED = ("sku", "name", "price")


def import_products(catalog, text):
    rows = csv.reader(io.StringIO(text.removeprefix("\ufeff")))
    header = [cell.strip().lower() for cell in next(rows, [])]
    missing = [name for name in REQUIRED if name not in header]
    if missing:
        raise ValidationError(f"missing columns: {', '.join(missing)}")
    result = {"created": 0, "updated": 0, "errors": []}
    seen = set()
    for cells in rows:
        if not any(cell.strip() for cell in cells):
            continue
        row = dict(zip(header, (cell.strip() for cell in cells)))
        try:
            outcome = _import_row(catalog, row, seen)
        except ShopError as error:
            result["errors"].append({"line": rows.line_num, "message": str(error)})
        else:
            result[outcome] += 1
    return result


def _import_row(catalog, row, seen):
    sku = row.get("sku", "").upper()
    name = row.get("name", "")
    if not sku or not name:
        raise ValidationError("sku and name are required")
    if sku in seen:
        raise ValidationError(f"duplicate sku {sku}")
    price = _parse_price(row.get("price", ""))
    weight = row.get("weight", "")
    if weight and not re.fullmatch(r"[0-9]+", weight):
        raise ValidationError("weight must be a whole number of grams")
    category = row.get("category", "")
    if catalog.store.exists("products", sku):
        changes = {"name": name, "price": price}
        if weight:
            changes["weight"] = int(weight)
        if category:
            changes["category"] = category
        catalog.store.update("products", sku, **changes)
        outcome = "updated"
    else:
        catalog.add(sku, name, price, int(weight or 0), category or "general")
        outcome = "created"
    seen.add(sku)
    return outcome


def _parse_price(text):
    match = re.fullmatch(r"([0-9]+)(?:\.([0-9]{1,2}))?", text)
    if not match:
        raise ValidationError("price must look like 12 or 12.50")
    return int(match[1]) * 100 + int((match[2] or "").ljust(2, "0"))
