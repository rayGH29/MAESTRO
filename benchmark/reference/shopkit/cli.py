"""Command line: python -m shopkit.cli --data shop.json <command> ..."""

import argparse
import json
import os
import sys

from .app import App
from .errors import ShopError, ValidationError


def build_parser():
    parser = argparse.ArgumentParser(prog="shopkit")
    parser.add_argument("--data", required=True, help="JSON file that holds the shop")
    commands = parser.add_subparsers(dest="command", required=True)

    product = commands.add_parser("product").add_subparsers(dest="action", required=True)
    add = product.add_parser("add")
    add.add_argument("sku")
    add.add_argument("name")
    add.add_argument("price", type=int)
    add.set_defaults(run=lambda app, args: app.catalog.add(args.sku, args.name, args.price))
    listing = product.add_parser("list")
    listing.set_defaults(run=lambda app, args: app.catalog.search())

    stock = commands.add_parser("stock").add_subparsers(dest="action", required=True)
    receive = stock.add_parser("receive")
    receive.add_argument("sku")
    receive.add_argument("quantity", type=int)
    receive.set_defaults(run=lambda app, args: app.inventory.receive(args.sku, args.quantity))

    order = commands.add_parser("order").add_subparsers(dest="action", required=True)
    show = order.add_parser("show")
    show.add_argument("order_id")
    show.set_defaults(run=lambda app, args: app.orders.get(args.order_id))
    cancel = order.add_parser("cancel")
    cancel.add_argument("order_id")
    cancel.set_defaults(run=lambda app, args: app.orders.cancel(args.order_id))

    returns = commands.add_parser("return").add_subparsers(dest="action", required=True)
    opening = returns.add_parser("open")
    opening.add_argument("order_id")
    opening.add_argument("items", nargs="+", metavar="SKU=QTY")
    opening.add_argument("--reason", required=True)
    opening.set_defaults(
        run=lambda app, args: app.returns.open(args.order_id, parse_items(args.items), args.reason)
    )
    approve = returns.add_parser("approve")
    approve.add_argument("return_id")
    approve.set_defaults(run=lambda app, args: app.returns.approve(args.return_id))
    reject = returns.add_parser("reject")
    reject.add_argument("return_id")
    reject.set_defaults(run=lambda app, args: app.returns.reject(args.return_id))
    listing = returns.add_parser("list")
    listing.add_argument("--order")
    listing.set_defaults(run=lambda app, args: app.returns.list(args.order))
    return parser


def parse_items(pairs):
    items = {}
    for pair in pairs:
        sku, separator, quantity = pair.partition("=")
        if not separator or not quantity.isdigit():
            raise ValidationError(f"expected SKU=QTY, got {pair}")
        sku = sku.strip().upper()
        items[sku] = items.get(sku, 0) + int(quantity)
    return items


def main(argv=None, out=sys.stdout, err=sys.stderr):
    """Return 0 on success and 1 on an expected error. State is saved only on success."""
    args = build_parser().parse_args(argv)
    app = App()
    if os.path.exists(args.data):
        app.store.load(args.data)
    try:
        result = args.run(app, args)
    except ShopError as error:
        print(f"error: {error}", file=err)
        return 1
    app.store.save(args.data)
    print(json.dumps(result), file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
