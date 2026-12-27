import unittest
from datetime import date

from hidden.helpers import make_app, order_with
from shopkit.api import Api
from shopkit.errors import Conflict, ValidationError
from shopkit.storage import Store


class Audit(unittest.TestCase):
    """One test per planted bug."""

    def setUp(self):
        self.app, self.clock, self.customer = make_app()

    def test_rounding(self):
        from shopkit.money import basis_points
        self.assertEqual((basis_points(50, 100), basis_points(150, 100), basis_points(149, 100)), (1, 2, 1))

    def test_store_returns_copies(self):
        store = Store()
        store.insert("things", {"tags": []}, record_id="a")
        store.get("things", "a")["tags"].append("x")
        self.assertEqual(store.get("things", "a")["tags"], [])

    def test_search_ignores_case(self):
        self.assertEqual([p["id"] for p in self.app.catalog.search("COFFEE")], ["MUG"])

    def test_low_stock_includes_threshold(self):
        self.app.inventory.reserve("PEN", 95)
        self.assertEqual(self.app.inventory.low_stock(5), ["PEN"])

    def test_commit_clears_reservation(self):
        self.app.inventory.reserve("PEN", 10)
        self.app.inventory.commit("PEN", 10)
        level = self.app.inventory.level("PEN")
        self.assertEqual((level["on_hand"], level["reserved"]), (90, 0))

    def test_spend_never_negative(self):
        self.assertEqual(self.app.customers.add_spend(self.customer, -5)["lifetime_spend"], 0)

    def test_coupon_valid_on_expiry_day(self):
        self.app.coupons.create("LAST", "fixed", 5, expires=date(2026, 3, 2))
        self.app.coupons.check("LAST", 100, date(2026, 3, 2))
        with self.assertRaises(Conflict):
            self.app.coupons.check("LAST", 100, date(2026, 3, 3))

    def test_fixed_coupon_is_capped(self):
        self.app.coupons.create("BIG", "fixed", 5000)
        order_id = order_with(self.app, self.customer, {"MUG": 1}, coupon="BIG")
        quote = self.app.orders.get(order_id)["quote"]
        self.assertEqual((quote["coupon_discount"], quote["total"]), (1000, 0))

    def test_cancelling_paid_releases_stock(self):
        order_id = order_with(self.app, self.customer, {"PEN": 5}, "paid")
        self.app.orders.cancel(order_id)
        self.assertEqual(self.app.inventory.available("PEN"), 100)

    def test_refunds_are_cumulative(self):
        self.app.payments.capture("o", 100, "c")
        self.app.payments.refund("o", 60, "r1")
        with self.assertRaises(Conflict):
            self.app.payments.refund("o", 60, "r2")

    def test_validation_status(self):
        self.assertEqual(Api(self.app).handle("POST", "/products", {"sku": "", "name": "x", "price": 1})[0], 422)

    def test_missing_template_value(self):
        with self.assertRaises(ValidationError):
            self.app.notifications.queue("a@b", "order_shipped", name="Ada")
