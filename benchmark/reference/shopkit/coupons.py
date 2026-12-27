"""Discount coupons. A coupon id is its code."""

from datetime import date

from .errors import Conflict, ValidationError


class Coupons:
    def __init__(self, store):
        self.store = store

    def create(self, code, kind, value, minimum=0, expires=None, limit=None):
        """`value` is basis points for `percent` coupons and cents for `fixed` ones."""
        code = (code or "").strip().upper()
        if not code:
            raise ValidationError("code is required")
        if kind not in ("percent", "fixed"):
            raise ValidationError("kind must be percent or fixed")
        if not isinstance(value, int) or value <= 0 or (kind == "percent" and value > 10_000):
            raise ValidationError("value is out of range")
        record = {
            "kind": kind,
            "value": value,
            "minimum": minimum,
            "expires": expires.isoformat() if expires else None,
            "limit": limit,
            "used": 0,
        }
        return self.store.insert("coupons", record, record_id=code)

    def check(self, code, amount, today):
        """Return the coupon if it can be used on `amount` cents of goods today."""
        coupon = self.store.get("coupons", code.strip().upper())
        if coupon["expires"] and today > date.fromisoformat(coupon["expires"]):
            raise Conflict(f"coupon {coupon['id']} has expired")
        if amount < coupon["minimum"]:
            raise Conflict(f"coupon {coupon['id']} needs a larger order")
        if coupon["limit"] is not None and coupon["used"] >= coupon["limit"]:
            raise Conflict(f"coupon {coupon['id']} has been used up")
        return coupon

    def record_use(self, code):
        coupon = self.store.get("coupons", code.strip().upper())
        return self.store.update("coupons", coupon["id"], used=coupon["used"] + 1)
