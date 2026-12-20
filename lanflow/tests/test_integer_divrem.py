from lanflow.compiler import run_source
from lanflow.ir import _fold
from lanflow.numeric import divide, remainder


def test_signed_divrem():
    for a, b, q, r in [(7, 3, 2, 1), (-7, 3, -2, -1), (7, -3, -2, 1),
                        (-7, -3, 2, -1), (-1, 2, 0, -1), (0, -3, 0, 0),
                        (-2147483648, 3, -715827882, -2), (2147483647, -1, -2147483647, 0)]:
        assert (divide(a, b), remainder(a, b)) == (q, r)
        for op, expected in [("/", q), ("%", r)]:
            assert _fold(op, (str(a), str(b))) == str(expected)
            source = f"fn main() -> Int32 {{ return {a} {op} {b} }}"
            assert run_source(source) == expected


def test_float_and_unfoldable_zero():
    assert _fold("/", ("7.0", "2.0")) == "3.5"
    for op in ("/", "%"):
        assert _fold(op, ("7", "0")) is None


def test_divrem_in_typed_function():
    src = """fn f(x: Int32, y: Int32) -> Int32 { return (x / y) * 10 + x % y }
fn main() -> Int32 { return f(-7, 3) }"""
    assert run_source(src) == -21
