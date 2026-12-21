"""Independently verify a completed development run and export portable data."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import xml.etree.ElementTree as ET

from run import FRAME, MODES

NATIVE = ("lf-before","lf","c","cpp","rust")
EXTRA = ("lf-lto","lf-no-vector","lf-o0","python")
POOL = ("python-threads","python-processes")
LABELS = {"lf-before":"LanFlow baseline","lf":"LanFlow O3","lf-lto":"LanFlow ThinLTO",
          "lf-no-vector":"LanFlow scalar","lf-o0":"LanFlow O0","c":"C11","cpp":"C++17",
          "rust":"Rust","python":"Python","python-threads":"Python threads","python-processes":"Python processes"}
COLOR = dict(zip((*NATIVE,*EXTRA,*POOL),
                 ("#82a1ac","#00866e","#b45f24","#db8f2a","#6244aa","#1673b5","#457b97","#456480","#6b7482","#55627e","#263352")))


def checked(path):
    manifest=json.loads((path/"manifest.json").read_text(encoding="utf8"))
    if manifest["smoke"] or manifest["runs"]<5:
        raise ValueError("pilot results are not a comparison")
    if manifest["reference"]!=FRAME or any(c["status"]!=0 for c in manifest["commands"]):
        raise ValueError("command failed")
    runs=iter(c for c in manifest["commands"] if c["group"]=="run")
    frame=(path/"frame.pgm").read_bytes()
    if hashlib.sha256(frame).hexdigest()!=FRAME:
        raise ValueError("unexpected frame")
    expected={(key,n) for key in NATIVE for n in MODES}
    expected.update((key,n) for key in POOL for n in MODES[1:])
    expected.update((key,0) for key in EXTRA)
    samples=defaultdict(list)
    data=(path/"samples.jsonl").read_text(encoding="utf8")
    for line in data.splitlines():
        s=json.loads(line)
        key=(s["variant"],s["workers"])
        cmd=next(runs,None)
        if (not cmd or cmd["tag"]!=f'{key[0]}-{key[1]}-{s["iteration"]}'
                or cmd["elapsed_ns"]!=s["wall_ns"] or cmd["stderr"]
                or any(s.get(k)!=v for k,v in json.loads(cmd["stdout"]).items())):
            raise ValueError(f"inconsistent raw output for {key}")
        elapsed=sum(s[n+"_ns"] for n in ("startup","build","render","check","write","teardown"))
        if (s["sha256"]!=FRAME or elapsed!=s["wall_ns"] or s["render_ns"]<=0
                or s["sum_peak_bytes"]!=s["peak_bytes"]+sum(s.get("worker_peaks",{}).values())):
            raise ValueError(key)
        samples[key].append(s)
    rows={}
    for row in csv.DictReader((path/"summary.csv").read_text(encoding="utf8").splitlines()):
        key=(row["variant"],int(row["workers"]))
        expected.remove(key)
        group=samples.pop(key)
        if [(s["iteration"],s["warmup"]) for s in group]!=[(i,i==0) for i in range(manifest["runs"]+1)]:
            raise ValueError(key)
        if int(row["n"])!=len(group)-1 or row["digest"]!=FRAME:
            raise ValueError(key)
        for metric in ("startup_ns","build_ns","render_ns","check_ns","write_ns",
                       "teardown_ns","wall_ns","peak_bytes","sum_peak_bytes"):
            values=[s[metric] for s in group[1:]]
            if [float(row[metric+k]) for k in ("_min","","_max")]!=[min(values),statistics.median(values),max(values)]:
                raise ValueError((key,metric))
        rows[key]=row
    if expected or samples or next(runs,None):
        raise ValueError("missing or extra results")
    for (key,n),r in rows.items():
        if n:
            speed=float(rows[key,1]["render_ns"])/float(r["render_ns"])
            if (not math.isclose(float(r["speedup"]),speed)
                    or not math.isclose(float(r["efficiency"]),speed/n)):
                raise ValueError((key,n))
    return manifest,data,rows,frame


def check_compilation(directory,runs):
    history=json.loads((directory/"commands.json").read_text(encoding="utf8"))
    commands={r["tag"]:r for r in history}
    if len(history)!=len(commands) or any(c["status"]!=0 for c in history):
        raise ValueError("duplicate or failed compilation command")
    commands.pop("shared-bridge")
    metrics=defaultdict(list)
    seen=set()
    for line in (directory/"samples.jsonl").read_text(encoding="utf8").splitlines():
        row=json.loads(line)
        name,i=row["variant"],row["iteration"]
        tag=f"{name}-{i}"
        if (row["digest"]!=FRAME or (name,i) in seen or row["warmup"]!=(i==0)
                or row["binary_bytes"]<=0):
            raise ValueError(tag)
        seen.add((name,i))
        commands.pop(tag+"-verify")
        if name.startswith("lf"):
            times=[commands.pop(tag+"-"+step)["ns"] for step in ("emit","link")]
            if times!=[row["emit_ns"],row["link_ns"]]:
                raise ValueError(tag)
        else:
            times=[commands.pop(tag)["ns"]]
        if row["build_ns"]!=sum(times) or min(times)<=0:
            raise ValueError(tag)
        if i:
            for field in ("build_ns","binary_bytes","emit_ns","link_ns"):
                if field in row:
                    metrics[name,field].append(row[field])
    if commands or seen!={(k,i) for k in NATIVE for i in range(runs+1)}:
        raise ValueError("compilation groups incomplete")
    for r in csv.DictReader((directory/"summary.csv").read_text(encoding="utf8").splitlines()):
        values=metrics.pop((r["variant"],r["metric"]))
        if ([float(r[k]) for k in ("n","min","median","max")]!=
                [len(values),min(values),statistics.median(values),max(values)]):
            raise ValueError(r)
    if metrics:
        raise ValueError("compilation metrics missing")


def draw(rows,platform):
    # Render-time bars have a shared log axis, scaling plots a linear axis.
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="715" viewBox="0 0 1080 715">',
         '<rect width="1080" height="715" fill="#f5f8fb"/>',
         '<g fill="#15334a" font-family="Segoe UI,Arial,sans-serif">']
    def label(x,y,t,size=14,anchor="start",weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{t}</text>')
    label(34,46,"BVH depth rendering",28,weight=700)
    label(1046,45,platform,18,"end")
    label(34,78,"64,000 rays   /   15 nodes   /   exact PGM match   /   median and full range",16)
    svg.append('<rect x="26" y="110" width="1028" height="275" fill="#ffffff" rx="12"/>')
    label(44,141,"Sequential render time",18,weight=600)
    label(1035,141,"ms · logarithmic scale · lower is faster",14,"end")
    order=("lf-before","lf","lf-lto","lf-no-vector","lf-o0","c","cpp","rust","python")
    lo=math.floor(math.log10(min(float(rows[k,0]["render_ns_min"])/1e6 for k in order)))
    hi=math.ceil(math.log10(max(float(rows[k,0]["render_ns_max"])/1e6 for k in order)))
    px=lambda x:210+699*(math.log10(x)-lo)/(hi-lo)
    for power in range(lo,hi+1):
        x=px(10**power)
        svg.append(f'<path d="M{x} 156 v198" stroke="#dce5ed"/>')
        label(x,374,f"{10**power:g}",12,"middle")
    for i,key in enumerate(order):
        r=rows[key,0]
        low,t,high=[float(r["render_ns"+s])/1e6 for s in ("_min","","_max")]
        y=170+i*22
        label(47,y+4,LABELS[key],13)
        svg.append(f'<path d="M{px(low)} {y} H{px(high)}" stroke="{COLOR[key]}" stroke-width="3"/>')
        svg.append(f'<circle cx="{px(t)}" cy="{y}" r="5" fill="{COLOR[key]}"><title>{low:.4g} – {high:.4g} ms</title></circle>')
        label(1032,y+4,f"{t:.3f}",14,"end",600)
    svg.append('<rect x="26" y="403" width="1028" height="275" fill="#fff" rx="12"/>')
    label(44,434,"Speedup relative to one worker",18,weight=600)
    label(1034,434,"higher is faster",14,"end")
    series=NATIVE+POOL
    scale=max(2,math.ceil(max(float(r["speedup"]) for r in rows.values() if r["speedup"])))
    y=lambda v:635-v*177/scale
    x=lambda n:88+674*(n-1)/7
    for i in range(scale+1):
        svg.append(f'<path d="M88 {y(i)} h674" stroke="#e1e9ee"/>')
        label(74,y(i)+4,str(i),12,"end")
    for n in MODES[1:]:
        label(x(n),657,n,13,"middle")
    label(546,658,"workers",12)
    for i,key in enumerate(series):
        v=[(x(n),y(float(rows[key,n]["speedup"]))) for n in MODES[1:]]
        color=COLOR[key]
        pts=" ".join(f"{a:.2f},{b:.2f}" for a,b in v)
        svg.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.2"/>')
        for a,b in v:
            svg.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="3.7" fill="{color}"/>')
        svg.append(f'<path d="M805 {472+i*25} h23" stroke="{color}" stroke-width="4"/>')
        label(837,477+i*25,LABELS[key],13)
    label(34,701,"Render includes thread or pool setup and joins. Process startup, BVH assembly and file I/O are separate.",13)
    svg.append("</g></svg>")
    result="\n".join(svg)+"\n"
    ET.fromstring(result)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--platform",choices=["Windows","Linux"],required=True)
    p.add_argument("--compilation",type=Path,required=True)
    p.add_argument("--passes",type=Path,required=True)
    args=p.parse_args()
    manifest,data,rows,frame=checked(args.input)
    out=args.output
    if not manifest["platform"].lower().startswith(args.platform.lower()):
        raise ValueError("wrong platform")
    check_compilation(args.compilation,manifest["runs"])
    proof=json.loads((args.passes/"proof.json").read_text(encoding="utf8"))
    if len(proof["observations"])!=6 or any(r["status"]!=0 for r in proof["steps"]):
        raise ValueError("incomplete probe")
    svg=draw(rows,f'{args.platform} · {manifest["cpus"]} logical CPUs')
    out.mkdir(exist_ok=False,parents=True)
    (out/"rays.svg").write_bytes(svg.encode())
    (out/"samples.jsonl").write_bytes(data.encode())
    (out/"summary.csv").write_bytes((args.input/"summary.csv").read_bytes())
    (out/"frame.pgm").write_bytes(frame)
    for name in ("samples.jsonl","summary.csv"):
        (out/("build-"+name)).write_bytes((args.compilation/name).read_bytes())
    (out/"passes.json").write_bytes((json.dumps({k:proof[k] for k in ("source","observations")},indent=2)+"\n").encode())
    metadata={k:manifest[k] for k in ("revision","platform","processor","cpus","python","seed","runs","reference","executables")}
    metadata["tools"]=[v.splitlines()[0] for v in manifest["versions"].values()]
    metadata["inputs"]=[dict(name=k.replace("\\","/").split("/")[-1],sha256=v) for k,v in manifest["inputs"].items()]
    metadata["compilation"]=[{k:cmd[k] for k in ("tag","elapsed_ns","status")} for cmd in manifest["commands"] if cmd["group"]=="build"]
    (out/"environment.json").write_bytes((json.dumps(metadata,indent=2)+"\n").encode())
    print(len(rows),"configurations verified",out)


if __name__=="__main__":
    main()
