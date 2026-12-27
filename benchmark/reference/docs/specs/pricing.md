# Pricing

Discounts apply in this order, each to what is left after the previous one:

1. **Bulk**, per line: 5% from 10 units, 10% from 50 units.
2. **Coupon**, on the goods after bulk discounts. A fixed coupon never takes off more than the goods are worth.
3. **Loyalty**: silver 2%, gold 5%.

Tax is then charged on the remaining amount: EU and UK 20%, US 7%, NONE 0%. An unknown region raises `ValidationError`.

`quote` returns `subtotal` (before any discount), `bulk_discount`, `coupon_discount`, `loyalty_discount`, `tax` and `total`.
