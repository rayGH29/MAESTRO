"""Wires the services together."""

from datetime import datetime

from .catalog import Catalog
from .coupons import Coupons
from .customers import Customers
from .events import EventBus
from .inventory import Inventory
from .notifications import Notifications
from .orders import Orders
from .payments import Payments
from .pricing import Pricing
from .returns import Returns
from .storage import Store


class App:
    def __init__(self, store=None, clock=datetime.now):
        self.store = store or Store()
        self.clock = clock
        self.events = EventBus()
        self.catalog = Catalog(self.store)
        self.inventory = Inventory(self.store, self.catalog)
        self.customers = Customers(self.store)
        self.coupons = Coupons(self.store)
        self.pricing = Pricing(self.coupons)
        self.payments = Payments(self.store)
        self.notifications = Notifications(self.store)
        self.orders = Orders(self)
        self.returns = Returns(self)
