# Returns

`app.returns` handles returns of shipped orders. A return is `{"id", "order_id", "items": {sku: quantity}, "reason", "status", "refund"}`, kept in the `returns` collection.

**`open(order_id, items, reason)`** creates a return with status `requested` and `refund` `None`.

- SKUs are accepted in any case and stored in upper case. The reason is trimmed and lower-cased.
- `ValidationError`: no items, an empty reason, a SKU that is not in the order, or a quantity that is not a positive integer.
- `Conflict`: the order is not shipped; more than 30 days have passed since the shipping date (day 30 is still allowed); or the quantity, together with other `requested` and `approved` returns, exceeds what was ordered. Rejected returns don't count.

**`approve(return_id)`** works only on `requested` returns, otherwise `Conflict`.

- The refund is the order total multiplied by the gross value of the returned items, divided by the order subtotal, rounded like all money. Gross value is quantity times unit price.
- If this approval means every unit of the order has been returned, refund the whole remaining payment balance instead, so the refunds add up exactly to the total.
- The refund is recorded through `app.payments` and lowers the customer's lifetime spend.
- Items go back into stock, unless the reason is `damaged`.
- Sets status `approved` and `refund`, queues a `return_approved` message (`Hi $name, we refunded $amount for return $return_id.`, with the amount formatted like other messages) and publishes `return.approved` with `return_id`.

**`reject(return_id)`** works only on `requested` returns, otherwise `Conflict`, and sets status `rejected`.

**`get(return_id)`** and **`list(order_id=None)`** read returns.

**API**

| Route | Result |
|---|---|
| `POST /orders/{id}/returns` with `items` and `reason` | 201, the return |
| `GET /orders/{id}/returns` | 200, `{"returns": [...]}`; 404 for an unknown order |
| `GET /returns/{id}` | 200, the return |
| `POST /returns/{id}/approve` and `/reject` | 200, the return |

**Command line**

- `return open ORDER_ID SKU=QTY [SKU=QTY ...] --reason REASON` (a malformed pair is an expected error)
- `return approve RETURN_ID`
- `return reject RETURN_ID`
- `return list [--order ORDER_ID]`
