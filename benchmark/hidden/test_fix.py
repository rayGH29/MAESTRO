import unittest
from hidden.helpers import make_app, order_with


class Fix(unittest.TestCase):
    def setUp(self):
        self.app, _, self.customer = make_app()
        self.app.coupons.create("TEN", "percent", 1000)

    def quote(self, lines):
        order_id = order_with(self.app, self.customer, lines, coupon="TEN")
        return self.app.orders.get(order_id)["quote"]

    def test_coupon_applies_after_bulk(self):
        self.assertEqual(self.quote({"MUG": 10})["coupon_discount"], 950)

    def test_top_bulk_level(self):
        quote = self.quote({"MUG": 50})
        self.assertEqual((quote["coupon_discount"], quote["total"]), (4500, 40500))

    def test_mixed_lines(self):
        quote = self.quote({"MUG": 10, "PEN": 5})
        self.assertEqual((quote["coupon_discount"], quote["total"]), (1050, 9450))

    def test_without_bulk(self):
        self.assertEqual(self.quote({"MUG": 1})["total"], 900)
