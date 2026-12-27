"""Sales report. See docs/specs/reports.md."""

from datetime import datetime

from ..errors import ValidationError
from ..money import round_half_up

COUNTED = ("paid", "shipped")


def sales_report(app, start, end):
    if start > end:
        raise ValidationError("start must not be after end")
    orders = [
        order
        for order in app.orders.list()
        if order["status"] in COUNTED
        and start <= datetime.fromisoformat(order["placed_at"]).date() <= end
    ]
    days, products = {}, {}
    for order in orders:
        day = datetime.fromisoformat(order["placed_at"]).date().isoformat()
        entry = days.setdefault(day, {"date": day, "orders": 0, "revenue": 0})
        entry["orders"] += 1
        entry["revenue"] += order["quote"]["total"]
        for line in order["lines"]:
            product = products.setdefault(
                line["sku"], {"sku": line["sku"], "units": 0, "gross": 0}
            )
            product["units"] += line["quantity"]
            product["gross"] += line["quantity"] * line["unit_price"]
    revenue = sum(order["quote"]["total"] for order in orders)
    return {
        "orders": len(orders),
        "revenue": revenue,
        "tax": sum(order["quote"]["tax"] for order in orders),
        "average_order": round_half_up(revenue, len(orders)) if orders else 0,
        "days": [days[day] for day in sorted(days)],
        "top_products": sorted(
            products.values(), key=lambda item: (-item["units"], -item["gross"], item["sku"])
        )[:5],
    }
