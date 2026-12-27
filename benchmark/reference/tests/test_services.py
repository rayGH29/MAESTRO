import unittest

from shopkit.errors import Conflict, NotFound, ValidationError
from shopkit.money import format_cents
from shopkit.storage import Store
from tests.helpers import make_app


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.app, self.clock, self.customer = make_app()

    def test_format_cents(self):
        self.assertEqual(format_cents(1205), "12.05")
        self.assertEqual(format_cents(-5), "-0.05")

    def test_store_generates_ids(self):
        store = Store()
        self.assertEqual(store.insert("things", {})["id"], "things-1")
        with self.assertRaises(NotFound):
            store.get("things", "things-2")

    def test_catalog_rejects_duplicates_and_bad_prices(self):
        with self.assertRaises(Conflict):
            self.app.catalog.add("mug", "Other", 1)
        with self.assertRaises(ValidationError):
            self.app.catalog.add("NEW", "New", -1)

    def test_search_by_category(self):
        found = self.app.catalog.search(category="office")
        self.assertEqual([product["id"] for product in found], ["PEN"])

    def test_reserve_needs_stock(self):
        self.app.inventory.reserve("PEN", 60)
        with self.assertRaises(Conflict):
            self.app.inventory.reserve("PEN", 41)

    def test_customer_email_is_unique(self):
        with self.assertRaises(Conflict):
            self.app.customers.register("Eve", " ADA@example.com ")

    def test_coupon_minimum(self):
        self.app.coupons.create("TEN", "percent", 1000, minimum=5000)
        with self.assertRaises(Conflict):
            self.app.coupons.check("ten", 4999, self.clock().date())


if __name__ == "__main__":
    unittest.main()
