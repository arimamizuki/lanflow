"""Inspect compiler-emitted functions before and after LLVM's pipeline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name=="nt" else ""


def functions(text):
    return re.findall(r"^define [^\n]* @lf\d+\([^\n]*\{.*?^\}",text,re.M|re.S)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,required=True)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--clang",default=shutil.which("clang") or shutil.which("clang-20"))
    args = p.parse_args()
    out=args.output.resolve()
    out.mkdir(exist_ok=False,parents=True)
    report=dict(source=hashlib.sha256((HERE/"passes.lf").read_bytes()).hexdigest(),steps=[],observations={})

    def save():
        (out/"proof.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")

    def execute(tag,cmd,stdout=None):
        row=dict(tag=tag,command=list(map(str,cmd)))
        report["steps"].append(row)
        try:
            r=subprocess.run(cmd,cwd=out,capture_output=True,timeout=60)
            row.update(status=r.returncode,stdout=r.stdout.decode("utf8","replace").replace("\r\n","\n"),
                       stderr=r.stderr.decode("utf8","replace"))
            if r.returncode or (stdout and row["stdout"]!=stdout):
                raise RuntimeError(row)
        finally:
            save()

    for label,build in (("before",args.baseline.resolve()),("after",args.build.resolve())):
        ir=out/(label+".ll")
        execute("emit",[build/("lanflow-native"+EXE),HERE/"passes.lf","emit-llvm","--verbose","-o",ir])
        source=ir.read_text(encoding="utf8")
        initial=functions(source)
        if len(initial)!=4 or "; LanFlow direct SSA" not in source:
            raise ValueError("expected four self-hosted probe functions")
        for level,flags in (("plain",["-O0"]),("scalar",["-O3","-fno-vectorize","-fno-slp-vectorize"]),
                            ("optimized",["-O3","-Rpass=loop-vectorize"])):
            tag=label+"-"+level
            target=out/(tag+".ll")
            exe=out/(tag+EXE)
            execute(tag,[args.clang,*flags,"-Wno-override-module","-S","-emit-llvm",ir,"-o",target])
            if shutil.which("opt"):
                execute("verify",[shutil.which("opt"),"-passes=verify","-disable-output",target])
            execute(tag+"-build",[args.clang,"-Wno-override-module","-O0",target,build/"llvm_runtime.o",
                    *([] if EXE else ["-pthread"]),"-o",exe])
            execute(tag+"-run",[exe],"42\n")
            post=functions(target.read_text(encoding="utf8"))
            loop,fixed,dynamic=post[:3]
            mul=re.search(r"mul(?: \w+)* i32 %arg0, (?:5|53)\b",loop)
            phi=re.search(r"\bphi\b",loop)
            facts=report["observations"][tag]={
                "folded": "mul i32 6, 7" in initial[0] and "mul i32 6, 7" not in loop and "42" in loop,
                "removed_dead": "73933" in initial[0] and "73933" not in loop,
                "invariant_before_phi": bool(mul and phi and mul.start()<phi.start()),
                "vector_i32": bool(re.search(r"<\d+ x i32>",loop)),
                "static_proof": "call ptr @lf_proven_slot" in initial[1],
                "guard_location": "runtime" if label=="before" else "direct_ir",
                "dynamic_guard": (("@lf_at(" in dynamic) if label=="before" else
                                  ("call ptr @lf_array_slot" in initial[2] and
                                   ("icmp ult i32" in dynamic or "@lf_array_slot" in dynamic))),
                "boxed_index": "call ptr @lf_int(" in initial[2],
                "before_bytes":ir.stat().st_size,"optimized_bytes":target.stat().st_size,
            }
            save()
            print(tag, facts)
            if label=="after" and (not facts["static_proof"] or not facts["dynamic_guard"]
                                   or facts["boxed_index"] or "@lf_at(" in fixed):
                raise ValueError("static or dynamic array path changed")
            if level!="plain" and not (facts["folded"] and facts["removed_dead"]):
                raise ValueError("unexpected optimization pipeline")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
