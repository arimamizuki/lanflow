"""Lightweight semantic gate for LanFlow's direct LLVM production and opt paths.

Trusted built-in fixtures only; deliberately not a performance benchmark.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name == "nt" else ""
CASES = {
    "direct_scalar_float": b"4000000000\n4.25\n42\n",
    "direct_snapshot": b"42\n",
    "direct_rendezvous": b"42\n",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def invoke(args, timeout=30):
    result = subprocess.run([str(a) for a in args], capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[0]} exited {result.returncode}: "
                           + (result.stderr + result.stdout)[:1600].decode(errors="replace"))
    return result.stdout


def version(exe):
    line = invoke([exe, "--version"]).decode().splitlines()[0]
    match = re.search(r"\bversion (\d+)", line)
    if not match:
        raise RuntimeError(f"cannot determine LLVM major: {line}")
    return line, int(match.group(1))


def run(args):
    build = args.build.resolve()
    front, verifier, runtime = (build / ("lanflow-front" + EXE), build / ("verify-ssa" + EXE),
                                build / "llvm_runtime.o")
    for file in (front, verifier, runtime):
        if not file.is_file():
            raise RuntimeError(f"missing direct selfhost product: {file}")
    clang, opt = version(args.clang), version(args.opt)
    if clang[1] != opt[1]:
        raise RuntimeError(f"clang and opt must have the same major: {clang[0]}; {opt[0]}")
    target = invoke([args.clang, "-dumpmachine"]).decode().strip()
    report = {"schema": 1, "backend": "direct-ssa-llvm", "clang": clang[0], "opt": opt[0],
              "target": target, "tools_sha256": {p.name: sha(p) for p in (front, verifier, runtime)},
              "cases": {}}
    with tempfile.TemporaryDirectory(prefix="lf-direct-gate-") as wd:
        work = Path(wd)
        for name in args.case or CASES:
            src = HERE / (name + ".lf")
            raw, optimized = work / (name + ".ll"), work / (name + ".opt.ll")
            ir = invoke([front, src, "--emit-llvm"])
            if b"; LanFlow direct SSA" not in ir.splitlines() or b"define i32 @main(" not in ir:
                raise RuntimeError(f"{name}: not a direct SSA module")
            raw.write_bytes(ir)
            invoke([verifier, raw])
            invoke([args.opt, "-passes=verify", "-disable-output", raw])
            invoke([args.opt, "-mtriple=" + target, "-passes=default<O3>", "-verify-each",
                    "-S", raw, "-o", optimized])
            variants = {}
            for mode, module, level in (("production-O0", raw, "-O0"),
                                       ("production-O3", raw, "-O3"),
                                       ("opt-O3-codegen-O0", optimized, "-O0")):
                exe = work / (name + "-" + mode + EXE)
                invoke([args.clang, level, "-ffp-contract=off", "-Wno-override-module",
                        module, runtime, "-pthread", "-lm", "-o", exe])
                out = invoke([exe]).replace(b"\r\n", b"\n")
                if out != CASES[name]:
                    raise RuntimeError(f"{name}/{mode}: expected {CASES[name]!r}, got {out!r}")
                variants[mode] = {"exit": 0, "stdout_sha256": hashlib.sha256(out).hexdigest()}
            report["cases"][name] = {"source_sha256": sha(src), "raw_ir_sha256": sha(raw),
                                    "opt_ir_sha256": sha(optimized), "variants": variants}
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", required=True, type=Path, help="selfhost DIRECT_LLVM output directory")
    p.add_argument("--clang", default=shutil.which("clang-20") or "clang")
    p.add_argument("--opt", default=shutil.which("opt-20") or "opt")
    p.add_argument("--case", choices=CASES, action="append")
    p.add_argument("--json", type=Path, help="optional evidence manifest (written only on success)")
    a = p.parse_args()
    try:
        report = run(a)
        if a.json:
            a.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"{len(report['cases'])} cases, {3*len(report['cases'])} native runs passed "
              f"({report['target']})")
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
