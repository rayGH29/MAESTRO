# Shipping options

`shopkit.shipping.rates.shipping_options(catalog, lines, zone)` returns a list of `{"service": ..., "price": ...}`, cheapest first, with ties ordered by service name. `lines` are order lines with `sku`, `quantity` and `unit_price`.

| Zone | Base price | Per extra step |
|---|---|---|
| `domestic` | 500 | 100 |
| `europe` | 1200 | 250 |
| `world` | 2500 | 600 |

- The base price covers the first 1000 g. Every started 500 g above that adds one step.
- `standard` is the base price plus steps. It is free for domestic orders whose lines are worth 10000 cents or more before discounts.
- `express` costs twice the standard price plus 300, worked out from the standard price before the free-shipping rule. It is offered up to and including 10000 g, and never for `world`.
- Nothing above 30000 g can be shipped: return an empty list.
- An unknown zone or empty `lines` raises `ValidationError`. An unknown SKU raises `NotFound`.
