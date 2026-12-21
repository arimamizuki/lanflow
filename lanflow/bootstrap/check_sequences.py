"""Compile large arrays under a memory cap and check order, aliasing and effects."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
from benchmarks.bounded_run import bounded

EXE = ".exe" if os.name == "nt" else ""
SYSTEM = [] if EXE else ["-pthread", "-lm"]


def cases():
    for n in (31,32,33,64,1024,4096):
        yield f"zeros-{n}", ("fn main() -> Int32 { var a: Array<Int32> = [" + ",".join(["0"]*n)
                             + "] a[0]=42 print(a[0]+a["+str(n-1)+"]) return 0 }"), 42
    yield "constant", ("fn main() -> Int32 { let a = [" + ",".join(["2","3","4"]*15)
                       + "] print(a[34]*14) return 0 }"), 42
    yield "records", ("""record Item { value: Int32 }
fn main() -> Int32 {
 let x = Item {value: 24}
 let y = Item {value: 18}
 var rows = [""" + ",".join(["x","y"]*32) + """]
 rows[0] = y
 print(rows[0].value+rows[62].value)
 return 0
}"""), 42
    yield "end-change", ("fn main() -> Int32 { let a = [" + "7,"*64
                         + "35] print(a[64]+a[63]) return 0 }"), 42
    yield "effects", ("""fn bump(x: &mut Int32) -> Int32 {
 *x = *x+1
 return *x
}
fn main() -> Int32 {
 var x=0
 let a = [""" + ",".join(["bump(&mut x)"]*42) + """]
 if a[0] != 1 || a[41] != 42 { return 2 }
 print(x)
 return 0
}"""), 42
    yield "mixed", ("fn main() -> Int32 { let a = [" + ",".join(["(1,2)"]*34)
                    + "] print(len(a)+8) return 0 }"), 42


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mib", type=int, default=768)
    parser.add_argument("--reference", action="store_true", help="run the pre-optimization compiler")
    parser.add_argument("--clang", default=shutil.which("clang"))
    args = parser.parse_args()
    build = args.build.resolve(strict=True)
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for case, source, expected in cases():
        folder = out / case
        folder.mkdir()
        path, ir = folder/"main.lf", folder/"main.ll"
        path.write_bytes(source.encode())
        row = dict(name=case,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),steps=[])
        rows.append(row)

        def run(cmd, output=None):
            r = bounded(cmd, folder, args.mib, 60)
            row["steps"].append(r)
            if r["status"] != 0 or (output is not None and r["stdout"].strip() != str(output)):
                raise RuntimeError(str(r["status"]) + " " + r["stderr"][-160:])

        try:
            run([build/("lanflow-native"+EXE),path,"emit-llvm","--verbose","-o",ir])
            if "backend: selfhost SSA -> LLVM" not in row["steps"][0]["stderr"]:
                raise RuntimeError("unconfirmed backend")
            row["ir_bytes"] = ir.stat().st_size
            row["repeat"] = "call void @lf_repeat_items(" in ir.read_text(encoding="utf8")
            expected_repeat = (case.startswith("zeros-") and case != "zeros-31") or case in ("records", "constant")
            if not args.reference and row["repeat"] != expected_repeat:
                raise RuntimeError("unexpected repeated-prefix lowering")
            for level in ("-O0","-O3"):
                exe = folder/("run"+level+EXE)
                run([args.clang,level,"-Wno-override-module",ir,build/"llvm_runtime.o",*SYSTEM,"-o",exe])
                run([exe],expected)
            row["status"]="pass"
        except RuntimeError as e:
            row.update(status="failed",reason=str(e))
        print(case,row["status"],row.get("reason",""),flush=True)
        (out/"summary.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
    return int(any(r["status"]!="pass" for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
