# Sales report

`shopkit.reports.sales.sales_report(app, start, end)` takes two `date` objects, both inclusive, and returns a dict. `start` after `end` raises `ValidationError`.

Only `paid` and `shipped` orders count, by the date they were placed.

- `orders`: how many.
- `revenue`: sum of order totals, tax included.
- `tax`: sum of tax.
- `average_order`: revenue per order, rounded like all money, or 0 without orders.
- `days`: one `{"date": "YYYY-MM-DD", "orders": n, "revenue": n}` for each day that has orders, oldest first.
- `top_products`: up to five `{"sku": ..., "units": n, "gross": n}`, where gross is quantity times unit price before discounts. Most units first, then highest gross, then SKU.
