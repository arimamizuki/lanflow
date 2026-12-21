"""Build opt-in direct-LLVM runtimes and verify each before timing."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import subprocess
import tempfile
from pathlib import Path

from bootstrap.check_direct import EXE, HERE, find_tool
from bootstrap.check_stability import FLAGS, THREADS, SYSTEM, command, sanitized

POOL = ("-DLF_PARALLEL_POOL",)
WORD = ("-DLF_ATOMIC_I32",)
VARIANTS = {
    "control": (),
    "pool": POOL,
    "chunks": (*POOL, "-DLF_CHUNKS"),
    "steal": (*POOL, "-DLF_STEAL"),
    "word": WORD,
    "poolword": (*POOL, *WORD),
}
TESTS = ("partitions", "nested", "tasks", "rendezvous", "shutdown", "regressions")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(row, cc, build, out, name, flags, ir, repeat):
    runtime = out / (name + ".o")
    bits = []
    for unit in ("stdlib", "errors"):
        bits.extend(["-Xclang", "-mlink-bitcode-file", "-Xclang", build / (unit + ".bc")])
    options = [cc, *FLAGS, "-O2", "-DLF_STDLIB", "-DLF_STDLIB_MESSAGES", *flags, *bits]
    command(row, "compile", [*options, *THREADS, "-c", HERE / "llvm_runtime.c", "-o", runtime], out)
    row["sha256"] = digest(runtime)
    exe = out / ("coverage-" + name + EXE)
    command(row, "coverage_cc", [*options, HERE / "runtime_coverage.c", *SYSTEM, "-o", exe], out)
    command(row, "coverage", [exe], out, timeout=25)
    if not re.fullmatch(r"ranges=56 before=\d+ after=\d+ rss=\d+ peak=\d+\n", row["coverage"]["stdout"]):
        raise RuntimeError(row["coverage"])
    for test, path in ir.items():
        for level in (0, 3):
            key = f"{test}-O{level}"
            exe = out / (name + "-" + key + EXE)
            command(row, key, [cc, *FLAGS, "-O" + str(level), path, runtime, *THREADS, "-o", exe], out)
            for i in range(repeat if test in ("nested", "partitions") else 1):
                command(row, f"{key}-{i}", [exe], out, 0, "42\n", timeout=20)
    row["status"] = "pass"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--clang", default=find_tool("clang", "clang-20"))
    p.add_argument("--variants", nargs="+", choices=VARIANTS, default=list(VARIANTS))
    p.add_argument("--repeat", type=int, default=5)
    p.add_argument("--sanitizers", nargs="*", choices=("address", "thread", "undefined"), default=[])
    args = p.parse_args()
    if not args.clang or args.repeat < 1:
        p.error("need clang and positive repeat")
    build = args.build.resolve(strict=True)
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    report = dict(platform=platform.platform(), rows=[], compiler=digest(build / ("stage3" + EXE)),
                  revision=subprocess.check_output(["git","rev-parse","HEAD"], cwd=HERE, text=True).strip(),
                  inputs={k:digest(HERE / k) for k in ("lf_boot.h","llvm_runtime.c","parallel_pool.h",
                                                      "runtime_coverage.c","check_schedulers.py")})
    rows = report["rows"]

    def save():
        (out / "checks.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")

    ir = {}
    try:
        for test in TESTS:
            path = ir[test] = out / (test + ".ll")
            command(report, test, [build / ("lanflow-native" + EXE), HERE / ("direct_"+test+".lf"),
                                   "emit-llvm", "-o", path], out)
            report[test]["sha256"] = digest(path)
    finally:
        save()
    for name in args.variants:
        flags = VARIANTS[name]
        for probe in ["native", *args.sanitizers]:
            row = dict(variant=name, probe=probe)
            rows.append(row)
            try:
                if probe == "native":
                    check(row, args.clang, build, out, name, flags, ir, args.repeat)
                else:
                    with tempfile.TemporaryDirectory(prefix="lf-scheduler-") as tmp:
                        sanitized(row, args.clang, Path(tmp), build, probe,
                                  runtime_flags=flags, probes=TESTS[:3])
            except (RuntimeError, OSError, ValueError, KeyError) as exc:
                row.update(status="failure", reason=str(exc))
            save()
            print(name, probe, row["status"], row.get("reason","")[:240], flush=True)
    return int(any(row["status"] == "failure" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
