"""Compile and measure the bootstrap runtime in a fresh process for each optimization level."""
import argparse
import json
import os
from pathlib import Path
import platform
import tempfile

from bootstrap.check_direct import EXE, HERE, find_tool, invoke


def evaluate(samples):
    expected = [("warm", 0)] + [("running", i) for i in range(64, 257, 64)]
    expected += [("drained", 256), ("released", 256)]
    if [(s["phase"], s["rounds"]) for s in samples] != expected:
        return ["incomplete samples"]
    failures = []
    warm = samples[0]
    for s in samples:
        if s["rss_bytes"] <= 0 or s["handles"] < 0:
            failures.append("measurement unavailable")
        if s["registered_tasks"]:
            failures.append("unreaped task")
        if s["handles"] > warm["handles"] + 4:
            failures.append("handle growth")
        # Permit one extra block per 32 rounds plus two blocks of slack.
        # Catch a fresh 64 KiB block for every short-lived worker.
        if s["blocks"] > warm["blocks"] + 2 + s["rounds"] // 32:
            failures.append("excessive arena growth")
    if samples[-1]["blocks"] or samples[-1]["arena_used_bytes"]:
        failures.append("arena not released")
    return sorted(set(failures))


def run(cc, level, timeout, runtime=None):
    with tempfile.TemporaryDirectory(prefix="lf-resources-") as folder:
        root = Path(folder)
        exe = root / ("probe" + EXE)
        args = [cc, "-std=c11", f"-O{level}", "-Wall", "-Werror", HERE / "runtime_resources.c", "-o", exe]
        if runtime:
            args.extend(["-DLF_STDLIB", runtime])
        args += ["-lpsapi"] if os.name == "nt" else ["-pthread", "-lm"]
        build = invoke(args, root, timeout)
        row = dict(opt=level, build=build, failures=["compile"])
        if build["status"] != 0 or not exe.is_file():
            return row
        proc = row["run"] = invoke([exe], root, timeout)
        if proc["status"] != 0 or proc["stderr"]:
            row["failures"] = ["runtime failure"]
            return row
        try:
            samples = row["samples"] = [json.loads(line) for line in proc["stdout"].splitlines()]
            row["failures"] = evaluate(samples)
        except (ValueError, KeyError, TypeError):
            row["failures"] = ["invalid sample"]
        return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default=find_tool("clang", "clang-20", "gcc"))
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--runtime", type=Path, help="link the direct runtime policies in the header probe")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not args.cc or args.timeout <= 0:
        parser.error("a C compiler and positive timeout are required")
    runtime = args.runtime.resolve(strict=True) if args.runtime else None
    rows = [run(args.cc, opt, args.timeout, runtime) for opt in (0, 3)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(platform=platform.platform(), rows=rows), indent=2) + "\n",
                           encoding="utf-8")
    for row in rows:
        print("O", row["opt"], row["failures"] or "pass", row.get("samples", [{}])[-3:-2])
    return int(any(r["failures"] for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
