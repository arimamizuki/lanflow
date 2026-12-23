"""Paired regressions for checked/proven slots. Use the *self-hosted* compiler.

python3 bootstrap/check_range_access.py BUILD/stage3 BUILD/llvm_runtime.o --clang clang-20 --native BUILD/lanflow-native
"""
import argparse
import os
import re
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
     0, 0, 0, 0, "42\n", ""),
    ("boxed_independent_effectful_keys",
     """record Pair { x:Int32, y:Int32 }
        fn main() -> Int32 { let rows=[Pair {x:10,y:1},Pair {x:2,y:32}] let p=rows let n=atomic(0)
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
        print(old.a+old.b) return 0 }""", 0, 1, 2, 0, "42\n", ""),
    ("separate_getters_after_store",
     """record Item { v:Int32 }
        fn get(a:Array<Item>, i:Int32) -> Int32 { let tmp=a[i] return tmp.v }
        fn main() -> Int32 { var a=[Item {v:1}] let old=get(a,0)
          a[0]=Item {v:41} print(old+get(a,0)) return 0 }""",
     None, None, None, 0, "42\n", ""),
    ("oob_untaken",
     """fn at(a:Array<Int32>, i:Int32) -> Int32 { return a[i] }
        fn choose(a:Array<Int32>, i:Int32, use:Bool) -> Int32 {
          if use { return at(a,i)+at(a,i) } return 42 }
        fn main() -> Int32 { print(choose([0],-1,false)) return 0 }""",
     None, None, None, 0, "42\n", ""),
    ("key_fails_first",
     """fn main() -> Int32 { let a=[42] let b=Map{0:0} return a[b[1]] }""",
     None, None, None, 70, "", "bootstrap: missing key\n"),
    ("dynamic_accessor_pair",
     """record Sample { p:Int32, q:Int32 }
        fn first(a:Array<Sample>, i:Int32) -> Int32 { let r=a[i] return r.p }
        fn second(a:Array<Sample>, i:Int32) -> Int32 { let r=a[i] return r.q }
        fn main() -> Int32 { let a=[Sample {p:11,q:31},Sample {p:0,q:17}]
          let i=len(program_args()) let x=first(a,i) let y=second(a,i)
          print(x+y) return 0 }""", None, None, None, 0, "42\n", ""),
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
                    if name == "independent_effectful_keys":
                        # Both atomic results must be checked independently, then the
                        # exact checked SSA index must feed its own scalar lane load.
                        chain = re.compile(
                            r"(?P<key>%\w+) = call ptr @lf_atomic_add\(ptr (?P<atomic>%\w+), ptr %\w+\)\s+"
                            r"(?P<idx>%\w+) = call i32 @lf_scalar\(ptr (?P=key)\)\s+"
                            r"call void @lf_soa_bounds\(i32 (?P=idx), i32 2\)\s+"
                            r"(?P<slot>%\w+) = getelementptr i32, ptr (?P<lane>%\w+), i32 (?P=idx)\s+"
                            r"(?P<val>%\w+) = load i32, ptr (?P=slot)")
                        refs = [m.groupdict() for m in chain.finditer(user)]
                        lanes = re.findall(r"call void @lf_soa_init_i32\(ptr (%\w+), i32 0,", user)
                        guard = re.search(r"define private void @lf_soa_bounds\([^}]+}", p.stdout.decode())
                        checks = ["icmp ult i32 %idx, %count", "br i1 %ok, label %good, label %bad",
                                  "bad: call void @lf_array_oob(ptr @lf.soa.empty, i32 %idx)",
                                  "unreachable", "good: ret void"]
                        if (len(refs) != 2 or [x["lane"] for x in refs] != lanes or len(set(lanes)) != 2
                                or refs[0]["atomic"] != refs[1]["atomic"] or refs[0]["key"] == refs[1]["key"]
                                or user.count("call ptr @lf_atomic_add(") != 2
                                or user.count("call void @lf_soa_bounds(") != 2
                                or not guard or any(token not in guard[0] for token in checks)):
                            raise AssertionError((name, "ordered independent checked column reads", refs, lanes))
                    if name == "escaping_snapshots":
                        # get(data,k) must snapshot the array element, while the
                        # later record store must copy into the checked destination.
                        # Checking only the module-wide count could hide a removed read
                        # snapshot behind an unrelated extra store (or vice versa).
                        def slots(helper):
                            return set(re.findall(r"^\s*(%[A-Za-z0-9_.]+) = call ptr @"
                                                  + helper + r"\(", user, re.MULTILINE))
                        read, write = slots("lf_array_slot"), slots("lf_array_write_slot")
                        copies = re.findall(r"call ptr @lf_snapshot\(ptr (%[A-Za-z0-9_.]+), "
                                            r"ptr (%[A-Za-z0-9_.]+)\)", user)
                        if (len(read) != 1 or len(write) != 1 or len(copies) != 2 or
                                sorted((src in read, dst in write) for src, dst in copies) !=
                                [(False, True), (True, False)]):
                            raise AssertionError((name, "read and write snapshots", read, write, copies))
                    if name == "dynamic_accessor_pair":
                        # Unoptimized user IR has two genuinely separate accesses.
                        # After inlining the first successful guard dominates the
                        # second (one dynamic failure edge, not zero). Clang can
                        # add a tail-call marker; match the call itself.
                        out = subprocess.run([args.clang, "-O3", "-Wno-override-module",
                                              "-S", "-emit-llvm", artifact, "-o", "-"],
                                             capture_output=True, text=True, check=True, timeout=30)
                        n_cold = sum("call " in line and "@lf_array_oob(" in line for line in out.stdout.splitlines())
                        if user.count("call ptr @lf_array_slot(") != 2 or n_cold != 1:
                            raise AssertionError((name, "expected 2 checked reads -> 1 failure edge", n_cold))
                for opt in ["-O0","-O3"]:
                    exe = f.with_suffix(".exe")
                    extra = [str(runtime)] if suffix == ".ll" else ["-std=c11", "-I", str(HERE)]
                    subprocess.run([args.clang, "-Wno-override-module", opt, artifact, *extra,
                                    *flags, "-o", exe], check=True, timeout=30)
                    run = subprocess.run([exe], capture_output=True, text=True, timeout=5)
                    got = run.returncode, run.stdout, run.stderr
                    if got != (rc, stdout, stderr):
                        raise AssertionError((name, backend, opt, got, (rc, stdout, stderr)))
            if args.native and name in ("repeated_fields", "negative_start", "dynamic_accessor_pair", "key_fails_first"):
                exe = work / (name+"-native.exe")
                subprocess.run([args.native.resolve(), f, "build", "-o", exe, "--opt", "3"],
                               check=True, timeout=30)
                run = subprocess.run([exe], capture_output=True, text=True, timeout=5)
                if (run.returncode, run.stdout, run.stderr) != (rc, stdout, stderr):
                    raise AssertionError((name, "native driver", run))
            print(name, "ok")
if __name__ == "__main__":
    main()

