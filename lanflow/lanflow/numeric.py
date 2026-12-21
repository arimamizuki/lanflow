"""Shared interpreter and constant-folder arithmetic."""

UINT_BITS = {"UInt8": 8, "UInt16": 16, "UInt32": 32, "UInt64": 64}


def scalar_cast(value, target):
    if target == "Float64":
        return float(value)
    if target == "Int32":
        if isinstance(value, float):
            return saturating_i32(value)
        return ((value + (1 << 31)) & 0xffffffff) - (1 << 31)
    if target in UINT_BITS:
        return value & ((1 << UINT_BITS[target]) - 1)
    return value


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


def saturating_i32(value: float | int) -> int:
    """Truncate toward zero, matching LLVM fptosi.sat.i32.f64."""
    if value != value:
        return 0
    return int(max(-2147483648, min(2147483647, value)))
