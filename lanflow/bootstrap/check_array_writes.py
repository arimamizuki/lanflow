"""Direct array assignment: by-value ABI, aliases, evaluation order, diagnostics."""
import argparse
from pathlib import Path
import tempfile

from bootstrap.check_direct import EXE, find_tool
from bootstrap.check_stability import FLAGS, THREADS, command

MIXED = """record R { x: Int32 }
fn identity(x: R) -> R { return x }
fn main() -> Int32 {
    var a = [R{x:1},R{x:9}]
    var alias = a
    let copy = identity(a[0])
    alias[0] = a[1]
    alias[1] = R{x:42}
    if a[0].x != 9 || a[1].x != 42 || copy.x != 1 { return 1 }
    var m = Map{"x":1}
    m["x"] = 42
    if m["x"] != 42 { return 2 }
    var z = [false]
    z[0] = true
    var d = [0.5]
    d[0] = -1.25
    if !z[0] || d[0] != -1.25 { return 3 }
    var i = [0]
    i[0] = -13
    if i[0] != -13 { return 4 }
    WIDTHS
    print(42)
    return 0
}
"""
ORDER = """fn index() -> Int32 { print(1) return INDEX }
fn value() -> Int32 { print(2) return 42 }
fn main() -> Int32 { var a = [0] a[index()] = value() print(a[0]) return 0 }
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", required=True, type=Path)
    p.add_argument("--clang", default=find_tool("clang", "clang-20"))
    args = p.parse_args()
    build = args.build.resolve(strict=True)
    widths = []
    for bits in (8, 16, 32, 64):
        val = (1 << bits) - 1
        widths += [f"var u{bits}: Array<UInt{bits}> = [0]",
                   f"let w{bits}: UInt{bits} = {val}",
                   f"u{bits}[0] = w{bits}",
                   f"if u{bits}[0] != w{bits} {{ return 5 }}"]
    cases = [("values", MIXED.replace("WIDTHS", "\n".join(widths)), 0, "42\n", "")]
    for i in ("0", "-1", "2147483647"):
        cases.append(("order" + i, ORDER.replace("INDEX", i), 0 if i == "0" else 70,
                      "1\n2\n42\n" if i == "0" else None,
                      "" if i == "0" else "bootstrap: array bound\n"))
    cases.append(("rhs_first", "fn main() -> Int32 { var a = [0] let b = [1] a[-1] = b[2] return 0 }",
                  70, None, "bootstrap: index out of range\n"))
    with tempfile.TemporaryDirectory(prefix="lf-write-") as tmp:
        work = Path(tmp)
        for name, source, status, out, err in cases:
            row = {}
            lf, ir, exe = work/(name+".lf"), work/(name+".ll"), work/(name+EXE)
            lf.write_text(source, encoding="utf8")
            command(row, "emit", [build/("lanflow-native"+EXE), lf, "emit-llvm", "-o", ir], work)
            if "call ptr @lf_array_write_slot(" not in ir.read_text(encoding="utf8"):
                raise RuntimeError("typed array write missing")
            for opt in ("-O0", "-O3"):
                command(row, "link", [args.clang,*FLAGS,opt,ir,build/"llvm_runtime.o",*THREADS,"-o",exe],work)
                command(row, "run", [exe], work, status, out, err)
    print("Array writes: scalar/record/map semantics, order and bounds passed at O0/O3")


if __name__ == "__main__":
    main()
