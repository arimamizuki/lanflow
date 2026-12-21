"""Fixed integer workload, direct self-hosted LLVM only. Build first, then time."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import time

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name == "nt" else ""
CASES = ("uniform", "skew", "atomic", "dispatch", "channel")
EXPECTED = (33578884, 33545255, 65536, 0, 33550336)


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def percentile(values, fraction):
    return sorted(values)[math.ceil(len(values)*fraction)-1] if values else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--runtime", action="append", default=[], metavar="NAME=OBJECT")
    p.add_argument("--threads", nargs="+", type=int, default=[1, 2, 4, 8])
    p.add_argument("--seed", type=int, default=5721)
    p.add_argument("--rounds", type=int, default=3)
    args = p.parse_args()
    if args.rounds < 1 or not args.threads or any(n < 1 or n > 32 for n in args.threads):
        p.error("need positive rounds and thread counts between 1 and 32")
    build = args.build.resolve(strict=True)
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    runtimes = {"native": build / "llvm_runtime.o"}
    for item in args.runtime:
        label, sep, path = item.partition("=")
        if not sep or not label.isidentifier() or label in runtimes:
            p.error("expected a unique identifier and runtime object")
        runtimes[label] = Path(path).resolve(strict=True)
    driver = build / ("lanflow-native" + EXE)
    clang = (build / "clang-path.txt").read_text().strip()
    if not Path(clang).is_absolute():
        clang = shutil.which(clang)
    template = (HERE / "workload.lf").read_text(encoding="utf8")
    metrics = HERE / "metrics.c"
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=HERE, text=True).strip()
    inputs = [driver, build / ("lanflow-front" + EXE), build / ("verify-ssa" + EXE),
              HERE / "workload.lf", metrics, HERE / "run.py", HERE / "reference.c",
              Path(clang), *runtimes.values()]
    meta = dict(os=platform.platform(), processor=platform.processor(), cpus=os.cpu_count(),
                seed=args.seed, rounds=args.rounds, revision=revision,
                compiler=subprocess.check_output([clang, "--version"], text=True),
                inputs={str(k): fingerprint(k) for k in inputs}, builds=[], runs=[])
    log = out / "manifest.json"

    def save():
        log.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf8")

    def execute(cmd, group):
        record = dict(command=list(map(str, cmd)))
        meta[group].append(record)
        t = time.perf_counter_ns()
        try:
            r = subprocess.run(cmd, cwd=out, timeout=90, check=False, capture_output=True)
        except (subprocess.TimeoutExpired, OSError) as exc:
            record.update(status="timeout" if isinstance(exc, subprocess.TimeoutExpired) else "os_error", error=str(exc))
            save()
            raise
        record.update(elapsed_ns=time.perf_counter_ns()-t, status=r.returncode,
                      stderr=r.stderr.decode("utf8", "replace"))
        if r.returncode or (group == "runs" and r.stderr):
            record["stdout"] = r.stdout.decode("utf8", "replace")
            save()
            raise ValueError(record)
        return r.stdout

    oracle = out / ("reference" + EXE)
    execute([clang, "-std=c11", "-O2", "-Wall", "-Werror", HERE / "reference.c", "-o", oracle], "builds")
    result = tuple(map(int, execute([oracle], "builds").split()))
    meta["reference"] = result
    if result != EXPECTED:
        save()
        raise ValueError(f"reference changed: {result}")
    jobs = []
    for lanes in [0, *sorted({1, *args.threads})]:
        source = out / f"work-{lanes}.lf"
        source.write_bytes(template.replace("let lanes = 4", f"let lanes = {lanes or 1}").replace(
            "parallel(4) ", f"parallel({lanes}) " if lanes else "").encode())
        ir = source.with_suffix(".ll")
        execute([driver, source, "emit-llvm", "--verbose", "-o", ir], "builds")
        if ("call void @lf_parallel(" in ir.read_text(encoding="utf8")) != bool(lanes):
            raise ValueError("unexpected parallel lowering")
        meta["builds"][-1].update(ir=fingerprint(ir), source=fingerprint(source))
        for variant, runtime in runtimes.items():
            if not lanes and variant != "native":
                continue
            exe = out / (f"{variant}-{lanes}" + EXE)
            cmd = [clang, "-std=c11", "-Wall", "-Werror", "-Wno-override-module", "-O3",
                   ir, runtime, metrics, "-o", exe]
            if not EXE:
                cmd.append("-pthread")
            execute(cmd, "builds")
            meta["builds"][-1]["executable"] = fingerprint(exe)
            for case in range(5):
                if (case == 4 and lanes != 1) or (case == 3 and not lanes):
                    continue
                jobs.append((variant, lanes, case, exe))
    save()
    rng = random.Random(args.seed)
    groups = {}
    with (out / "samples.jsonl").open("w", encoding="utf8") as raw:
        for iteration in range(args.rounds):
            rng.shuffle(jobs)
            for variant, lanes, case, exe in jobs:
                data = execute([exe, str(case)], "runs")
                samples = [json.loads(v) for v in data.splitlines()]
                name = CASES[case]
                key = (variant, lanes, name)
                expected_count = 101 if case == 3 else 8
                if [s["sample"] for s in samples] != list(range(expected_count)):
                    save()
                    raise ValueError(f"incomplete samples for {key}")
                for s in samples:
                    s.update(variant=variant, lanes=lanes, workload=name,
                             iteration=iteration, warmup=s["sample"] == 0)
                    raw.write(json.dumps(s, separators=(",", ":")) + "\n")
                    count = 8192 if case == 4 else (lanes or 1) if case == 3 else 0
                    if (s["checksum"] != EXPECTED[case] or len(s["latency_ns"]) != count
                            or s["ns"] <= 0 or s["peak_bytes"] <= 0 or s["rss_bytes"] <= 0 or s["handles"] < 0):
                        save()
                        raise ValueError(f"wrong output for {key}")
                    if not s["warmup"]:
                        groups.setdefault(key, []).append(s)
                raw.flush()
                save()
    rows = []
    for (variant, lanes, name), samples in sorted(groups.items()):
        timings = [s["ns"] for s in samples]
        latency = [v for s in samples for v in s["latency_ns"]]
        median = statistics.median(timings)
        speedup = efficiency = vs_serial = None
        if lanes and name in ("uniform", "skew", "atomic"):
            ref = groups[variant, 1, name]
            speedup = statistics.median(s["ns"] for s in ref)/median
            vs_serial = statistics.median(s["ns"] for s in groups["native", 0, name])/median
            efficiency = speedup/lanes
        rows.append(dict(variant=variant, lanes=lanes, workload=name, n=len(timings),
                         checksum=samples[0]["checksum"], median_ns=median,
                         min_ns=min(timings), max_ns=max(timings), p99_ns=percentile(timings, .99),
                         latency_p50_ns=percentile(latency, .50), latency_p99_ns=percentile(latency, .99),
                         speedup=speedup, efficiency=efficiency, vs_serial=vs_serial,
                         peak_bytes=max(s["peak_bytes"] for s in samples),
                         peak_handles=max(s["handles"] for s in samples),
                         messages_per_sec=8192e9/median if name=="channel" else None))
    with (out / "summary.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "groups", sum(r["n"] for r in rows), "measured samples", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
