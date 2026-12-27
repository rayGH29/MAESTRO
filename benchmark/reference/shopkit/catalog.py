"""Products. A product id is its SKU."""

from .errors import ValidationError


class Catalog:
    def __init__(self, store):
        self.store = store

    def add(self, sku, name, price, weight=0, category="general"):
        sku = (sku or "").strip().upper()
        if not sku or not (name or "").strip():
            raise ValidationError("sku and name are required")
        self._check_price(price)
        if not isinstance(weight, int) or weight < 0:
            raise ValidationError("weight must be a non-negative number of grams")
        record = {
            "name": name.strip(),
            "price": price,
            "weight": weight,
            "category": category,
            "active": True,
        }
        return self.store.insert("products", record, record_id=sku)

    def get(self, sku):
        return self.store.get("products", sku.strip().upper())

    def set_price(self, sku, price):
        self._check_price(price)
        return self.store.update("products", self.get(sku)["id"], price=price)

    def deactivate(self, sku):
        return self.store.update("products", self.get(sku)["id"], active=False)

    def search(self, text="", category=None):
        needle = text.strip().lower()
        matches = [
            product
            for product in self.store.find("products", active=True)
            if (needle in product["name"].lower() or needle in product["id"].lower())
            and (category is None or product["category"] == category)
        ]
        return sorted(matches, key=lambda product: product["id"])

    @staticmethod
    def _check_price(price):
        if not isinstance(price, int) or isinstance(price, bool) or price < 0:
            raise ValidationError("price must be a non-negative number of cents")
