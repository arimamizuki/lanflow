"""Phase 58 development comparison. New output directory for each invocation."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name=="nt" else ""
FRAME = "a267e3d7fc1a6aa208e232fa30c27477f9d964dfe61e5d845b7318c33032600b"
THREADS = [] if EXE else ["-pthread"]
SYSTEM = ["-lpsapi"] if EXE else ["-pthread","-lm"]
MODES = (0,1,2,4,8)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--build", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--clang",default=shutil.which("clang") or shutil.which("clang-20"))
    p.add_argument("--clangxx",default=shutil.which("clang++") or shutil.which("clang++-20"))
    p.add_argument("--rustc",default=shutil.which("rustc"))
    p.add_argument("--runs",type=int,default=7)
    p.add_argument("--seed",type=int,default=58271)
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--no-rust",action="store_true")
    args=p.parse_args()
    if args.runs<5 and not args.smoke:
        p.error("need at least 5 measured rounds")
    if not args.clang or not args.clangxx or (not args.rustc and not args.no_rust):
        p.error("missing compiler")
    old,build = args.baseline.resolve(strict=True),args.build.resolve(strict=True)
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    cc,cxx,rs=args.clang,args.clangxx,args.rustc
    runs=1 if args.smoke else args.runs
    manifest=dict(platform=platform.platform(),processor=platform.processor(),cpus=os.cpu_count(),
                  python=sys.version,reference=FRAME,seed=args.seed,runs=runs,smoke=args.smoke,
                  revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=HERE,text=True).strip(),
                  inputs={},commands=[],versions={})
    paths=[HERE/n for n in ("scene.lf","scene.c","scene.rs","support.c","reference.py","run.py")]
    paths.extend([Path(cc),Path(cxx),Path(sys.executable)])
    if not args.no_rust:
        paths.append(Path(rs))
    for root in old,build:
        paths.extend(root/f for f in ("lanflow-native"+EXE,"lanflow-front"+EXE,"verify-ssa"+EXE,
                                     "stage3.ll","llvm_runtime.o"))
    for path in paths:
        manifest["inputs"][str(path)]=sha(path)

    def save():
        (out/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf8")

    def execute(tag,cmd,group="build"):
        row=dict(tag=tag,group=group,cmd=list(map(str,cmd)))
        manifest["commands"].append(row)
        begin=time.perf_counter_ns()
        try:
            proc=subprocess.run(cmd,cwd=out,capture_output=True,timeout=120)
        except (OSError,subprocess.TimeoutExpired) as error:
            row.update(status="timeout" if isinstance(error,subprocess.TimeoutExpired) else "os_error",error=str(error))
            save()
            raise
        end=time.perf_counter_ns()
        row.update(status=proc.returncode,elapsed_ns=end-begin,
                   stdout=proc.stdout.decode("utf8","replace"),stderr=proc.stderr.decode("utf8","replace"))
        if proc.returncode or (group=="run" and proc.stderr):
            save()
            raise ValueError(row)
        return row,begin,end

    for tool in [cc,cxx]+([] if args.no_rust else [rs]):
        manifest["versions"][tool]=execute("version",[tool,"--version"],"metadata")[0]["stdout"]
    opt=["-O3","-ffp-contract=off","-Wall","-Werror","-Wno-override-module"]
    support=out/"support.o"
    execute("support",[cc,*opt,"-std=c11","-c",HERE/"support.c","-o",support])
    binaries={}
    jobs=[]
    for label,root in [("lf-before",old),("lf",build)]:
        ir=out/(label+".ll")
        entry=root/("lanflow-native"+EXE)
        r=execute(label+"-emit",[entry,HERE/"scene.lf","emit-llvm","--verbose","-o",ir])[0]
        if "backend: selfhost SSA -> LLVM" not in r["stderr"]:
            raise RuntimeError("unconfirmed direct backend")
        r["ir_sha256"]=sha(ir)
        data=ir.read_text(encoding="utf8")
        if (" = alloca %BV" in data)!=(label=="lf"):
            raise RuntimeError("expected pre/post descriptor lowering")
        for variant,flags in ([ (label,[]) ] if root==old else [
            (label,[]),("lf-o0",["-O0"]),("lf-no-vector",["-fno-vectorize","-fno-slp-vectorize"]),
            ("lf-lto",["-flto=thin","-fuse-ld=lld"])]):
            runtime=root/"llvm_runtime.o"
            if variant=="lf-lto":
                runtime=out/"lto.o"
                src=HERE.parents[1]/"bootstrap"/"llvm_runtime.c"
                manifest["inputs"][str(src)]=sha(src)
                bits=[]
                for name in ("stdlib.bc","errors.bc"):
                    manifest["inputs"][str(root/name)]=sha(root/name)
                    bits.extend(["-Xclang","-mlink-bitcode-file","-Xclang",root/name])
                execute("lto-runtime",[cc,"-O2","-std=c11","-Wno-override-module","-flto=thin",
                       "-DLF_STDLIB","-DLF_STDLIB_MESSAGES",*THREADS,*bits,"-c",src,"-o",runtime])
            exe=binaries[variant]=out/(variant+EXE)
            execute(variant+"-link",[cc,*opt,*flags,ir,runtime,support,*SYSTEM,"-o",exe])
            if variant!="lf-lto":
                execute(variant+"-ir",[cc,*opt,*flags,"-S","-emit-llvm",ir,"-o",out/(variant+".opt.ll")],"analysis")
            for n in MODES if variant in ("lf","lf-before") else [0]:
                jobs.append((variant,n,[exe,str(n)]))
    for variant,compiler,lang,std in (("c",cc,"c","c11"),("cpp",cxx,"c++","c++17")):
        exe=binaries[variant]=out/(variant+EXE)
        execute(variant,[compiler,*opt,"-std="+std,"-x",lang,HERE/"scene.c","-x","none",support,*SYSTEM,"-o",exe])
        jobs.extend((variant,n,[exe,str(n)]) for n in MODES)
    if not args.no_rust:
        exe=binaries["rust"]=out/("rust"+EXE)
        flags=["-C","link-self-contained=yes","-C","linker="+cc,"-C","link-arg=-lpsapi"] if EXE else []
        execute("rust",[rs,"--edition","2021","-C","opt-level=3",*flags,"-C","link-arg="+str(support),
                        HERE/"scene.rs","-o",exe])
        jobs.extend(("rust",n,[exe,str(n)]) for n in MODES)
    manifest["executables"]={k:dict(sha256=sha(v),size=v.stat().st_size) for k,v in binaries.items()}
    if args.no_rust:
        manifest["excluded"]={"rust":"explicitly omitted, no Rust toolchain in this environment"}
    jobs.append(("python",0,[sys.executable,HERE/"reference.py","0"]))
    for mode,tag in [("t","python-threads"),("p","python-processes")]:
        jobs.extend((tag,n,[sys.executable,HERE/"reference.py",mode+str(n)]) for n in MODES[1:])
    save()
    rng=random.Random(args.seed)
    groups={}
    frame=out/"frame.pgm"
    with (out/"samples.jsonl").open("w",encoding="utf8") as raw:
        for iteration in range(runs+1):
            rng.shuffle(jobs)
            for label,n,cmd in jobs:
                if frame.exists():
                    frame.unlink()
                row,t0,t1=execute(f"{label}-{n}-{iteration}",cmd,"run")
                try:
                    sample=json.loads(row["stdout"])
                    sample.update(variant=label,workers=n,iteration=iteration,warmup=iteration==0,
                                  sha256=sha(frame),wall_ns=t1-t0,startup_ns=sample["start_ns"]-t0,
                                  teardown_ns=t1-sample["end_ns"])
                    sample["sum_peak_bytes"]=sample["peak_bytes"]+sum(sample.get("worker_peaks",{}).values())
                    raw.write(json.dumps(sample,separators=(",",":"))+"\n")
                    raw.flush()
                    if (sample["sha256"]!=FRAME or sample["render_ns"]<=0 or sample["peak_bytes"]<=0
                            or sample["startup_ns"]<0 or sample["teardown_ns"]<0):
                        raise ValueError(sample)
                    if iteration:
                        groups.setdefault((label,n),[]).append(sample)
                finally:
                    save()
            print("round",iteration,"checked",len(jobs),flush=True)
    rows=[]
    for (label,n),samples in sorted(groups.items()):
        data=dict(variant=label,workers=n,n=len(samples),digest=FRAME)
        for key in ("startup_ns","build_ns","render_ns","check_ns","write_ns","teardown_ns","wall_ns",
                    "peak_bytes","sum_peak_bytes"):
            vs=[s[key] for s in samples]
            data[key]=statistics.median(vs)
            data[key+"_min"]=min(vs)
            data[key+"_max"]=max(vs)
        if n:
            t1=statistics.median(s["render_ns"] for s in groups[label,1])
            data.update(speedup=t1/data["render_ns"],efficiency=t1/(data["render_ns"]*n))
        rows.append(data)
    with (out/"summary.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows),"configurations",runs,"measured samples each")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
