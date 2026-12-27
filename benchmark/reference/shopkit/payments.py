"""Captures and refunds against orders."""

from .errors import Conflict, ValidationError


class Payments:
    def __init__(self, store):
        self.store = store

    def capture(self, order_id, amount, key):
        return self._record("capture", order_id, amount, key)

    def refund(self, order_id, amount, key):
        existing = self._existing(key, "refund", order_id, amount)
        if existing:
            return existing
        if amount > self.balance(order_id):
            raise Conflict("refund is larger than the captured balance")
        return self._record("refund", order_id, amount, key)

    def balance(self, order_id):
        """Captured minus refunded."""
        total = 0
        for payment in self.store.find("payments", order_id=order_id):
            total += payment["amount"] if payment["kind"] == "capture" else -payment["amount"]
        return total

    def _existing(self, key, kind, order_id, amount):
        matches = self.store.find("payments", key=key)
        if not matches:
            return None
        payment = matches[0]
        if (payment["kind"], payment["order_id"], payment["amount"]) != (kind, order_id, amount):
            raise Conflict(f"key {key} was already used for a different payment")
        return payment

    def _record(self, kind, order_id, amount, key):
        if not isinstance(amount, int) or amount < 0:
            raise ValidationError("amount must be a non-negative number of cents")
        if not key:
            raise ValidationError("key is required")
        existing = self._existing(key, kind, order_id, amount)
        if existing:
            return existing
        return self.store.insert(
            "payments", {"kind": kind, "order_id": order_id, "amount": amount, "key": key}
        )
