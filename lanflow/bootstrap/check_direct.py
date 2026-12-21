"""Run trusted fixtures through the self-hosted SSA -> LLVM compiler only."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXE = ".exe" if os.name == "nt" else ""


@dataclass(frozen=True)
class Case:
    suite: str
    name: str
    status: int
    stdout: str
    source: str | None = None
    modules: tuple[tuple[str, str], ...] = ()
    binary_inputs: tuple[tuple[str, str], ...] = ()


def cases(path: Path, suite: str):
    if suite != "examples":
        for row in json.loads(path.read_text(encoding="utf-8")):
            yield Case("codegen", **row)
    if suite != "codegen":
        # This table stores printed lines without a final newline.
        from benchmarks.backend_matrix import EXAMPLES

        for name, (code, lines) in EXAMPLES.items():
            yield Case("examples", name, code, lines + "\n" if lines else "")


def decode(data: bytes | None) -> str:
    return (data or b"").decode("utf-8", errors="backslashreplace").replace("\r\n", "\n")


def invoke(cmd, cwd, timeout, *, ir=None):
    """Capture failed output, even on timeout. Keep successful IR out of JSON."""
    t0 = time.perf_counter()
    result = dict(command=list(map(str, cmd)), status=None, stdout="", stderr="")
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout)
        result.update(status=proc.returncode, stderr=decode(proc.stderr),
                      reason="exit" if proc.returncode >= 0 else "signal")
        if (ir is not None and proc.returncode == 0
                and b"; LanFlow direct SSA" in proc.stdout.splitlines()
                and b"define i32 @main(" in proc.stdout):
            ir.write_bytes(proc.stdout)
            result.update(ir_bytes=len(proc.stdout), sha256=hashlib.sha256(proc.stdout).hexdigest())
        else:
            result["stdout"] = decode(proc.stdout)
    except subprocess.TimeoutExpired as exc:
        result.update(reason="timeout", stdout=decode(exc.stdout), stderr=decode(exc.stderr))
    except OSError as exc:
        result.update(reason="os_error", stderr=str(exc))
    result["seconds"] = time.perf_counter() - t0
    return result


def prepare(case, work):
    if case.source is None:
        # Preserve sibling modules, e.g. module_main.lf imports math.lf.
        shutil.copytree(ROOT / "examples", work / "examples",
                        ignore=shutil.ignore_patterns("*.exe", "*.o", "*.ll", ".lanflow-cache"))
        return Path("examples") / (case.name + ".lf")
    src = Path("input.lf")
    for name, data in case.binary_inputs:
        if not name.isidentifier():
            raise ValueError(f"invalid fixture name: {name}")
        # Prefix names to avoid Windows device aliases such as NUL.bin.
        (work / f"fixture_{name}.bin").write_bytes(bytes.fromhex(data))
    for name, contents in case.modules:
        if not name.isidentifier() or name == "input":
            raise ValueError(f"invalid module name: {name}")
        (work / f"{name}.lf").write_bytes(contents.encode("utf-8"))
    (work / src).write_bytes(case.source.encode("utf-8"))
    return src


def check(case, args, *, objects=()):
    rows = []
    with tempfile.TemporaryDirectory(prefix="lf-direct-") as tmp:
        work = Path(tmp)
        src = prepare(case, work)
        ir = work / "program.ll"
        emit = invoke([args.compiler, src, "--emit-llvm"], work, args.timeout, ir=ir)
        ssa_check = {"reason": "not_run"}
        verify = {"reason": "not_run"}
        problem = None
        if emit["status"] != 0 or not ir.is_file():
            problem = "emit" if emit["status"] != 0 else "invalid_ir_output"
        elif getattr(args, "ssa_verifier", None):
            ssa_check = invoke([args.ssa_verifier, ir.name], work, args.timeout)
            if ssa_check["status"] != 0 or not ssa_check["stdout"].startswith("ok functions="):
                problem = "verify_ssa"
        else:
            ssa_check["reason"] = "unavailable"
        if not problem and args.verifier:
            verify = invoke([args.verifier, "-passes=verify", "-disable-output", ir.name],
                            work, args.timeout)
            if verify["status"] != 0:
                problem = "verify"
        elif not problem:
            verify["reason"] = "unavailable"
        for level in args.opt:
            row = dict(suite=case.suite, name=case.name, opt=level,
                       expected=dict(status=case.status, stdout=case.stdout, stderr=""),
                       emit=emit, ssa_check=ssa_check, verify=verify, link={"reason": "not_run"},
                       run={"reason": "not_run"}, result=problem)
            rows.append(row)
            if problem:
                continue
            exe = work / f"program-O{level}{EXE}"
            cmd = [args.clang, f"-O{level}", ir.name, args.runtime, *objects, "-o", exe.name]
            if os.name != "nt":
                cmd.append("-pthread")
            link = row["link"] = invoke(cmd, work, args.timeout)
            if link["status"] != 0 or not exe.is_file():
                row["result"] = "link"
                continue
            run = row["run"] = invoke([exe], work, args.timeout)
            if run["reason"] != "exit":
                row["result"] = "run_" + run["reason"]
            elif any(run[key] != value for key, value in row["expected"].items()):
                row["result"] = "mismatch"
            else:
                row["result"] = "pass"
    return rows


def find_tool(*names):
    return next((path for name in names if (path := shutil.which(name))), None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--clang", default=find_tool("clang", "clang-20"))
    parser.add_argument("--verifier", default=find_tool("opt", "opt-20"))
    parser.add_argument("--ssa-verifier", help="path to the native LanFlow verify-ssa executable")
    parser.add_argument("--opt", type=int, nargs="+", choices=range(4), default=[0, 3])
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--suite", choices=("codegen", "examples", "all"), default="all")
    parser.add_argument("--cases", type=Path, default=HERE / "codegen_cases.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.timeout <= 0 or args.jobs < 1 or len(set(args.opt)) != len(args.opt):
        parser.error("use a positive timeout and job count and distinct optimization levels")
    for name in ("compiler", "runtime"):
        value = getattr(args, name).resolve()
        if not value.is_file():
            parser.error(f"missing {name}: {value}")
        setattr(args, name, value)
    for name in ("clang", "verifier", "ssa_verifier"):
        value = getattr(args, name)
        if name != "clang" and value is None:
            continue
        path = shutil.which(value) if value else None
        if not path:
            parser.error(f"missing {name}: {value}")
        setattr(args, name, str(Path(path).resolve()))
    inputs = list(cases(args.cases, args.suite))
    if not inputs:
        parser.error("empty corpus")
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = [row for group in pool.map(lambda item: check(item, args), inputs) for row in group]
    totals = Counter(row["result"] for row in rows)
    report = dict(backend="selfhost-direct-llvm", platform=platform.platform(),
                  machine=platform.machine(), compiler=str(args.compiler),
                  runtime=str(args.runtime), clang=args.clang, verifier=args.verifier,
                  ssa_verifier=args.ssa_verifier,
                  timeout=args.timeout, cases=len(inputs), totals=totals, rows=rows)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(inputs)} cases, {len(rows)} runs: {dict(totals)}; {args.output}")
    return int(totals["pass"] != len(rows))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
