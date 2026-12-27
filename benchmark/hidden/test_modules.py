import unittest
from datetime import date

from hidden.helpers import make_app, order_with
from shopkit.errors import NotFound, ValidationError


class Import(unittest.TestCase):
    def setUp(self):
        self.app, _, _ = make_app()

    def run_import(self, text):
        from shopkit.importers.csv_catalog import import_products
        return import_products(self.app.catalog, text)

    def test_create_and_update(self):
        result = self.run_import("sku,name,price\nmug,Big Mug,12.5\nCUP,Cup,3\n")
        self.assertEqual(result, {"created": 1, "updated": 1, "errors": []})
        self.assertEqual(self.app.catalog.get("MUG")["price"], 1250)
        self.assertEqual(self.app.catalog.get("CUP")["price"], 300)

    def test_header_order_case_and_bom(self):
        result = self.run_import("\ufeff Price , NAME,extra,Sku\n1.05,Cup,x, cup \n")
        self.assertEqual(result["created"], 1)
        self.assertEqual(self.app.catalog.get("CUP")["price"], 105)

    def test_missing_column(self):
        with self.assertRaises(ValidationError):
            self.run_import("sku,name\nA,B\n")

    def test_empty_text(self):
        with self.assertRaises(ValidationError):
            self.run_import("")

    def test_bad_prices(self):
        rows = "".join(f'P{n},Name,"{p}"\n' for n, p in enumerate(["-1", "1.234", "$5", "1,000", "", "abc", ".5", "1e3"]))
        result = self.run_import("sku,name,price\n" + rows)
        self.assertEqual(result["created"], 0)
        self.assertEqual([e["line"] for e in result["errors"]], list(range(2, 10)))

    def test_optional_values_are_kept_on_update(self):
        self.run_import("sku,name,price,weight,category\nMUG,Mug,1,,\n")
        product = self.app.catalog.get("MUG")
        self.assertEqual((product["weight"], product["category"]), (400, "kitchen"))

    def test_defaults_for_new(self):
        self.run_import("sku,name,price,weight,category\nCUP,Cup,1,,\n")
        product = self.app.catalog.get("CUP")
        self.assertEqual((product["weight"], product["category"]), (0, "general"))

    def test_update_keeps_inactive(self):
        self.app.catalog.deactivate("MUG")
        self.run_import("sku,name,price\nMUG,Mug,1\n")
        self.assertFalse(self.app.catalog.get("MUG")["active"])

    def test_line_numbers_with_quoted_newline_and_blank(self):
        result = self.run_import('sku,name,price\nA,"Two\nLines",1\n\nB,Bad,x\n')
        self.assertEqual(result["created"], 1)
        self.assertEqual([e["line"] for e in result["errors"]], [5])

    def test_line_is_where_the_row_ends(self):
        result = self.run_import('sku,name,price\nA,"Two\nLines",x\n')
        self.assertEqual([e["line"] for e in result["errors"]], [3])

    def test_duplicates(self):
        result = self.run_import("sku,name,price\nA,One,x\na,Two,2\nA,Three,3\n")
        self.assertEqual((result["created"], result["updated"]), (1, 0))
        self.assertEqual([e["line"] for e in result["errors"]], [2, 4])
        self.assertEqual(self.app.catalog.get("A")["price"], 200)

    def test_bad_weight_leaves_product_alone(self):
        result = self.run_import("sku,name,price,weight\nMUG,New,1,1.5\n")
        self.assertEqual(len(result["errors"]), 1)
        self.assertEqual(self.app.catalog.get("MUG")["name"], "Coffee Mug")


class Shipping(unittest.TestCase):
    def setUp(self):
        self.app, _, _ = make_app()
        self.app.catalog.add("KG", "Kilo", 100, weight=1000)
        self.app.catalog.add("G", "Gram", 1, weight=1)

    def options(self, zone, price=100, **lines):
        from shopkit.shipping.rates import shipping_options
        rows = [{"sku": s, "quantity": q, "unit_price": price} for s, q in lines.items()]
        return [(o["service"], o["price"]) for o in shipping_options(self.app.catalog, rows, zone)]

    def test_base(self):
        self.assertEqual(self.options("domestic", KG=1), [("standard", 500), ("express", 1300)])

    def test_started_step(self):
        self.assertEqual(self.options("europe", KG=1, G=1)[0], ("standard", 1450))
        self.assertEqual(self.options("europe", KG=1, G=501)[0], ("standard", 1700))

    def test_exact_step(self):
        self.assertEqual(self.options("europe", KG=1, G=500)[0], ("standard", 1450))

    def test_free_domestic_keeps_express_price(self):
        self.assertEqual(self.options("domestic", price=10000, KG=1), [("standard", 0), ("express", 1300)])
        self.assertEqual(self.options("domestic", price=9999, KG=1)[0], ("standard", 500))
        self.assertEqual(self.options("europe", price=10000, KG=1)[0], ("standard", 1200))

    def test_express_limits(self):
        self.assertEqual(len(self.options("europe", KG=10)), 2)
        self.assertEqual(len(self.options("europe", KG=10, G=1)), 1)
        self.assertEqual(self.options("world", KG=1), [("standard", 2500)])

    def test_too_heavy(self):
        self.assertEqual(len(self.options("world", KG=30)), 1)
        self.assertEqual(self.options("world", KG=30, G=1), [])

    def test_errors(self):
        with self.assertRaises(ValidationError):
            self.options("mars", KG=1)
        with self.assertRaises(ValidationError):
            self.options("world")
        with self.assertRaises(NotFound):
            self.options("world", NOPE=1)


class Sales(unittest.TestCase):
    def setUp(self):
        self.app, self.clock, self.customer = make_app()

    def report(self, start=date(2026, 3, 1), end=date(2026, 3, 31)):
        from shopkit.reports.sales import sales_report
        return sales_report(self.app, start, end)

    def test_empty(self):
        self.assertEqual(self.report(), {"orders": 0, "revenue": 0, "tax": 0, "average_order": 0, "days": [], "top_products": []})

    def test_statuses(self):
        order_with(self.app, self.customer, {"MUG": 1}, "placed")
        order_with(self.app, self.customer, {"MUG": 1}, "paid", region="EU")
        order_with(self.app, self.customer, {"MUG": 2}, "shipped")
        cancelled = order_with(self.app, self.customer, {"MUG": 1}, "paid")
        self.app.orders.cancel(cancelled)
        report = self.report()
        self.assertEqual((report["orders"], report["revenue"], report["tax"]), (2, 3200, 200))

    def test_average_rounds_half_up(self):
        self.app.catalog.add("ONE", "One", 1)
        self.app.inventory.receive("ONE", 9)
        order_with(self.app, self.customer, {"ONE": 1}, "paid")
        order_with(self.app, self.customer, {"ONE": 2}, "paid")
        order_with(self.app, self.customer, {"ONE": 1}, "paid")
        order_with(self.app, self.customer, {"ONE": 2}, "paid")
        self.assertEqual(self.report()["average_order"], 2)

    def test_days_use_placed_date_inclusive(self):
        first = order_with(self.app, self.customer, {"MUG": 1})
        self.clock.advance(days=2)
        self.app.orders.pay(first, key="k")
        order_with(self.app, self.customer, {"PEN": 1}, "paid")
        report = self.report(date(2026, 3, 2), date(2026, 3, 4))
        self.assertEqual(report["days"], [
            {"date": "2026-03-02", "orders": 1, "revenue": 1000},
            {"date": "2026-03-04", "orders": 1, "revenue": 200},
        ])
        self.assertEqual(self.report(date(2026, 3, 3), date(2026, 3, 3))["orders"], 0)

    def test_top_products(self):
        for sku, price in (("A", 5), ("B", 9), ("C", 5), ("D", 1), ("E", 1), ("F", 1)):
            self.app.catalog.add(sku, sku, price)
            self.app.inventory.receive(sku, 20)
        order_with(self.app, self.customer, {"C": 2, "A": 2, "B": 2, "D": 10, "E": 1, "F": 1}, "paid")
        top = self.report()["top_products"]
        self.assertEqual([p["sku"] for p in top], ["D", "B", "A", "C", "E"])
        self.assertEqual(top[0], {"sku": "D", "units": 10, "gross": 10})

    def test_bad_range(self):
        with self.assertRaises(ValidationError):
            self.report(date(2026, 3, 2), date(2026, 3, 1))
