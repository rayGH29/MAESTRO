"""Customer messages. Messages are queued, not sent."""

import string

from .errors import NotFound, ValidationError

TEMPLATES = {
    "order_placed": "Hi $name, we received order $order_id for $total.",
    "order_shipped": "Hi $name, order $order_id is on its way.",
    "order_cancelled": "Hi $name, order $order_id was cancelled.",
    "return_approved": "Hi $name, we refunded $amount for return $return_id.",
}


class Notifications:
    def __init__(self, store):
        self.store = store

    def queue(self, email, template, **values):
        if template not in TEMPLATES:
            raise NotFound(f"template {template} not found")
        try:
            body = string.Template(TEMPLATES[template]).substitute(values)
        except KeyError as error:
            raise ValidationError(f"missing value {error.args[0]}") from None
        return self.store.insert(
            "messages", {"email": email, "template": template, "body": body}
        )

    def queued(self, email=None):
        return self.store.find("messages", **({"email": email} if email else {}))
