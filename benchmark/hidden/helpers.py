from datetime import datetime, timedelta

from shopkit.app import App


class Clock:
    def __init__(self):
        self.now = datetime(2026, 3, 2, 9, 0)

    def __call__(self):
        return self.now

    def advance(self, **delta):
        self.now += timedelta(**delta)


def make_app():
    clock = Clock()
    app = App(clock=clock)
    app.catalog.add("MUG", "Coffee Mug", 1000, weight=400, category="kitchen")
    app.catalog.add("PEN", "Blue Pen", 200, weight=20, category="office")
    app.inventory.receive("MUG", 100)
    app.inventory.receive("PEN", 100)
    customer = app.customers.register("Ada", "ada@example.com")
    return app, clock, customer["id"]


def order_with(app, customer_id, lines, status="placed", region="NONE", coupon=None):
    order_id = app.orders.create(customer_id, region, coupon)["id"]
    for sku, quantity in lines.items():
        app.orders.add_line(order_id, sku, quantity)
    app.orders.place(order_id)
    if status in ("paid", "shipped"):
        app.orders.pay(order_id, key=f"pay:{order_id}")
    if status == "shipped":
        app.orders.ship(order_id)
    return order_id
