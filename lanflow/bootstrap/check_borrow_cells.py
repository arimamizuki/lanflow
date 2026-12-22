"""Check binding storage for projected borrows in raw direct LLVM IR and at runtime.

Run from lanflow/: python -m bootstrap.check_borrow_cells --build build/selfhost --clang clang
"""
import argparse
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from bootstrap.check_direct import EXE, find_tool
from bootstrap.check_stability import FLAGS, THREADS


# Expected counts are for calls to lf_cell in generated functions, not for
# unrelated helpers or calls to lf_index_ref/lf_member_ref (still required).
CASES = {
    "array_element": (0, """fn main() -> Int32 {
        var xs = [2, 40]
        let p = &mut xs[1]
        *p = *p + 2
        return xs[1]
    }"""),
    "indexed_field": (0, """record Point { x: Int32 }
    fn main() -> Int32 {
        var xs = [Point { x: 40 }]
        let p = &mut xs[0].x
        *p = *p + 2
        return xs[0].x
    }"""),
    "record_collection": (0, """record Bag { items: Array<Int32> }
    fn main() -> Int32 {
        var b = Bag { items: [40] }
        let p = &mut b.items[0]
        *p = *p + 2
        return b.items[0]
    }"""),
    "map_alias_growth": (0, """fn main() -> Int32 {
        var xs = Map{0: 40}
        var alias = xs
        let p = &mut xs[0]
        for i in 1..50 { alias[i] = i }
        *p = *p + 2
        return xs[0]
    }"""),
    "field_of_binding": (1, """record Point { x: Int32 }
    fn main() -> Int32 {
        var p = Point { x: 40 }
        let r = &mut p.x
        *r = *r + 2
        return p.x
    }"""),
    "whole_and_element": (1, """fn update(x: &mut Array<Int32>) -> Unit { x[0] = 40 }
    fn main() -> Int32 {
        var xs = [0]
        update(&mut xs)
        let r = &mut xs[0]
        *r = *r + 2
        return xs[0]
    }"""),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--clang", default=find_tool("clang", "clang-20"))
    args = parser.parse_args()
    build = args.build.resolve(strict=True)
    compiler = build / ("lanflow-front" + EXE)
    verifier = build / ("verify-ssa" + EXE)
    with TemporaryDirectory(prefix="lf-cells-") as tmp:
        work = Path(tmp)
        for name, (expected, program) in CASES.items():
            source, ir, exe = (work / (name + suffix) for suffix in (".lf", ".ll", EXE))
            source.write_bytes(program.encode())
            emit = subprocess.run([compiler, source, "--emit-llvm"], capture_output=True, timeout=30)
            if emit.returncode:
                raise RuntimeError(f"{name}: emit failed: {emit.stdout!r} {emit.stderr!r}")
            ir.write_bytes(emit.stdout)
            calls = len(re.findall(rb"\bcall ptr @lf_cell\(", emit.stdout))
            if calls != expected:
                raise RuntimeError(f"{name}: expected {expected} binding cells, found {calls}")
            subprocess.run([verifier, ir], check=True, timeout=30, stdout=subprocess.DEVNULL)
            for opt in ("-O0", "-O3"):
                subprocess.run([args.clang, *FLAGS, opt, ir, build / "llvm_runtime.o",
                                *THREADS, "-o", exe], check=True, timeout=45)
                run = subprocess.run([exe], capture_output=True, timeout=15)
                if run.returncode != 42 or run.stderr or run.stdout:
                    raise RuntimeError(f"{name} {opt}: unexpected execution: {run}")
    print(f"{len(CASES)} binding-cell programs passed IR structure, SSA, O0 and O3")


if __name__ == "__main__":
    main()
