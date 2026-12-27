"""Customers and loyalty tiers."""

from .errors import Conflict, ValidationError

TIERS = (("gold", 100_000), ("silver", 25_000), ("standard", 0))


class Customers:
    def __init__(self, store):
        self.store = store

    def register(self, name, email):
        email = (email or "").strip().lower()
        if not (name or "").strip():
            raise ValidationError("name is required")
        if email.count("@") != 1 or email.startswith("@") or email.endswith("@"):
            raise ValidationError("email is not valid")
        if self.store.find("customers", email=email):
            raise Conflict(f"{email} is already registered")
        return self.store.insert(
            "customers", {"name": name.strip(), "email": email, "lifetime_spend": 0}
        )

    def get(self, customer_id):
        return self.store.get("customers", customer_id)

    def find_by_email(self, email):
        matches = self.store.find("customers", email=email.strip().lower())
        return matches[0] if matches else None

    def add_spend(self, customer_id, amount):
        """Change lifetime spend. `amount` may be negative; the total never drops below zero."""
        spend = max(0, self.get(customer_id)["lifetime_spend"] + amount)
        return self.store.update("customers", customer_id, lifetime_spend=spend)

    def tier(self, customer_id):
        spend = self.get(customer_id)["lifetime_spend"]
        return next(name for name, minimum in TIERS if spend >= minimum)
