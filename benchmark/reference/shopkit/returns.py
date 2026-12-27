"""Returns of shipped orders. See docs/specs/returns.md."""

from datetime import datetime, timedelta

from .errors import Conflict, ValidationError
from .money import format_cents, round_half_up

WINDOW = timedelta(days=30)


class Returns:
    def __init__(self, app):
        self.app = app
        self.store = app.store

    def open(self, order_id, items, reason):
        order = self.app.orders.get(order_id)
        if not items or not isinstance(items, dict):
            raise ValidationError("items are required")
        if not isinstance(reason, str) or not reason.strip():
            raise ValidationError("reason is required")
        ordered = {line["sku"]: line["quantity"] for line in order["lines"]}
        clean = {}
        for sku, quantity in items.items():
            sku = sku.strip().upper()
            if sku not in ordered:
                raise ValidationError(f"{sku} is not in {order_id}")
            if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
                raise ValidationError("quantity must be a positive integer")
            clean[sku] = clean.get(sku, 0) + quantity
        if order["status"] != "shipped":
            raise Conflict(f"{order_id} is {order['status']}")
        shipped = datetime.fromisoformat(order["shipped_at"]).date()
        if self.app.clock().date() - shipped > WINDOW:
            raise Conflict("the return window has closed")
        claimed = self._quantities(order_id, "requested", "approved")
        for sku, quantity in clean.items():
            if claimed.get(sku, 0) + quantity > ordered[sku]:
                raise Conflict(f"too many {sku} returned")
        return self.store.insert(
            "returns",
            {
                "order_id": order_id,
                "items": clean,
                "reason": reason.strip().lower(),
                "status": "requested",
                "refund": None,
            },
        )

    def get(self, return_id):
        return self.store.get("returns", return_id)

    def list(self, order_id=None):
        return self.store.find("returns", **({"order_id": order_id} if order_id else {}))

    def approve(self, return_id):
        record = self._require_requested(return_id)
        order = self.app.orders.get(record["order_id"])
        amount = self._refund_amount(order, record)
        self.app.payments.refund(order["id"], amount, key=f"return:{return_id}")
        if record["reason"] != "damaged":
            for sku, quantity in record["items"].items():
                self.app.inventory.receive(sku, quantity)
        self.app.customers.add_spend(order["customer_id"], -amount)
        record = self.store.update("returns", return_id, status="approved", refund=amount)
        customer = self.app.customers.get(order["customer_id"])
        self.app.notifications.queue(
            customer["email"],
            "return_approved",
            name=customer["name"],
            amount=format_cents(amount),
            return_id=return_id,
        )
        self.app.events.publish("return.approved", return_id=return_id)
        return record

    def reject(self, return_id):
        self._require_requested(return_id)
        return self.store.update("returns", return_id, status="rejected")

    def _require_requested(self, return_id):
        record = self.get(return_id)
        if record["status"] != "requested":
            raise Conflict(f"{return_id} is {record['status']}")
        return record

    def _quantities(self, order_id, *statuses):
        totals = {}
        for record in self.list(order_id):
            if record["status"] in statuses:
                for sku, quantity in record["items"].items():
                    totals[sku] = totals.get(sku, 0) + quantity
        return totals

    def _refund_amount(self, order, record):
        after = self._quantities(order["id"], "approved")
        for sku, quantity in record["items"].items():
            after[sku] = after.get(sku, 0) + quantity
        if all(after.get(line["sku"], 0) == line["quantity"] for line in order["lines"]):
            return self.app.payments.balance(order["id"])
        prices = {line["sku"]: line["unit_price"] for line in order["lines"]}
        returned = sum(prices[sku] * quantity for sku, quantity in record["items"].items())
        subtotal = order["quote"]["subtotal"]
        if not subtotal:
            return 0
        amount = round_half_up(order["quote"]["total"] * returned, subtotal)
        return min(amount, self.app.payments.balance(order["id"]))
