"""Exercise the self-hosted direct backend's generics, including its specialization cache."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile
import os


SOURCE = """
fn keep<T>(x: T) -> T { return x }
fn forward<U>(x: U, n: Int32) -> U {
    if n == 0 { return keep(x) }
    return forward(x, n-1)
}
fn choose<A,B>(x: A, witness: B) -> A { return x }
fn capture<T>(x: T) -> Fn<T> { return fn() -> T { return keep(x) } }
fn main() -> Int32 {
    let a = Map{1: 19}
    let b = Map{2: "nested"}
    let f = capture(23)
    let h = capture("closure")
    print(forward(choose(a,b)[1],2) + f())
    print(forward(choose(b,a)[2],1))
    print(choose(a,b)[1])
    print(h())
    return 0
}
"""
BAD = [
    ("fn same<T>(a: T, b: T) -> T { return a } fn main() -> Int32 { return same(1,true) }",
     "generic parameter T inferred as both Int32 and Bool"),
    ("fn grow<T>(x: T) -> Int32 { return grow([x]) } fn main() -> Int32 { return grow(0) }",
     "generic instantiation depth exceeds 32"),
]


def run(cmd, work):
    return subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=90)


def check(compiler, runtime, clang):
    with tempfile.TemporaryDirectory(prefix="lf-specialize-") as tmp:
        work = Path(tmp)
        source = work / "sample.lf"
        source.write_text(SOURCE, encoding="utf8")
        result = run([compiler, source, "--emit-llvm"], work)
        assert result.returncode == 0, (result.stdout, result.stderr)
        ir = result.stdout
        for name in ("forward", "capture", "choose", "keep"):
            # Recursion, nested calls and same-type repetitions share instances.
            # Distinct LanFlow types must remain distinct, even if both lower to ptr.
            matches = re.findall(r"^define [^\n@]*@(g_[0-9]+_" + name + r")\(", ir, re.M)
            assert len(matches) == len(set(matches)) == 2, (name, matches)
        assert re.search(r"call i32 @g_\d+_keep\(i32 ", ir), "erased scalar call"
        assert re.search(r"call ptr @g_\d+_keep\(ptr ", ir), "missing reference call"
        (work / "unit.ll").write_text(ir, encoding="utf8")
        for level in ("0", "3"):
            exe = work / ("unit.exe" if os.name == "nt" else "unit")
            cmd = [clang, "-O" + level, "unit.ll", runtime, "-o", exe]
            if os.name != "nt":
                cmd.append("-pthread")
            linked = run(cmd, work)
            assert linked.returncode == 0, linked.stderr
            actual = run([exe], work)
            assert (actual.returncode, actual.stdout, actual.stderr) == (0, "42\nnested\n19\nclosure\n", ""), actual
        for text, reason in BAD:
            source.write_text(text, encoding="utf8")
            rejected = run([compiler, source, "--emit-llvm"], work)
            assert rejected.returncode != 0 and reason in rejected.stdout + rejected.stderr, rejected


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("compiler", type=lambda x: Path(x).resolve())
    p.add_argument("runtime", type=lambda x: Path(x).resolve())
    p.add_argument("--clang", default="clang")
    args = p.parse_args()
    check(args.compiler, args.runtime, args.clang)
    print("generic specialization: typed direct calls, instance reuse, closure and rejection checks passed")
