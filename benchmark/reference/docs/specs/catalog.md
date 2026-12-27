# Catalog and inventory

**Products.** SKUs are trimmed and stored in upper case, and lookups accept any case. Name and SKU are required. Prices are non-negative integer cents. `search` matches part of the name or SKU, ignoring case; returns only active products; optionally filters by exact category; and sorts by SKU.

**Stock.** `on_hand` is physical stock and `reserved` is the part promised to placed orders. Available is `on_hand - reserved`.

- `receive` adds to `on_hand`.
- `reserve` raises `Conflict` if fewer units are available than requested.
- `release` returns reserved units to available stock.
- `commit` is used when goods leave the building: it lowers both `on_hand` and `reserved`.
- `low_stock(threshold)` lists active SKUs whose available stock is at or below the threshold.

Quantities are positive integers; anything else raises `ValidationError`.
