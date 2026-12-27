"""Exceptions shared by every service."""


class ShopError(Exception):
    """Base class for expected errors."""


class NotFound(ShopError):
    """The requested record does not exist."""


class ValidationError(ShopError):
    """The caller supplied bad input."""


class Conflict(ShopError):
    """The request is valid but not allowed in the current state."""
