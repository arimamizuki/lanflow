"""Cross-check the three development workloads before exporting portable evidence."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def load(path):
    return json.loads(path.read_bytes())


def verify(root):
    manifest = load(root/"report.json")
    answers = dict(life=983886,scan=140800000,sort=310277158)
    languages = dict(lanflow="lf",c="c",cpp="cpp",rust="rs",python="py")
    if (manifest["group"]!="direct" or manifest["phase"]!="correctness" or
            manifest["status"]!="pass" or set(manifest["direct"])!=set(answers)):
        raise ValueError("need all three successful correctness runs")
    commands = [json.loads(line) for line in (root/"commands.jsonl").read_bytes().splitlines()]
    emits = [row for row in commands if "emit-llvm" in row["command"]]
    if len(emits)!=3 or any(row["status"]!=0 for row in commands):
        raise ValueError("unexpected command count or status")
    rows=[]
    for name,answer in answers.items():
        d = root/name
        result = load(d/"results.json")
        if (result!=manifest["direct"][name] or result["expected"]!=answer or
                result["backend"]!="selfhost SSA -> LLVM" or set(result["results"])!=set(languages)):
            raise ValueError(name)
        ir = (d/"main.ll").read_bytes()
        if (hashlib.sha256(ir).hexdigest()!=result["results"]["lanflow"]["ir_sha256"]
                or b"; LanFlow direct SSA" not in ir):
            raise ValueError("changed IR")
        emit, = [r for r in emits if r["command"][1].replace("\\","/").endswith("/"+name+"/main.lf")]
        if "backend: selfhost SSA -> LLVM" not in emit["stderr"]:
            raise ValueError("missing self-host confirmation")
        samples = [json.loads(s) for s in (d/"samples.jsonl").read_bytes().splitlines()]
        if len(samples)!=len(languages):
            raise ValueError("unexpected samples")
        for language,ext in languages.items():
            s, = [r for r in samples if r["variant"]==language]
            file = "main."+ext
            digest = hashlib.sha256((d/file).read_bytes()).hexdigest()
            if (result["results"][language]["status"]!="pass" or not s["warmup"] or s["iteration"]!=0
                    or s["status"]!="pass" or s["stderr"] or s["stdout"].strip()!=str(answer)
                    or result["sources"][file]!=digest):
                raise ValueError((name,language))
            rows.append([name,language,digest,answer,s["stdout"].strip()])
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("windows",type=Path)
    p.add_argument("linux",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    rows = verify(args.windows)
    other = verify(args.linux)
    if rows!=other:
        raise ValueError("sources or output differ")
    with args.output.open("x",encoding="utf8",newline="") as f:
        csv.writer(f,lineterminator="\n").writerows(
            [["workload","language","sha256","expected","windows","linux"]]
            + [row+[second[-1]] for row,second in zip(rows,other)])
    print(len(rows),"matching sources and outputs per system")


if __name__=="__main__":
    main()
