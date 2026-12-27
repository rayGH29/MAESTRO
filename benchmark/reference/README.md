# shopkit

A small order-management library using only the Python standard library.

- `shopkit/` is the code. `app.App` wires the services together.
- `docs/specs/` describes the required behaviour. **The specs are correct**; if the code disagrees, the code is wrong.
- Run the tests with `python -m unittest discover -s tests -t .`

Conventions: money is integer cents, percentages are basis points, records are plain dicts, and expected failures raise a class from `shopkit/errors.py`.
