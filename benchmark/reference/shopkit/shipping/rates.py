"""Shipping options for a set of order lines. See docs/specs/shipping.md."""

from ..errors import ValidationError

ZONES = {"domestic": (500, 100), "europe": (1200, 250), "world": (2500, 600)}
FREE_FROM = 10_000
MAX_WEIGHT = 30_000
EXPRESS_LIMIT = 10_000


def shipping_options(catalog, lines, zone):
    if zone not in ZONES:
        raise ValidationError(f"unknown zone {zone}")
    if not lines:
        raise ValidationError("lines are required")
    weight = sum(catalog.get(line["sku"])["weight"] * line["quantity"] for line in lines)
    value = sum(line["unit_price"] * line["quantity"] for line in lines)
    if weight > MAX_WEIGHT:
        return []
    base, per_step = ZONES[zone]
    steps = -(-max(0, weight - 1000) // 500)
    standard = base + steps * per_step
    free = zone == "domestic" and value >= FREE_FROM
    options = [{"service": "standard", "price": 0 if free else standard}]
    if weight <= EXPRESS_LIMIT and zone != "world":
        options.append({"service": "express", "price": standard * 2 + 300})
    return sorted(options, key=lambda option: (option["price"], option["service"]))
