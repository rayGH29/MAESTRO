"""Synchronous event bus that also keeps a history."""


class EventBus:
    def __init__(self):
        self._handlers = {}
        self.history = []

    def subscribe(self, name, handler):
        self._handlers.setdefault(name, []).append(handler)

    def publish(self, name, **payload):
        self.history.append((name, payload))
        for handler in self._handlers.get(name, []):
            handler(**payload)
