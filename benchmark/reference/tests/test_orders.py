import io
import os
import tempfile
import unittest

from shopkit.api import Api
from shopkit.cli import main
from shopkit.errors import Conflict
from tests.helpers import make_app, order_with


class OrderTests(unittest.TestCase):
    def setUp(self):
        self.app, self.clock, self.customer = make_app()

    def test_happy_path(self):
        order_id = order_with(self.app, self.customer, {"MUG": 2}, "shipped", region="EU")
        order = self.app.orders.get(order_id)
        self.assertEqual(order["status"], "shipped")
        self.assertEqual(order["quote"]["total"], 2400)
        self.assertEqual(self.app.inventory.level("MUG")["on_hand"], 98)

    def test_bulk_discount(self):
        order_id = order_with(self.app, self.customer, {"MUG": 10})
        self.assertEqual(self.app.orders.get(order_id)["quote"]["bulk_discount"], 500)

    def test_percent_coupon(self):
        self.app.coupons.create("TEN", "percent", 1000)
        order_id = order_with(self.app, self.customer, {"MUG": 1}, coupon="TEN")
        self.assertEqual(self.app.orders.get(order_id)["quote"]["total"], 900)

    def test_shipped_orders_cannot_be_cancelled(self):
        order_id = order_with(self.app, self.customer, {"PEN": 1}, "shipped")
        with self.assertRaises(Conflict):
            self.app.orders.cancel(order_id)

    def test_cancelling_a_paid_order_refunds_it(self):
        order_id = order_with(self.app, self.customer, {"PEN": 1}, "paid")
        self.app.orders.cancel(order_id)
        self.assertEqual(self.app.payments.balance(order_id), 0)

    def test_messages_are_queued(self):
        order_with(self.app, self.customer, {"PEN": 1})
        body = self.app.notifications.queued("ada@example.com")[0]["body"]
        self.assertEqual(body, "Hi Ada, we received order orders-1 for 2.00.")


class InterfaceTests(unittest.TestCase):
    def test_api_routes(self):
        app, _, _ = make_app()
        api = Api(app)
        self.assertEqual(api.handle("GET", "/products/mug")[0], 200)
        self.assertEqual(api.handle("GET", "/products/nope")[0], 404)
        self.assertEqual(api.handle("GET", "/nowhere")[0], 404)
        self.assertEqual(api.handle("POST", "/customers", {"name": "Bo"})[0], 422)

    def test_cli_keeps_state(self):
        with tempfile.TemporaryDirectory() as folder:
            data = os.path.join(folder, "shop.json")
            out, err = io.StringIO(), io.StringIO()
            self.assertEqual(main(["--data", data, "product", "add", "A", "Apple", "50"], out, err), 0)
            self.assertEqual(main(["--data", data, "stock", "receive", "A", "3"], out, err), 0)
            self.assertEqual(main(["--data", data, "stock", "receive", "B", "3"], out, err), 1)
            self.assertIn("error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
