# Product import

`shopkit.importers.csv_catalog.import_products(catalog, text)` loads products from CSV text and returns `{"created": n, "updated": n, "errors": [{"line": n, "message": "..."}]}`.

- The text may start with a byte order mark. Header names are matched ignoring case and surrounding spaces, in any order. `sku`, `name` and `price` are required; `weight` and `category` are optional; other columns are ignored. A missing required column raises `ValidationError` and imports nothing.
- Values follow normal CSV quoting and are trimmed. Blank rows are skipped.
- `price` is a decimal amount such as `12`, `12.5` or `12.50`, and is stored as cents. Anything else is an error, including negatives, more than two decimals, currency signs and thousands separators.
- `weight` is a whole number of grams. When empty or absent, new products get 0 and existing products keep their weight. `category` works the same way, with `general` for new products.
- A SKU that already exists is updated; otherwise it is created. An update never changes whether the product is active.
- A bad row is reported and skipped; the other rows still import. `line` is the physical line number on which the row ends, counting the header as line 1.
- If a SKU appears twice in one file, the first successfully imported row wins and later ones are errors. A row that failed does not count as the first.
