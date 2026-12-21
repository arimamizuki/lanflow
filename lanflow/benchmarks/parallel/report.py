"""Recheck the sample log and render the Phase 57 charts from it."""
import argparse
import csv
from collections import defaultdict
import gzip
import json
import math
from pathlib import Path
import statistics

from run import CASES, EXPECTED, percentile

SERIES = {"native": "#24445d", "pool": "#08857b", "chunks": "#e06b36",
          "steal": "#6e54ba", "word": "#2678bf", "poolword": "#af3d68"}


def checked(timing, output):
    summary = list(csv.DictReader((timing/"summary.csv").read_text().splitlines()))
    manifest = json.loads((timing/"manifest.json").read_text(encoding="utf8"))
    if any(r["status"] for r in manifest["builds"]+manifest["runs"]):
        raise ValueError("failed command")
    groups = defaultdict(list)
    raw = (timing/"samples.jsonl").read_bytes()
    for line in raw.splitlines():
        s = json.loads(line)
        if s["checksum"] != EXPECTED[CASES.index(s["workload"])]:
            raise ValueError("invalid checksum")
        key = (s["variant"],s["workload"],s["lanes"])
        groups[key].append(s)
    data = {}
    for row in summary:
        name = row["workload"]
        key = (row["variant"], name, int(row["lanes"]))
        samples = groups.pop(key)
        count = 101 if name == "dispatch" else 8
        expected = [(i,j,j==0) for i in range(manifest["rounds"]) for j in range(count)]
        if [(s["iteration"],s["sample"],s["warmup"]) for s in samples] != expected:
            raise ValueError(f"incomplete group {key}")
        times = [s["ns"] for s in samples if not s["warmup"]]
        events = [n for s in samples if not s["warmup"] for n in s["latency_ns"]]
        if (statistics.median(times) != float(row["median_ns"]) or len(times) != int(row["n"])
                or percentile(times,.99) != float(row["p99_ns"])
                or min(times) != int(row["min_ns"]) or max(times) != int(row["max_ns"])
                or (events and percentile(events,.99) != int(row["latency_p99_ns"]))):
            raise ValueError(key)
        data[key] = row
    if groups or len(data)*manifest["rounds"] != len(manifest["runs"]):
        raise ValueError("inconsistent run count")
    output.mkdir(exist_ok=False, parents=True)
    (output/"samples.jsonl.gz").write_bytes(gzip.compress(raw.replace(b"\r\n",b"\n"),mtime=0))
    (output/"summary.csv").write_bytes((timing/"summary.csv").read_bytes())
    return data


def chart(data, label, output):
    lanes = sorted({n for _,_,n in data if n})
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="754" viewBox="0 0 1120 754">',
           '<rect width="1120" height="754" fill="#f7f9fc"/>',
           '<g font-family="Segoe UI,Arial,sans-serif" fill="#142e48">']
    def text(x,y,s,size=13,end="start",weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{end}">{s}</text>')
    text(32,39,"LanFlow   /   Parallel runtime",27,weight=700)
    text(1088,37,label,18,"end")
    for i,(key,color) in enumerate(SERIES.items()):
        x=42+i*170
        svg.append(f'<path d="M{x} 74 h30" stroke="{color}" stroke-width="4"/>')
        text(x+38,79,key,15)
    panels = [("uniform","Uniform compute","ms",1e6), ("skew","Uneven compute","ms",1e6),
              ("atomic","65,536 fetch-adds","ms",1e6), ("dispatch","Dispatch and join","µs",1e3)]
    for i,(case,title,unit,scale) in enumerate(panels):
        x=26+540*(i%2)
        y=103+299*(i//2)
        svg.append(f'<rect x="{x}" y="{y}" width="528" height="285" rx="10" fill="#fff" stroke="#dee6ef"/>')
        text(x+18,y+29,title,17,weight=650)
        text(x+509,y+29,"median · "+unit,14,"end")
        times = {key:[float(data[key,case,n]["median_ns"])/scale for n in lanes] for key in SERIES}
        top = max(max(v) for v in times.values())*1.08
        step = 10**math.floor(math.log10(top/4))
        top = math.ceil(top/(4*step))*4*step
        px = lambda n:x+65+439*(n-1)/(max(lanes)-1)
        py = lambda t:y+235-180*t/top
        for j in range(5):
            val=top*j/4
            text(x+55,py(val)+4,f"{val:g}",12,"end")
            svg.append(f'<path d="M{x+64} {py(val)} h443" stroke="#e8edf4"/>')
        for n in lanes:
            text(px(n),y+255,n,13,"middle")
        text(x+288,y+275,"workers",12,"middle")
        for key,color in SERIES.items():
            coords = [(px(n),py(v)) for n,v in zip(lanes,times[key])]
            path = " ".join(f"{a:.2f},{b:.2f}" for a,b in coords)
            svg.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.3" points="{path}"/>')
            for (a,b),n,v in zip(coords,lanes,times[key]):
                svg.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="3.3" fill="{color}"><title>{key}, {n} workers, {v:.4g} {unit}</title></circle>')
    text(32,729,"Lower is faster. Each process discards its first sample. Worker counts can exceed available virtual CPUs.",14)
    svg.append("</g></svg>")
    (output/"parallel.svg").write_text("\n".join(svg)+"\n", encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("timings", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--platform", choices=["Windows","Linux"], required=True)
    args = p.parse_args()
    values = checked(args.timings,args.out)
    chart(values, "Windows · 12 logical CPUs" if args.platform=="Windows" else "Linux guest · 3 vCPUs",args.out)
    print(len(values),"verified rows",args.out)
