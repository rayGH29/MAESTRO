"""Order lifecycle: draft -> placed -> paid -> shipped, or cancelled before shipping."""

from .errors import Conflict, ValidationError
from .money import format_cents


class Orders:
    def __init__(self, app):
        self.app = app
        self.store = app.store

    def create(self, customer_id, region, coupon=None):
        self.app.customers.get(customer_id)
        record = {
            "customer_id": customer_id,
            "region": region,
            "coupon": coupon,
            "lines": [],
            "status": "draft",
            "quote": None,
            "placed_at": None,
            "shipped_at": None,
        }
        return self.store.insert("orders", record)

    def get(self, order_id):
        return self.store.get("orders", order_id)

    def list(self, **criteria):
        return self.store.find("orders", **criteria)

    def add_line(self, order_id, sku, quantity):
        order = self._require(order_id, "draft")
        product = self.app.catalog.get(sku)
        if not product["active"]:
            raise Conflict(f"{product['id']} is not for sale")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
            raise ValidationError("quantity must be a positive integer")
        lines = order["lines"]
        for line in lines:
            if line["sku"] == product["id"]:
                line["quantity"] += quantity
                break
        else:
            lines.append(
                {"sku": product["id"], "quantity": quantity, "unit_price": product["price"]}
            )
        return self.store.update("orders", order_id, lines=lines)

    def quote(self, order_id):
        order = self.get(order_id)
        return self.app.pricing.quote(
            order["lines"],
            order["region"],
            tier=self.app.customers.tier(order["customer_id"]),
            coupon=order["coupon"],
            today=self.app.clock().date(),
        )

    def place(self, order_id):
        order = self._require(order_id, "draft")
        if not order["lines"]:
            raise ValidationError("an order needs at least one line")
        quote = self.quote(order_id)
        reserved = []
        try:
            for line in order["lines"]:
                self.app.inventory.reserve(line["sku"], line["quantity"])
                reserved.append(line)
        except Conflict:
            for line in reserved:
                self.app.inventory.release(line["sku"], line["quantity"])
            raise
        if order["coupon"]:
            self.app.coupons.record_use(order["coupon"])
        order = self.store.update(
            "orders",
            order_id,
            status="placed",
            quote=quote,
            placed_at=self.app.clock().isoformat(),
        )
        self._notify(order, "order_placed", total=format_cents(quote["total"]))
        self.app.events.publish("order.placed", order_id=order_id)
        return order

    def pay(self, order_id, key):
        order = self._require(order_id, "placed")
        self.app.payments.capture(order_id, order["quote"]["total"], key)
        self.app.customers.add_spend(order["customer_id"], order["quote"]["total"])
        order = self.store.update("orders", order_id, status="paid")
        self.app.events.publish("order.paid", order_id=order_id)
        return order

    def ship(self, order_id):
        order = self._require(order_id, "paid")
        for line in order["lines"]:
            self.app.inventory.commit(line["sku"], line["quantity"])
        order = self.store.update(
            "orders", order_id, status="shipped", shipped_at=self.app.clock().isoformat()
        )
        self._notify(order, "order_shipped")
        self.app.events.publish("order.shipped", order_id=order_id)
        return order

    def cancel(self, order_id):
        order = self._require(order_id, "draft", "placed", "paid")
        if order["status"] in ("placed", "paid"):
            for line in order["lines"]:
                self.app.inventory.release(line["sku"], line["quantity"])
        if order["status"] == "paid":
            total = order["quote"]["total"]
            self.app.payments.refund(order_id, total, key=f"cancel:{order_id}")
            self.app.customers.add_spend(order["customer_id"], -total)
        order = self.store.update("orders", order_id, status="cancelled")
        self._notify(order, "order_cancelled")
        self.app.events.publish("order.cancelled", order_id=order_id)
        return order

    def _require(self, order_id, *statuses):
        order = self.get(order_id)
        if order["status"] not in statuses:
            raise Conflict(f"{order_id} is {order['status']}")
        return order

    def _notify(self, order, template, **values):
        customer = self.app.customers.get(order["customer_id"])
        self.app.notifications.queue(
            customer["email"], template, name=customer["name"], order_id=order["id"], **values
        )
