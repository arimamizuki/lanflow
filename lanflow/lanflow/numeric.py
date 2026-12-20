"""Shared interpreter and constant-folder arithmetic."""


def divide(a, b):
    """Integer division truncates toward zero without a float conversion."""
    if isinstance(a, int) and isinstance(b, int):
        q = abs(a) // abs(b)
        return -q if (a < 0) != (b < 0) else q
    return a / b


def remainder(a, b):
    """Keep a == b * divide(a, b) + remainder(a, b) for integers."""
    if isinstance(a, int) and isinstance(b, int):
        return a - b * divide(a, b)
    return a % b
