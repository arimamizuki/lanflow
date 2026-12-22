"""Paired regressions for checked/proven slots. Use the *self-hosted* compiler.

python3 bootstrap/check_range_access.py BUILD/stage3 BUILD/llvm_runtime.o --clang clang-20 --native BUILD/lanflow-native
"""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent

# Each case checks its generated user code, excluding private runtime helpers.
# Tuple: name, source, number of proven accesses, checked accesses, snapshots,
# expected exit status, stdout, stderr. None disables one structural assertion.
CASES = [
    ("alias_and_range",
     """fn main() -> Int32 { let data = [10,11,21] let alias = data
        var sum = 0 for i in 0..len(alias) { sum = sum + data[i] }
        print(sum) return 0 }""", 1, 0, 0, 0, "42\n", ""),
    ("nested_shadow",
     """fn main() -> Int32 { let a = [10,11,21] var sum = 0
        for i in 1..3 { for i in 0..1 { sum = sum+a[i] } sum = sum+a[i] }
        print(sum) return 0 }""", 2, 0, 0, 0, "52\n", ""),
    ("unknown_and_effectful_projection",
     """record Cell { value: Int32 }
        fn project(a: Array<Cell>, i: Int32) -> Int32 { return a[i].value }
        fn main() -> Int32 { let a = [Cell { value:42 }] let n = atomic(0)
        print(a[atomic_add(n,1)].value+project(a,0)-42)
        return atomic_load(n)-1 }""", 0, 2, 0, 0, "42\n", ""),
    ("repeated_fields",
     """record Pair { x:Int32, y:Int32 }
        fn sum(p: Array<Pair>, i: Int32) -> Int32 { return p[i].x+p[i].y }
        fn main() -> Int32 { print(sum([Pair { x:10, y:32 }],0)) return 0 }""",
     0, 1, 0, 0, "42\n", ""),
    ("independent_effectful_keys",
     """record Pair { x:Int32, y:Int32 }
        fn main() -> Int32 { let p=[Pair {x:10,y:1},Pair {x:2,y:32}] let n=atomic(0)
        print(p[atomic_add(n,1)].x+p[atomic_add(n,1)].y) return atomic_load(n)-2 }""",
     0, 2, 0, 0, "42\n", ""),
    ("unrelated_arrays",
     """fn f(a:Array<Int32>, b:Array<Int32>, i:Int32) -> Int32 { return a[i]+b[i] }
        fn main() -> Int32 { print(f([10],[32],0)) return 0 }""",
     0, 2, 0, 0, "42\n", ""),
    ("boolean_short_circuit",
     """fn check(a:Array<Bool>, i:Int32) -> Bool { return a[i] || a[i] }
        fn main() -> Int32 { if check([true],0) { print(42) } return 0 }""",
     0, 2, 0, 0, "42\n", ""),
    ("escaping_snapshots",
     """record Pair { a:Int32, b:Int32 }
        fn get(data:Array<Pair>, k:Int32) -> Pair { return data[k] }
        fn main() -> Int32 { var data = [Pair { a:12,b:30 }]
        let old=get(data,0) data[0]=Pair { a:1,b:0 }
        print(old.a+old.b) return 0 }""", 0, 1, 1, 0, "42\n", ""),
    ("negative_start",
     """fn main() -> Int32 { let a = [42] for i in -1..1 { print(a[i]) } return 0 }""",
     0, 1, 0, 70, "", "bootstrap: index out of range\n"),
    ("one_past",
     """fn main() -> Int32 { let a = [1] for i in 1..2 { print(a[i]) } return 0 }""",
     0, 1, 0, 70, "", "bootstrap: index out of range\n"),
    ("zero_iterations",
     """fn main() -> Int32 { let a = [42] for i in 2..0 { print(a[i]) } return 0 }""",
     0, 1, 0, 0, "", ""),
    ("unrelated_length",
     """fn main() -> Int32 { let a = [42] let b = [1,2]
        for i in 1..len(b) { print(a[i]) } return 0 }""",
     0, 1, 0, 70, "", "bootstrap: index out of range\n"),
    ("rebound_array",
     """fn main() -> Int32 { var a = [10,20] for i in 1..2 {
        a=[42] print(a[i]) } return 0 }""", 0, 1, 0, 70, "", "bootstrap: index out of range\n"),
]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--native", type=Path, help="also exercise the installed native build driver")
    args = parser.parse_args()
    compiler, runtime = args.compiler.resolve(), args.runtime.resolve()
    flags = ["-pthread"] if os.name != "nt" else ["-lws2_32"]
    with tempfile.TemporaryDirectory(prefix="lanflow-range-access-") as tmp:
        work = Path(tmp)
        for name, source, proven, checked, snapshots, rc, stdout, stderr in CASES:
            f = work / (name+".lf")
            f.write_text(source+"\n", encoding="utf-8")
            for backend, suffix in [("--emit-c", ".c"), ("--emit-llvm", ".ll")]:
                p = subprocess.run([compiler, f, backend], capture_output=True, timeout=30)
                if p.returncode:
                    raise AssertionError((name, backend, p.returncode, p.stdout, p.stderr))
                artifact = f.with_suffix(suffix)
                artifact.write_bytes(p.stdout)
                if suffix == ".ll":
                    user = p.stdout.decode().split("define private ")[0]
                    for symbol, count in [("lf_proven_slot", proven), ("lf_array_slot", checked),
                                          ("lf_snapshot", snapshots)]:
                        got = user.count("call ptr @"+symbol+"(")
                        if count is not None and got != count:
                            raise AssertionError((name, symbol, got, count))
                for opt in ["-O0","-O3"]:
                    exe = f.with_suffix(".exe")
                    extra = [str(runtime)] if suffix == ".ll" else ["-std=c11", "-I", str(HERE)]
                    subprocess.run([args.clang, "-Wno-override-module", opt, artifact, *extra,
                                    *flags, "-o", exe], check=True, timeout=30)
                    run = subprocess.run([exe], capture_output=True, text=True, timeout=5)
                    got = run.returncode, run.stdout, run.stderr
                    if got != (rc, stdout, stderr):
                        raise AssertionError((name, backend, opt, got, (rc, stdout, stderr)))
            if args.native and name in ("repeated_fields", "negative_start"):
                exe = work / (name+"-native.exe")
                subprocess.run([args.native.resolve(), f, "build", "-o", exe, "--opt", "3"],
                               check=True, timeout=30)
                run = subprocess.run([exe], capture_output=True, text=True, timeout=5)
                if (run.returncode, run.stdout, run.stderr) != (rc, stdout, stderr):
                    raise AssertionError((name, "native driver", run))
            print(name, "ok")
if __name__ == "__main__":
    main()

