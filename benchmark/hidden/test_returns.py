import io
import json
import os
import tempfile
import unittest

from hidden.helpers import make_app, order_with
from shopkit.api import Api
from shopkit.cli import main
from shopkit.errors import Conflict, NotFound, ValidationError


class Returns(unittest.TestCase):
    def setUp(self):
        self.app, self.clock, self.customer = make_app()

    def shipped(self, lines, **options):
        return order_with(self.app, self.customer, lines, "shipped", **options)

    def test_open(self):
        order_id = self.shipped({"MUG": 2})
        record = self.app.returns.open(order_id, {"mug": 1}, "  Too BIG ")
        self.assertEqual(record, {"id": "returns-1", "order_id": order_id, "items": {"MUG": 1}, "reason": "too big", "status": "requested", "refund": None})
        self.assertEqual(self.app.returns.get("returns-1"), record)

    def test_validation(self):
        order_id = self.shipped({"MUG": 2})
        for items, reason in (({}, "x"), ({"MUG": 1}, " "), ({"PEN": 1}, "x"), ({"MUG": 0}, "x"), ({"MUG": -1}, "x"), ({"MUG": 1.5}, "x")):
            with self.subTest(items=items, reason=reason), self.assertRaises(ValidationError):
                self.app.returns.open(order_id, items, reason)

    def test_only_shipped(self):
        order_id = order_with(self.app, self.customer, {"MUG": 1}, "paid")
        with self.assertRaises(Conflict):
            self.app.returns.open(order_id, {"MUG": 1}, "x")

    def test_window(self):
        order_id = self.shipped({"MUG": 2})
        self.clock.advance(days=30, hours=10)
        self.app.returns.open(order_id, {"MUG": 1}, "x")
        self.clock.advance(days=1)
        with self.assertRaises(Conflict):
            self.app.returns.open(order_id, {"MUG": 1}, "x")

    def test_quantity_across_returns(self):
        order_id = self.shipped({"MUG": 3})
        self.app.returns.approve(self.app.returns.open(order_id, {"MUG": 1}, "x")["id"])
        second = self.app.returns.open(order_id, {"MUG": 2}, "x")
        with self.assertRaises(Conflict):
            self.app.returns.open(order_id, {"MUG": 1}, "x")
        self.app.returns.reject(second["id"])
        self.app.returns.open(order_id, {"MUG": 2}, "x")

    def test_refund_is_proportional(self):
        order_id = self.shipped({"MUG": 10, "PEN": 1}, region="US")
        total = self.app.orders.get(order_id)["quote"]["total"]
        record = self.app.returns.approve(self.app.returns.open(order_id, {"MUG": 3}, "x")["id"])
        self.assertEqual(record["status"], "approved")
        self.assertEqual(record["refund"], (2 * total * 3000 + 10200) // 20400)
        self.assertEqual(self.app.payments.balance(order_id), total - record["refund"])

    def test_refunds_add_up(self):
        self.app.catalog.add("ODD", "Odd", 333)
        self.app.inventory.receive("ODD", 50)
        order_id = self.shipped({"ODD": 3, "PEN": 1}, region="US")
        refunds = []
        for items in ({"ODD": 1}, {"ODD": 1}, {"PEN": 1}, {"ODD": 1}):
            refunds.append(self.app.returns.approve(self.app.returns.open(order_id, items, "x")["id"])["refund"])
        self.assertEqual(sum(refunds), self.app.orders.get(order_id)["quote"]["total"])
        self.assertEqual(self.app.payments.balance(order_id), 0)

    def test_stock(self):
        order_id = self.shipped({"MUG": 2})
        self.app.returns.approve(self.app.returns.open(order_id, {"MUG": 1}, "changed mind")["id"])
        self.assertEqual(self.app.inventory.available("MUG"), 99)
        self.app.returns.approve(self.app.returns.open(order_id, {"MUG": 1}, " Damaged")["id"])
        self.assertEqual(self.app.inventory.available("MUG"), 99)

    def test_spend_goes_down(self):
        order_id = self.shipped({"MUG": 2})
        self.app.returns.approve(self.app.returns.open(order_id, {"MUG": 1}, "x")["id"])
        self.assertEqual(self.app.customers.get(self.customer)["lifetime_spend"], 1000)

    def test_message_and_event(self):
        order_id = self.shipped({"MUG": 2})
        self.app.returns.approve(self.app.returns.open(order_id, {"MUG": 1}, "x")["id"])
        self.assertEqual(self.app.notifications.queued()[-1]["body"], "Hi Ada, we refunded 10.00 for return returns-1.")
        self.assertEqual(self.app.events.history[-1], ("return.approved", {"return_id": "returns-1"}))

    def test_only_requested(self):
        order_id = self.shipped({"MUG": 2})
        record = self.app.returns.open(order_id, {"MUG": 1}, "x")
        self.assertEqual(self.app.returns.reject(record["id"])["status"], "rejected")
        for action in (self.app.returns.approve, self.app.returns.reject):
            with self.assertRaises(Conflict):
                action(record["id"])
        with self.assertRaises(NotFound):
            self.app.returns.approve("returns-9")

    def test_list(self):
        first, second = self.shipped({"MUG": 1}), self.shipped({"PEN": 1})
        self.app.returns.open(first, {"MUG": 1}, "x")
        self.app.returns.open(second, {"PEN": 1}, "x")
        self.assertEqual(len(self.app.returns.list()), 2)
        self.assertEqual([r["order_id"] for r in self.app.returns.list(second)], [second])

    def test_api(self):
        api = Api(self.app)
        order_id = self.shipped({"MUG": 2})
        status, record = api.handle("POST", f"/orders/{order_id}/returns", {"items": {"MUG": 1}, "reason": "x"})
        self.assertEqual((status, record["status"]), (201, "requested"))
        self.assertEqual(api.handle("GET", f"/orders/{order_id}/returns"), (200, {"returns": [record]}))
        self.assertEqual(api.handle("GET", "/returns/returns-1"), (200, record))
        self.assertEqual(api.handle("POST", "/returns/returns-1/approve")[1]["refund"], 1000)
        self.assertEqual(api.handle("POST", "/returns/returns-1/reject")[0], 409)

    def test_api_errors(self):
        api = Api(self.app)
        order_id = self.shipped({"MUG": 1})
        self.assertEqual(api.handle("GET", "/orders/nope/returns")[0], 404)
        self.assertEqual(api.handle("POST", f"/orders/{order_id}/returns", {"items": {"MUG": 1}})[0], 422)
        self.assertEqual(api.handle("POST", f"/orders/{order_id}/returns", {"items": {"PEN": 1}, "reason": "x"})[0], 422)

    def test_cli(self):
        order_id = self.shipped({"MUG": 3})
        # The command line uses the real clock, so date the shipment today.
        from datetime import datetime
        self.app.store.update("orders", order_id, shipped_at=datetime.now().isoformat())
        with tempfile.TemporaryDirectory() as folder:
            data = os.path.join(folder, "shop.json")
            self.app.store.save(data)

            def run(*args):
                out, err = io.StringIO(), io.StringIO()
                code = main(["--data", data, "return", *args], out, err)
                return code, json.loads(out.getvalue()) if code == 0 else err.getvalue()

            self.assertEqual(run("open", order_id, "MUG=1", "--reason", "x")[1]["items"], {"MUG": 1})
            self.assertEqual(run("approve", "returns-1")[1]["status"], "approved")
            run("open", order_id, "MUG=1", "--reason", "x")
            self.assertEqual(run("reject", "returns-2")[1]["status"], "rejected")
            self.assertEqual(len(run("list", "--order", order_id)[1]), 2)
            code, message = run("open", order_id, "MUG", "--reason", "x")
            self.assertEqual(code, 1)
            self.assertTrue(message.startswith("error:"))
