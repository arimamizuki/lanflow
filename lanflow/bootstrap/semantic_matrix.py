"""Compare seven execution paths using the same fixtures. Only run trusted programs."""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import shutil
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from bootstrap import check_direct as direct

MODES = ("interpreter", "fastvm", "host-c", "host-ssa-c", "host-llvm", "self-c", "direct")
DIAGNOSTIC = "LF-MATRIX-REJECT: "


def child(mode: str, path: Path, target: str) -> int:
    """Isolate the interpreter and code generators from timeouts and fallback."""
    from lanflow import backend, compiler, interpreter
    from lanflow.errors import LanFlowError

    def reject_fallback(*args, **kwargs):
        raise LanFlowError("SSA-C requested an AST fallback")

    try:
        if mode in ("fastvm", "interpreter"):
            compile_fn = interpreter.try_compile_function

            def require_fast(fn, enums):
                compiled = compile_fn(fn, enums)
                if compiled is None:
                    raise LanFlowError(f"FastVM unsupported function {fn.name}")
                return compiled

            interpreter.try_compile_function = require_fast if mode == "fastvm" else lambda *_: None
            vm = interpreter.Interpreter(compiler.check_file(path))
            return vm.run()
        if mode == "host-llvm":
            code = compiler.emit_llvm_file(path, target=target, optimize=2)
        else:
            if mode == "host-ssa-c":
                backend.emit_c11 = reject_fallback
            code = compiler.emit_c11_file(path, via_ssa=mode == "host-ssa-c", optimize=2)
    except LanFlowError as exc:
        print(DIAGNOSTIC + str(exc), file=sys.stderr)
        return 1
    sys.stdout.write(code)
    return 0


def compare(case, args):
    from lanflow.llvm_io import with_io_runtime
    from lanflow.llvm_rt import LLVM_RUNTIME_C

    results = {}
    for mode in args.modes:
        if mode == "direct":
            for row in direct.check(case, args):
                if row["result"] == "emit" and row["emit"]["stdout"].startswith("err "):
                    row["result"] = "rejected" if "define " not in row["emit"]["stdout"] else "partial_ir"
                results["direct-O" + str(row["opt"])] = row
            continue
        with tempfile.TemporaryDirectory(prefix="lf-matrix-") as folder:
            work = Path(folder)
            src = direct.prepare(case, work)
            if mode == "self-c":
                cmd = [args.compiler, src, "--emit-c"]
            else:
                cmd = [sys.executable, "-B", "-X", "utf8", __file__, "--child", mode, src, args.target]
            proc = direct.invoke(cmd, work, args.timeout)
            row = results[mode] = {}
            if proc["reason"] != "exit":
                row.update(result=proc["reason"], process=proc)
                continue
            if proc["status"] == 1 and (proc["stderr"].startswith(DIAGNOSTIC)
                                        or mode == "self-c" and proc["stdout"].startswith("err ")):
                row.update(result="rejected", process=proc)
                continue
            if mode not in ("fastvm", "interpreter"):
                if proc["status"] != 0:
                    row.update(result="emit", process=proc)
                    continue
                code = proc.pop("stdout")
                row.update(emit=proc)
                llvm = mode == "host-llvm"
                path = work / ("app.ll" if llvm else "app.c")
                path.write_bytes(code.encode("utf-8"))
                exe = work / ("app" + direct.EXE)
                cmd = [args.clang, "-O2", path.name, "-o", exe.name]
                if mode == "self-c":
                    cmd.extend(["-std=c11", "-I", direct.HERE])
                if llvm and "@lf_llvm_" in code:
                    (work / "rt.c").write_bytes(with_io_runtime(code, LLVM_RUNTIME_C).encode("utf-8"))
                    cmd.append("rt.c")
                if os.name != "nt":
                    cmd.extend(["-pthread", "-lm"])
                elif "<winsock2.h>" in code or "@lf_llvm_tcp_" in code:
                    cmd.append("-lws2_32")
                link = row["link"] = direct.invoke(cmd, work, args.timeout)
                if link["status"] != 0 or not exe.is_file():
                    row.update(result="link")
                    continue
                proc = direct.invoke([exe], work, args.timeout)
            row["run"] = proc
            if proc["reason"] != "exit":
                row["result"] = proc["reason"]
            elif (proc["status"], proc["stdout"], proc["stderr"]) == (case.status, case.stdout, ""):
                row["result"] = "pass"
            else:
                row["result"] = "mismatch"
    return dict(case=case.name, suite=case.suite, expected=dict(stdout=case.stdout, status=case.status),
                results=results)


def collect(inputs, args):
    """Flush each completed case before starting another single-worker case.

    An interrupted run never gets a completion record. The full matrix
    remains the authoritative output and is always generated from this run.
    """
    from contextlib import nullcontext

    path = args.output / "progress.jsonl"
    log = path.open("x", encoding="utf8") if args.progress else nullcontext()
    rows = []
    with log as stream, ThreadPoolExecutor(max_workers=args.jobs) as pool:
        if stream:
            print(json.dumps(dict(event="start", target=args.target, cases=len(inputs),
                                  modes=args.modes, jobs=args.jobs)), file=stream, flush=True)
        for row in pool.map(lambda item: compare(item, args), inputs):
            rows.append(row)
            if stream:
                print(json.dumps(dict(event="case", row=row), ensure_ascii=False), file=stream, flush=True)
        if stream:
            print(json.dumps(dict(event="end", cases=len(rows))), file=stream, flush=True)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--clang", default=direct.find_tool("clang", "clang-20"))
    parser.add_argument("--verifier", default=direct.find_tool("opt", "opt-20"))
    parser.add_argument("--ssa-verifier", type=Path)
    parser.add_argument("--modes", nargs="+", choices=MODES, default=MODES)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--progress", action="store_true",
                        help="save per-case progress in a new output/progress.jsonl")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--edges-only", action="store_true")
    group.add_argument("--widths-only", action="store_true")
    args = parser.parse_args(argv)
    args.opt = [0, 3]
    args.compiler = args.compiler.resolve(strict=True)
    if args.ssa_verifier:
        args.ssa_verifier = args.ssa_verifier.resolve(strict=True)
    args.runtime = args.runtime.resolve(strict=True)
    if args.jobs < 1 or args.timeout <= 0 or not args.clang or not shutil.which(args.clang):
        parser.error("need Clang, a positive job count and a timeout")
    args.clang = str(Path(shutil.which(args.clang)).resolve())
    target = direct.invoke([args.clang, "-dumpmachine"], ROOT, args.timeout)
    if target["status"] != 0:
        parser.error(str(target))
    args.target = target["stdout"].strip()
    inputs = [] if args.edges_only else list(direct.cases(direct.HERE / "codegen_cases.json", "all"))
    edges = json.loads((direct.HERE / "semantic_edges.json").read_text(encoding="utf-8"))
    inputs += [direct.Case("edge", **row) for row in edges]
    inputs.append(direct.Case("edge", "direct_regressions", 0, "42\n",
                              (direct.HERE / "direct_regressions.lf").read_text(encoding="utf-8")))
    if args.widths_only:
        inputs.clear()
    if not args.edges_only:
        from bootstrap.width_cases import cases as width_cases
        for bits in (8, 16, 32, 64):
            inputs.extend(width_cases(bits))
    args.output.mkdir(exist_ok=True, parents=True)
    if args.progress and (args.output / "progress.jsonl").exists():
        parser.error("progress.jsonl exists, choose a fresh output directory")
    rows = collect(inputs, args)
    modes = list(rows[0]["results"])
    counts = {m: Counter(row["results"][m]["result"] for row in rows) for m in modes}
    with (args.output / "matrix.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["suite", "case", *modes])
        for row in rows:
            w.writerow([row["suite"], row["case"], *(row["results"][m]["result"] for m in modes)])
    report = dict(platform=platform.platform(), target=args.target, counts=counts, rows=rows)
    (args.output / "matrix.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
    print(json.dumps(counts))
    return int(any(counter["pass"] != len(inputs) for counter in counts.values()))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        raise SystemExit(child(sys.argv[2], Path(sys.argv[3]), sys.argv[4]))
    raise SystemExit(main())
