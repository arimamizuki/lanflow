"""Check generated loads, snapshot lifetime, and the exact bounds diagnostic."""
from pathlib import Path
import argparse
import json
import re
import tempfile

from bootstrap.check_direct import EXE, HERE, find_tool
from bootstrap.check_stability import command, FLAGS, THREADS

BAD = "fn main() -> Int32 {\n    let xs = [6,7,8]\n    return xs[INDEX]\n}\n"
ESCAPE = """record Item { x: Int32 }
fn make(xs: Array<Item>) -> Fn<Int32> {
    let x = xs[0]
    return fn() -> Int32 { return x.x }
}
fn main() -> Int32 {
    var xs = [Item { x: 42 }]
    let f = make(xs)
    xs[0] = Item { x: 99 }
    if f() != 42 { return 1 }
    print(42)
    return 0
}
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--clang", default=find_tool("clang","clang-20"))
    p.add_argument("--reference",action="store_true",help="accept the pre-optimization IR shape")
    args = p.parse_args()
    build = args.build.resolve(strict=True)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    rows = []
    cases = [("snapshots",(HERE/"direct_snapshot.lf").read_text(encoding="utf8"),1),
             ("passes",(HERE.parent/"benchmarks"/"rays"/"passes.lf").read_text(encoding="utf8"),0),
             ("closure",ESCAPE,0)]
    cases += [("bounds"+str(i),BAD.replace("INDEX",n),0)
              for i,n in enumerate(("-1","3","(-2147483647-1)","2147483647"))]
    cases.append(("boundsRebound", BAD.replace("let xs","var xs").replace(
        "return xs[INDEX]", "xs = [1]\n    return xs[2]"),0))
    with tempfile.TemporaryDirectory(prefix="lf-read-") as tmp:
        work = Path(tmp)
        for name,source,slots in cases:
            row = dict(name=name)
            rows.append(row)
            try:
                lf,ir,exe = work/(name+".lf"),work/(name+".ll"),work/(name+EXE)
                lf.write_bytes(source.encode())
                command(row,"emit",[build/("lanflow-native"+EXE),lf,"emit-llvm","-o",ir],work)
                data = ir.read_text(encoding="utf8")
                # Count user-code accesses, not implementations of private helpers.
                # lf_array_slot itself may delegate after its dominating bounds test.
                bodies = re.findall(r"^define [^\n]*@(?:lf\d+|lift\d+|main)\([^\n]*\) [^\n]*\{.*?^\}",
                                    data, flags=re.MULTILINE | re.DOTALL)
                if not bodies:
                    raise RuntimeError("no generated user functions found")
                user_ir = "\n".join(bodies)
                row["local_slots"] = user_ir.count(" = alloca %BV")
                if not args.reference and ("call ptr @lf_array_slot(" not in user_ir or row["local_slots"]!=slots):
                    raise RuntimeError("unexpected descriptor lifetime or boxed index")
                if not args.reference:
                    proven = user_ir.count("call ptr @lf_proven_slot(")
                    if proven != int(name == "passes"):
                        raise RuntimeError(f"unexpected number of eliminated checks: {proven}")
                for opt in ("0","3"):
                    command(row,"cc"+opt,[args.clang,*FLAGS,"-O"+opt,ir,build/"llvm_runtime.o",*THREADS,"-o",exe],work)
                    if name.startswith("bounds"):
                        command(row,"run"+opt,[exe],work,70,"","bootstrap: index out of range\n")
                    else:
                        command(row,"run"+opt,[exe],work,0,"42\n")
                row["status"] = "pass"
            except (RuntimeError,OSError) as exc:
                row.update(status="fail",reason=str(exc))
                print(name,str(exc)[:180])
            args.output.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
    n = sum(r["status"]=="pass" for r in rows)
    print(f"{n}/{len(rows)} checked array programs at O0 and O3")
    return int(n!=len(rows))


if __name__=="__main__":
    raise SystemExit(main())
