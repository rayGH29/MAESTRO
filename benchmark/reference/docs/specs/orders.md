# Orders, payments and messages

**Lifecycle.** `draft` -> `placed` -> `paid` -> `shipped`. Drafts, placed and paid orders can be cancelled; shipped ones cannot. A wrong transition raises `Conflict`.

- Adding a SKU twice merges the lines. The unit price is fixed when the line is first added.
- Placing reserves stock for every line or for none, stores the quote and counts the coupon use.
- Paying captures the quoted total and adds it to the customer's lifetime spend.
- Shipping commits the reserved stock.
- Cancelling a placed or paid order releases its reserved stock. Cancelling a paid order also refunds it in full and lowers lifetime spend.

**Payments.** Each payment has a key. Repeating a key with the same details returns the first payment and records nothing new; reusing it with different details raises `Conflict`. The sum of all refunds for an order can never exceed what was captured.

**Messages.** Messages are queued from templates. A missing template value raises `ValidationError`; an unknown template raises `NotFound`.
