# Customers and coupons

**Customers.** Emails are trimmed, lower-cased and unique. Lifetime spend goes up when an order is paid, goes down when money is refunded, and never drops below zero.

**Tiers.** `gold` from 100000 cents of lifetime spend, `silver` from 25000, otherwise `standard`. Reaching the amount exactly is enough.

**Coupons.** `percent` coupons hold basis points, `fixed` ones hold cents. A coupon is valid up to and including its expiry date. The order's goods, after bulk discounts, must reach `minimum`. A coupon with a `limit` can be used on that many placed orders. An unusable coupon raises `Conflict`.
