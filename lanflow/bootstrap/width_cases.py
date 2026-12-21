"""Portable, exact integer boundary checks. No machine-size exit codes."""
from bootstrap.check_direct import Case


def zero_cases():
    for bits in (8, 16, 32, 64):
        for name, op in (("div", "/"), ("rem", "%")):
            yield Case("trap", f"u{bits}_{name}_zero", 0, "", f"""
fn calculate(x: UInt{bits}, y: UInt{bits}) -> UInt{bits} {{ return x {op} y }}
fn main() -> Int32 {{
    let high: UInt{bits} = {1 << (bits-1)}
    print(calculate(high, 0))
    return 0
}}
""")


def cases(bits):
    typ = f"UInt{bits}"
    high = 1 << (bits - 1)
    maximum = (high << 1) - 1
    mask = (1 << min(bits, 32)) - 1
    yield Case("width", f"u{bits}_dynamic", 42, "42\n", f"""
record Box {{ value: {typ} }}
fn narrow(src: Int32) -> {typ} {{
    let x: {typ} = src
    var b = Box {{ value: x }}
    b.value = src
    var a: Array<{typ}> = [0]
    a[0] = src
    if a[0] != b.value {{ return 0 }}
    return x
}}
fn main() -> Int32 {{ print(narrow(42)) return 42 }}
""")
    yield Case("width", f"u{bits}_scalar", 42, f"{maximum}\n{high}\n0\n", f"""
fn twice(x: {typ}, by: {typ}) -> {typ} {{
    return x << by
}}
fn main() -> Int32 {{
    let top: {typ} = {maximum}
    let high: {typ} = 0x{high:X}
    let zero: {typ} = 0
    let count: {typ} = {bits}
    if top + 1 != zero || zero - 1 != top || top * top != 1 {{ return 1 }}
    if (high >> {bits-1}) != 1 || high < 1 || top / 2 != {high-1} || top % 2 != 1 {{ return 2 }}
    if (top >> count) != top || twice(top, count+1) != {maximum-1} {{ return 3 }}
    if (top ^ high) != {high-1} || (high & top) != high || (high | zero) != high {{ return 4 }}
    print(top)
    print(high)
    print(top+1)
    return 42
}}
""")
    yield Case("width", f"u{bits}_context", 42, f"{maximum}\n", f"""
fn last() -> {typ} {{ return {maximum} }}
fn id<T>(x: T) -> T {{ return x }}
fn inc(x: {typ}) -> {typ} {{ return x+1 }}
fn main() -> Int32 {{
    let x: {typ} = {maximum}
    if inc({maximum}) != 0 || last() != id(x) {{ return 1 }}
    let narrowed = (x as UInt8)
    if narrowed != 255 {{ return 2 }}
    let extended = narrowed as {typ}
    if extended != 255 {{ return 3 }}
    let lower = x as UInt32
    if lower != {mask} {{ return 4 }}
    print(id(x))
    return 42
}}
""")
    other = (1 << 32) + 1 if bits == 64 else high
    yield Case("width", f"u{bits}_container", 42, f"{maximum}\n{other}\n", f"""
record Item {{ x: {typ} }}
fn read(xs: Array<{typ}>) -> {typ} {{ return xs[1] }}
fn main() -> Int32 {{
    let top: {typ} = {maximum}
    let key: {typ} = {other}
    let one: {typ} = 1
    var v = Item {{ x: top }}
    var items = [top,key]
    var dict = Map{{key: key, one: top}}
    items[1] = read(items)+1
    v.x = v.x + 1
    if v.x != 0 || read(items) != key+1 || len(dict) != 2 {{ return 1 }}
    print(dict[one])
    print(dict[key])
    return 42
}}
""")
    yield Case("width", f"u{bits}_module", 42, f"{maximum}\n", f"""module app
import numbers
fn main() -> Int32 {{
    let all: {typ} = 0x{maximum:X}
    let items: Array<{typ}> = [0, {maximum}]
    var index: Map<{typ},{typ}> = Map{{0: 1, {maximum}: 0}}
    index[0] = roundtrip(items[1])
    if index[0] != all || index[all] != 0 {{ return 1 }}
    let wide = all as UInt64
    if wide != {maximum} {{ return 2 }}
    let negative = -1
    if (negative as {typ}) != all {{ return 3 }}
    print(roundtrip(all))
    return 42
}}
""", (("numbers", f"module numbers\nfn roundtrip(n: {typ}) -> {typ} {{ return n }}\n"),))


def rejected(bits):
    typ = f"UInt{bits}"
    for label, value in [("decimal", str(1 << bits)), ("hex", hex(1 << bits))]:
        yield {"name": f"u{bits}_{label}_overflow", "source": (
            f"fn main() -> Int32 {{ let n: {typ} = {value} print(n) return 0 }}"),
            "expected": f"integer literal out of range for {typ}"}
    yield {"name": f"u{bits}_operand_overflow", "source": (
        f"fn main() -> Int32 {{ let n: {typ} = 0 print(n + {1 << bits}) return 0 }}"),
        "expected": f"integer literal out of range for {typ}"}
    yield {"name": f"u{bits}_negative", "source": (
        f"fn main() -> Int32 {{ let n: {typ} = -1 print(n) return 0 }}"),
        "expected": f"integer literal out of range for {typ}"}
