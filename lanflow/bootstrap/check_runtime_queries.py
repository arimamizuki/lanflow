"""Check direct runtime query contracts at the IR boundary and at execution.

Run: python -m bootstrap.check_runtime_queries --compiler build/direct/stage3
     --runtime build/direct/llvm_runtime.o --clang clang-20
"""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

PROGRAM = """fn main() -> Int32 {
    let args = program_args()
    if len(args) != 2 || args[0] != "first" { return 1 }
    let bad: Option<Int32> = none()
    let good: Option<Int32> = some(7)
    var result = 0
    try { result = unwrap(good) result = unwrap(bad) return 2 }
    catch msg {
        if msg != "unwrap called on none" || result != 7 { return 3 }
        result = unwrap(good)
    }
    if program_args()[1] != "second" || result != 7 { return 4 }
    return 0
}
"""

# Append independent callers of the actual emitted runtime declarations. An
# unknown external call can change TLS, but cannot change the address of b_args.
PROBES = """
declare void @opaque_mutation()
define i32 @unchanged_tls() {
  %a = call i32 @lf_pending()
  %b = call i32 @lf_pending()
  %x = sub i32 %a, %b
  ret i32 %x
}
define i32 @possibly_changed_tls() {
  %a = call i32 @lf_pending()
  call void @opaque_mutation()
  %b = call i32 @lf_pending()
  %x = sub i32 %a, %b
  ret i32 %x
}
define i32 @possibly_changed_args_kind() {
  %a = call ptr @lf_program_args()
  %before = load i32, ptr %a
  call void @opaque_mutation()
  %b = call ptr @lf_program_args()
  %after = load i32, ptr %b
  %x = sub i32 %before, %after
  ret i32 %x
}
define i1 @same_args_address() {
  %a = call ptr @lf_program_args()
  call void @opaque_mutation()
  %b = call ptr @lf_program_args()
  %x = icmp eq ptr %a, %b
  ret i1 %x
}
"""


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, check=True,
                          timeout=60).stdout


def function(ir, name):
    m = re.search(r"^define [^\n]*@" + name + r"\([^\n]*\n(.*?)^}", ir, re.M | re.S)
    if not m:
        raise AssertionError(f"missing probe: {name}")
    return m.group(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--clang", default="clang")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="lf-runtime-queries-") as temp:
        work = Path(temp)
        source, ir = work / "queries.lf", work / "program.ll"
        source.write_text(PROGRAM, encoding="utf-8")
        emitted = run(args.compiler.resolve(), source, "--emit-llvm")
        ir.write_text(emitted, encoding="utf-8")
        for opt in ("-O0", "-O3"):
            exe = work / "run.exe"
            run(args.clang, opt, "-pthread", ir, args.runtime.resolve(), "-o", exe)
            run(exe, "first", "second")
        ir.write_text(emitted + PROBES, encoding="utf-8")
        optimized = run(args.clang, "-O3", "-S", "-emit-llvm", ir, "-o", "-")
        unchanged = function(optimized, "unchanged_tls")
        changed = function(optimized, "possibly_changed_tls")
        address = function(optimized, "same_args_address")
        assert "ret i32 0" in unchanged and "@lf_pending" not in unchanged, unchanged
        assert changed.count("@lf_pending(") == 2, changed
        assert "ret i1 true" in address and "@lf_program_args" not in address, address
        arg_value = function(optimized, "possibly_changed_args_kind")
        assert arg_value.count("load i32") == 2, arg_value
        assert "@opaque_mutation(" in changed and "@opaque_mutation(" in address
    print("runtime queries: O0/O3 execution and 4 optimized IR probes passed")


if __name__ == "__main__":
    main()
