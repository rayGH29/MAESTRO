"""Order totals. See docs/specs/pricing.md for the order in which discounts apply."""

from .errors import ValidationError
from .money import basis_points

BULK = ((50, 1000), (10, 500))
LOYALTY = {"gold": 500, "silver": 200, "standard": 0}
TAX = {"EU": 2000, "UK": 2000, "US": 700, "NONE": 0}


class Pricing:
    def __init__(self, coupons):
        self.coupons = coupons

    def quote(self, lines, region, tier="standard", coupon=None, today=None):
        if region not in TAX:
            raise ValidationError(f"unknown region {region}")
        subtotal = sum(line["unit_price"] * line["quantity"] for line in lines)
        bulk = sum(self._bulk_discount(line) for line in lines)
        goods = subtotal - bulk

        coupon_discount = 0
        if coupon:
            details = self.coupons.check(coupon, goods, today)
            if details["kind"] == "percent":
                coupon_discount = basis_points(goods, details["value"])
            else:
                coupon_discount = min(details["value"], goods)
        goods -= coupon_discount

        loyalty = basis_points(goods, LOYALTY[tier])
        goods -= loyalty
        tax = basis_points(goods, TAX[region])
        return {
            "subtotal": subtotal,
            "bulk_discount": bulk,
            "coupon_discount": coupon_discount,
            "loyalty_discount": loyalty,
            "tax": tax,
            "total": goods + tax,
        }

    @staticmethod
    def _bulk_discount(line):
        for minimum, points in BULK:
            if line["quantity"] >= minimum:
                return basis_points(line["unit_price"] * line["quantity"], points)
        return 0
