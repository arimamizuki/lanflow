"""Native lifetime, shutdown and sanitizer probes. Run on a trusted build."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import tempfile

from bootstrap.check_direct import EXE, HERE, invoke, find_tool

PROBES = ("tasks", "rendezvous", "shutdown", "nested", "snapshot", "features", "regressions", "runtime_values")
FLAGS = ["-std=c11", "-Wall", "-Werror", "-Wno-override-module"]
THREADS = [] if EXE else ["-pthread"]
SYSTEM = ["-lpsapi"] if EXE else ["-pthread"]


def command(row, name, cmd, cwd, expected=0, stdout=None, stderr="", timeout=120):
    r = row[name] = invoke(cmd, cwd, timeout)
    if (r["status"] != expected or (stdout is not None and r["stdout"] != stdout)
            or r["stderr"] != stderr):
        raise RuntimeError(f"{name}: {r['reason']} {r['status']} {r['stderr'][:300]}")


def lifetime(row, cc, work, level):
    exe = work / ("lifetime" + EXE)
    command(row, "build", [cc, *FLAGS, f"-O{level}", HERE / "runtime_lifetime.c", *SYSTEM, "-o", exe], work)
    command(row, "fatal", [exe, "fail"], work, 70, "", "bootstrap: expected unhandled test error\n")
    command(row, "run", [exe], work)
    data = row["samples"] = list(map(json.loads, row["run"].pop("stdout").splitlines()))
    expected = ["start"] + ["text"] * 4 + ["map", "drained", "released"]
    if len(data) != 64:
        raise RuntimeError("missing samples")
    for e in range(8):
        group = data[e*8:(e+1)*8]
        if [s["phase"] for s in group] != expected or any(s["epoch"] != e for s in group):
            raise RuntimeError("missing epoch")
        for s in group:
            if (s["handles"] < 0 or min(s["peak_rss_bytes"], s["rss_bytes"]) <= 0 or
                    not 0 <= s["requested"] <= s["used"] <= s["reserved"]):
                raise RuntimeError("bad resource counters")
        if group[-1]["reserved"] or group[-1]["blocks"]:
            raise RuntimeError("retained blocks after cleanup")
        if e and group[-1]["handles"] > data[7]["handles"] + 4:
            raise RuntimeError("unbounded handle retention")
        # Large, block-filling text copies must not strand a small block each.
        if group[4]["reserved"] - group[4]["used"] > 2*65536:
            raise RuntimeError("stranded blocks")
    row["status"] = "pass"


def instrument(path, work, sanitizer):
    # Clang does not add per-function ASan/TSan attributes to an IR input.
    # Work on a scratch copy. UBSan only instruments the C translation units.
    if sanitizer == "undefined":
        return path
    ir = path.read_text(encoding="utf8")
    ir, count = re.subn(r"^(define [^\n{]*?\)) \{", rf"\1 sanitize_{sanitizer} {{", ir, flags=re.M)
    if not count or count != len(re.findall(r"^define ", ir, re.M)):
        raise RuntimeError(f"incomplete instrumentation in {path.name}")
    out = work / ("checked-" + path.name)
    out.write_bytes(ir.encode())
    return out


def batch(row, cc, work, build):
    # Change entry symbols only, including the startup hook for Windows
    # (production Windows programs take arguments from GetCommandLineW).
    source = (build / "stage3.ll").read_text(encoding="utf8")
    for old, new in [
            ("define i32 @main(", "define i32 @compile_one("),
            ("declare void @lf_start(", "declare void @batch_start("),
            ("  call void @lf_start(", "  call void @batch_start(")]:
        source, n = re.subn("^" + re.escape(old), new, source, flags=re.M)
        if n != 1:
            raise RuntimeError("unexpected compiler entry pattern")
    ir = work / "batch.ll"
    ir.write_bytes(source.encode())
    shutil.copy2(HERE / "driver.lf", work)
    shutil.copytree(HERE / "driver", work / "driver")
    (work / "bad.lf").write_bytes(b"fn main() -> Int32 {\n return true\n}\n")
    (work / "app.lf").write_bytes(b"import numbers\nfn main() -> Int32 { return n() }\n")
    (work / "numbers.lf").write_bytes(b"fn n() -> Int32 { return 42 }\n")
    (work / "broken.lf").write_bytes(b"import absent\nfn main() -> Int32 {return 1}\n")
    exe = work / ("batch" + EXE)
    command(row, "build", [cc, *FLAGS, "-O2", "-DLF_STDLIB", "-DLF_STDLIB_MESSAGES",
                            ir, HERE / "compiler_batch.c", build / "stdlib.ll", build / "errors.ll",
                            *SYSTEM, "-o", exe], work)
    proc = row["run"] = invoke([exe], work, 150)
    expected = ["ok", "err bad.lf line=2 expected Int32, got Bool", "ok", "err cannot read module absent.lf"]
    if proc["status"] != 0 or proc["stdout"].splitlines() != expected * 8:
        raise RuntimeError(f"compiler batch {proc['status']} {proc['stdout'][:120]} {proc['stderr'][:120]}")
    samples = row["samples"] = [json.loads(line) for line in proc.pop("stderr").splitlines()]
    if len(samples) != 32:
        raise RuntimeError("missing batch samples")
    for i, s in enumerate(samples):
        if (s["iteration"] != i or s["retained_blocks"] or s["requested"] != samples[i % 4]["requested"]
                or s["handles"] > samples[3]["handles"] + 4 or s["handles"] < 0
                or min(s["rss_before_release"], s["rss_after_release"], s["peak_rss"]) <= 0):
            raise RuntimeError(f"batch state changed at {i}")
    row["status"] = "pass"


def sanitized(row, cc, work, build, sanitizer, *, runtime_flags=(), probes=PROBES):
    test = work / "empty.c"
    test.write_bytes(b"int main(void) {return 0;}\n")
    exe = work / ("test" + EXE)
    options = [cc, "-g", "-O1", "-fno-omit-frame-pointer", f"-fsanitize={sanitizer}",
               "-fno-sanitize-recover=all", *FLAGS]
    try:
        command(row, "support_cc", [*options, test, *THREADS, "-o", exe], work)
        command(row, "support_run", [exe], work, 0, "")
    except RuntimeError as exc:
        row.update(status="unavailable", reason=str(exc))
        return
    for name in ("socket_close", "lifetime"):
        command(row, name + "_cc", [*options, HERE / ("runtime_" + name + ".c"), *SYSTEM, "-o", exe], work)
        if name == "lifetime":
            command(row, name, [exe, "short"], work)
        else:
            command(row, name, [exe], work, 0, "read=32\naccept=32\n")
    runtime = work / "runtime.o"
    command(row, "runtime_cc", [*options, "-DLF_STDLIB", "-DLF_STDLIB_MESSAGES", *runtime_flags,
                                 "-c", HERE / "llvm_runtime.c", "-o", runtime], work)
    libs = [runtime]
    for name in ("stdlib", "errors"):
        ir = instrument(build / (name + ".ll"), work, sanitizer)
        obj = work / (name + ".o")
        command(row, name + "_cc", [*options, "-c", ir, "-o", obj], work)
        libs.append(obj)
    for name in probes:
        ir = work / (name + ".ll")
        emit = [build / ("stage3" + EXE), HERE / ("direct_" + name + ".lf"), "--emit-llvm"]
        command(row, name + "_emit", emit, work)
        data = row[name + "_emit"].pop("stdout").encode()
        row[name + "_emit"]["ir_sha256"] = hashlib.sha256(data).hexdigest()
        ir.write_bytes(data)
        command(row, name + "_verify", [build / ("verify-ssa" + EXE), ir], work)
        checked = instrument(ir, work, sanitizer)
        command(row, name + "_cc", [*options, checked, *libs, *THREADS, "-o", exe], work)
        status, stdout = (42, "") if name == "runtime_values" else (0, "42\n")
        command(row, name, [exe], work, status, stdout, timeout=30)
    row["status"] = "pass"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", type=Path, required=True)
    p.add_argument("--clang", default=find_tool("clang", "clang-20"))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--sanitizers", nargs="*", choices=["address", "undefined", "thread"],
                   default=["address", "undefined", "thread"])
    args = p.parse_args()
    if not args.clang:
        p.error("need clang")
    build = args.build.resolve(strict=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for label in ["O0", "O3", "batch", *args.sanitizers]:
        row = dict(probe=label)
        rows.append(row)
        with tempfile.TemporaryDirectory(prefix="lf-lifetime-") as tmp:
            try:
                if label.startswith("O"):
                    lifetime(row, args.clang, Path(tmp), label[1:])
                elif label == "batch":
                    batch(row, args.clang, Path(tmp), build)
                else:
                    sanitized(row, args.clang, Path(tmp), build, label)
            except (RuntimeError, OSError, ValueError, KeyError) as exc:
                row.update(status="failure", reason=str(exc))
        print(label, row["status"], row.get("reason", "")[:180], flush=True)
        report = dict(platform=platform.platform(), rows=rows)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    return int(any(r["status"] == "failure" for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
