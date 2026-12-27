# Core

**Money.** Amounts are integer cents. Every division rounds to the nearest cent, with halves rounded up.

**Storage.** `Store` hands out copies. Changing a returned record never changes what is stored, for `insert`, `get`, `update` and `find` alike. Inserting an existing id raises `Conflict`; reading a missing one raises `NotFound`.

**Events.** `publish` records the event in `history`, then calls subscribers in the order they subscribed.
