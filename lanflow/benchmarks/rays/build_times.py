"""Time warm-toolchain builds separately from frame generation, using fresh outputs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
import statistics
import subprocess
import time

from run import HERE, FRAME, EXE, SYSTEM


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("timings",type=Path,help="trusted local results from run.py")
    p.add_argument("output",type=Path)
    args=p.parse_args()
    origin=args.timings.resolve(strict=True)
    out=args.output.resolve()
    manifest=json.loads((origin/"manifest.json").read_text(encoding="utf8"))
    if manifest["smoke"] or manifest["runs"]<5:
        p.error("need completed formal runs")
    from report import checked
    checked(origin)
    for name in ("support.c","scene.c","scene.rs","scene.lf"):
        source=[v for k,v in manifest["inputs"].items() if Path(k).name==name]
        if source!=[hashlib.sha256((HERE/name).read_bytes()).hexdigest()]:
            raise ValueError(f"not the same source: {name}")
    for path,digest in manifest["inputs"].items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:
            raise ValueError(f"source or tool changed: {path}")
    out.mkdir(parents=True,exist_ok=False)
    # Use only our own trusted local manifest. Tool and driver paths come from it.
    steps={r["tag"]:r for r in manifest["commands"] if r["group"]=="build"}
    tools=[v for v in manifest["versions"]]
    cc,cxx,rs=tools
    support=out/"support.o"
    logs=[]
    groups={}
    def run(tag,cmd,work):
        row=dict(tag=tag,command=list(map(str,cmd)))
        logs.append(row)
        start=time.perf_counter_ns()
        try:
            r=subprocess.run(cmd,cwd=work,capture_output=True,timeout=120)
            row.update(status=r.returncode,ns=time.perf_counter_ns()-start,
                       stdout=r.stdout.decode("utf8","replace"),stderr=r.stderr.decode("utf8","replace"))
            if r.returncode:
                raise RuntimeError(row)
        except (OSError,subprocess.TimeoutExpired) as exc:
            row.update(status="failed",error=str(exc))
            raise
        finally:
            (out/"commands.json").write_text(json.dumps(logs,indent=2)+"\n",encoding="utf8")
        return row["ns"]
    common=["-O3","-ffp-contract=off","-Wall","-Werror","-Wno-override-module"]
    run("shared-bridge",[cc,*common,"-std=c11","-c",HERE/"support.c","-o",support],out)
    order=["c","cpp","rust","lf-before","lf"]
    rng=random.Random(manifest["seed"]+1)
    with (out/"samples.jsonl").open("w",encoding="utf8") as raw:
        for i in range(1+manifest["runs"]):
            rng.shuffle(order)
            for variant in order:
                tag=f"{variant}-{i}"
                work=out/tag
                work.mkdir()
                exe=work/("render"+EXE)
                row=dict(variant=variant,iteration=i,warmup=i==0)
                if variant.startswith("lf"):
                    emit=steps[variant+"-emit"]
                    driver=Path(emit["cmd"][0])
                    ir=work/"scene.ll"
                    row["emit_ns"]=run(tag+"-emit",[driver,HERE/"scene.lf","emit-llvm","--verbose","-o",ir],work)
                    if hashlib.sha256(ir.read_bytes()).hexdigest()!=emit["ir_sha256"]:
                        raise ValueError("changed IR or backend")
                    row["link_ns"]=run(tag+"-link",[cc,*common,ir,driver.parent/"llvm_runtime.o",support,*SYSTEM,"-o",exe],work)
                    row["build_ns"]=row["emit_ns"]+row["link_ns"]
                elif variant=="rust":
                    flags=["-C","link-self-contained=yes","-C","linker="+cc,"-C","link-arg=-lpsapi"] if EXE else []
                    row["build_ns"]=run(tag,[rs,"--edition","2021","-C","opt-level=3",*flags,
                                 "-C","link-arg="+str(support),HERE/"scene.rs","-o",exe],work)
                else:
                    compiler,lang,std=(cc,"c","c11") if variant=="c" else (cxx,"c++","c++17")
                    row["build_ns"]=run(tag,[compiler,*common,"-std="+std,"-x",lang,HERE/"scene.c",
                                            "-x","none",support,*SYSTEM,"-o",exe],work)
                row["binary_bytes"]=exe.stat().st_size
                run(tag+"-verify",[exe,"0"],work)
                row["digest"]=hashlib.sha256((work/"frame.pgm").read_bytes()).hexdigest()
                raw.write(json.dumps(row,separators=(",",":"))+"\n")
                raw.flush()
                if row["digest"]!=FRAME:
                    raise ValueError(tag)
                if i:
                    groups.setdefault(variant,[]).append(row)
            print("round",i,flush=True)
    with (out/"summary.csv").open("w",encoding="utf8",newline="") as fp:
        writer=csv.writer(fp,lineterminator="\n")
        writer.writerow(("variant","metric","n","min","median","max"))
        for k,rows in sorted(groups.items()):
            for metric in ("build_ns","emit_ns","link_ns","binary_bytes"):
                if metric in rows[0]:
                    values=[v[metric] for v in rows]
                    writer.writerow((k,metric,len(rows),min(values),statistics.median(values),max(values)))


if __name__=="__main__":
    main()
