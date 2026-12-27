"""Stock levels: what is on hand and what is reserved for placed orders."""

from .errors import Conflict, ValidationError


class Inventory:
    def __init__(self, store, catalog):
        self.store = store
        self.catalog = catalog

    def level(self, sku):
        sku = self.catalog.get(sku)["id"]
        if not self.store.exists("stock", sku):
            self.store.insert("stock", {"on_hand": 0, "reserved": 0}, record_id=sku)
        return self.store.get("stock", sku)

    def available(self, sku):
        level = self.level(sku)
        return level["on_hand"] - level["reserved"]

    def receive(self, sku, quantity):
        self._check(quantity)
        level = self.level(sku)
        return self.store.update("stock", level["id"], on_hand=level["on_hand"] + quantity)

    def reserve(self, sku, quantity):
        self._check(quantity)
        level = self.level(sku)
        if level["on_hand"] - level["reserved"] < quantity:
            raise Conflict(f"not enough stock for {level['id']}")
        return self.store.update("stock", level["id"], reserved=level["reserved"] + quantity)

    def release(self, sku, quantity):
        self._check(quantity)
        level = self.level(sku)
        if level["reserved"] < quantity:
            raise Conflict(f"cannot release more than is reserved for {level['id']}")
        return self.store.update("stock", level["id"], reserved=level["reserved"] - quantity)

    def commit(self, sku, quantity):
        self._check(quantity)
        level = self.level(sku)
        if level["reserved"] < quantity:
            raise Conflict(f"cannot commit more than is reserved for {level['id']}")
        return self.store.update(
            "stock",
            level["id"],
            on_hand=level["on_hand"] - quantity,
            reserved=level["reserved"] - quantity,
        )

    def low_stock(self, threshold):
        skus = [product["id"] for product in self.catalog.search()]
        return [sku for sku in skus if self.available(sku) <= threshold]

    @staticmethod
    def _check(quantity):
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
            raise ValidationError("quantity must be a positive integer")
