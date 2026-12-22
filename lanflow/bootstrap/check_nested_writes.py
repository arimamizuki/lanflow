"""Regression: checked read/modify/write with a fixed array slot and value snapshot."""
import argparse
from pathlib import Path
import re
import tempfile

from bootstrap.check_direct import EXE, HERE, find_tool
from bootstrap.check_stability import command, FLAGS, THREADS

BAD = """record R { x:Int32 }
fn rhs() -> Int32 { let b = Map{"z":1} return b["absent"] }
fn main() -> Int32 { var a = [R{x:1}] a[-1].x = rhs() return 0 }
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--reference", action="store_true")
    parser.add_argument("--clang", default=find_tool("clang", "clang-20"))
    args = parser.parse_args()
    build = args.build.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="lf-nested-write-") as temp:
        work = Path(temp)
        bad = work/"bad.lf"
        bad.write_text(BAD, encoding="utf8")
        regular = HERE/"direct_nested_writes.lf"
        # Direct-LLVM compatibility case, NOT a cross-backend language oracle:
        # the frozen C11 backend writes via a live pointer into the replaced
        # element; frozen direct LLVM rebuilds from the pre-RHS record value.
        compat = HERE/"direct_replace_parent_probe.lf"
        for src, status, out, err in [
            (regular, 0, "42\n", ""),
            (compat, 0, "42\n2\n", ""),
            (bad, 70, "", "bootstrap: index out of range\n"),
        ]:
            ir, exe = work/"program.ll", work/("program"+EXE)
            row = {}
            command(row,"emit",[build/("lanflow-native"+EXE),src,"emit-llvm","-o",ir],work)
            if not args.reference and src == regular:
                # Inspect update(rows, i). The other helper uses a legitimate
                # box for atomic_add, and main intentionally exercises a map.
                funcs = re.findall(r"^define [^\n]*@lf\d+\(ptr %arg0, i32 %arg1\) [^\n]*\{(.*?)^\}",
                                   ir.read_text(), re.M | re.S)
                if len(funcs) != 1:
                    raise RuntimeError("isolated dynamic-index mutator missing")
                body = funcs[0]
                if any(op in body for op in ("call ptr @lf_at(", "call void @lf_put(", "call ptr @lf_int(")):
                    raise RuntimeError("generic allocation/dispatch in typed nested update")
                if (body.count("call ptr @lf_array_slot("), body.count("call ptr @lf_with_pair("),
                    body.count("call void @lf_write_i32(")) != (1, 1, 1):
                    raise RuntimeError("expected one checked slot, one fused nested copy and one scalar write")
            for opt in ("-O0","-O3"):
                command(row,"cc",[args.clang,*FLAGS,opt,ir,build/"llvm_runtime.o",*THREADS,"-o",exe],work)
                command(row,"run",[exe],work,status,out,err)
    print("Nested record writes: aliasing RHS, snapshot, map fallback, bounds and exact-once index passed O0/O3")


if __name__ == "__main__":
    main()
