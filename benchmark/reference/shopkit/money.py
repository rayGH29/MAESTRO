"""Money helpers. All amounts are integer cents."""


def round_half_up(numerator, denominator):
    """Divide two non-negative integers, rounding halves up."""
    return (2 * numerator + denominator) // (2 * denominator)


def basis_points(amount, points):
    """Return `points` hundredths of a percent of `amount`."""
    return round_half_up(amount * points, 10_000)


def format_cents(amount):
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    return f"{sign}{amount // 100}.{amount % 100:02d}"
