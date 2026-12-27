"""Transport-free JSON API: handle(method, path, body) -> (status, body)."""

import re

from .errors import Conflict, NotFound, ShopError, ValidationError

STATUS = ((NotFound, 404), (ValidationError, 422), (Conflict, 409), (ShopError, 400))


class Api:
    def __init__(self, app):
        self.app = app
        self.routes = [
            ("POST", r"/products", self.create_product),
            ("GET", r"/products", self.list_products),
            ("GET", r"/products/([^/]+)", self.get_product),
            ("POST", r"/products/([^/]+)/stock", self.receive_stock),
            ("POST", r"/customers", self.create_customer),
            ("GET", r"/customers/([^/]+)", self.get_customer),
            ("POST", r"/orders", self.create_order),
            ("GET", r"/orders/([^/]+)", self.get_order),
            ("POST", r"/orders/([^/]+)/lines", self.add_line),
            ("POST", r"/orders/([^/]+)/place", self.place_order),
            ("POST", r"/orders/([^/]+)/pay", self.pay_order),
            ("POST", r"/orders/([^/]+)/ship", self.ship_order),
            ("POST", r"/orders/([^/]+)/cancel", self.cancel_order),
            ("POST", r"/orders/([^/]+)/returns", self.open_return),
            ("GET", r"/orders/([^/]+)/returns", self.list_returns),
            ("GET", r"/returns/([^/]+)", self.get_return),
            ("POST", r"/returns/([^/]+)/approve", self.approve_return),
            ("POST", r"/returns/([^/]+)/reject", self.reject_return),
        ]

    def handle(self, method, path, body=None):
        path_exists = False
        for route_method, pattern, handler in self.routes:
            match = re.fullmatch(pattern, path)
            if not match:
                continue
            path_exists = True
            if route_method != method:
                continue
            try:
                return handler(*match.groups(), body or {})
            except ShopError as error:
                status = next(code for kind, code in STATUS if isinstance(error, kind))
                return status, {"error": str(error)}
            except KeyError as error:
                return 422, {"error": f"missing field {error.args[0]}"}
        if path_exists:
            return 405, {"error": "method not allowed"}
        return 404, {"error": "no such route"}

    def create_product(self, body):
        product = self.app.catalog.add(
            body["sku"],
            body["name"],
            body["price"],
            weight=body.get("weight", 0),
            category=body.get("category", "general"),
        )
        return 201, product

    def list_products(self, body):
        return 200, {"products": self.app.catalog.search(body.get("q", ""), body.get("category"))}

    def get_product(self, sku, body):
        return 200, {**self.app.catalog.get(sku), "available": self.app.inventory.available(sku)}

    def receive_stock(self, sku, body):
        return 200, self.app.inventory.receive(sku, body["quantity"])

    def create_customer(self, body):
        return 201, self.app.customers.register(body["name"], body["email"])

    def get_customer(self, customer_id, body):
        customer = self.app.customers.get(customer_id)
        return 200, {**customer, "tier": self.app.customers.tier(customer_id)}

    def create_order(self, body):
        order = self.app.orders.create(body["customer_id"], body["region"], body.get("coupon"))
        return 201, order

    def get_order(self, order_id, body):
        return 200, self.app.orders.get(order_id)

    def add_line(self, order_id, body):
        return 200, self.app.orders.add_line(order_id, body["sku"], body["quantity"])

    def place_order(self, order_id, body):
        return 200, self.app.orders.place(order_id)

    def pay_order(self, order_id, body):
        return 200, self.app.orders.pay(order_id, body["key"])

    def ship_order(self, order_id, body):
        return 200, self.app.orders.ship(order_id)

    def cancel_order(self, order_id, body):
        return 200, self.app.orders.cancel(order_id)

    def open_return(self, order_id, body):
        return 201, self.app.returns.open(order_id, body["items"], body["reason"])

    def list_returns(self, order_id, body):
        self.app.orders.get(order_id)
        return 200, {"returns": self.app.returns.list(order_id)}

    def get_return(self, return_id, body):
        return 200, self.app.returns.get(return_id)

    def approve_return(self, return_id, body):
        return 200, self.app.returns.approve(return_id)

    def reject_return(self, return_id, body):
        return 200, self.app.returns.reject(return_id)
