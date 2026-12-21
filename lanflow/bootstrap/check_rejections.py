"""Negative fixtures must fail with the exact diagnostic and no partial LLVM IR."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from bootstrap.check_direct import Case, HERE, invoke, prepare
from bootstrap.width_cases import rejected as width_rejections
from lanflow.compiler import check_file
from lanflow.errors import LanFlowError
from lanflow.monomorph import monomorphize_program


def cases():
    for bits in (8, 16, 32, 64):
        yield from width_rejections(bits)
    for filename in ("semantic_rejections.json", "borrow_cases.json"):
        for row in json.loads((HERE / filename).read_text(encoding="utf-8")):
            if row["expected"] != "ok":
                yield row


def fixture(row, cwd):
    return prepare(Case("negative", row["name"], 1, "", row["source"], row.get("modules", ())), cwd)


def host_diagnostic(row, path):
    try:
        program = check_file(path)
        if row.get("stage") == "specialize":
            monomorphize_program(program)
    except LanFlowError as exc:
        return exc.message
    return None


def rejected(process, expected):
    return (process["reason"] == "exit" and process["status"] == 1
            and not process["stderr"] and process["stdout"] == f"err {expected}\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--timeout", type=float, default=10)
    args = parser.parse_args(argv)
    compiler = args.compiler.resolve(strict=True)
    rows = []
    for row in cases():
        with tempfile.TemporaryDirectory(prefix="lf-reject-") as folder:
            cwd = Path(folder)
            src = fixture(row, cwd)
            host = host_diagnostic(row, cwd / src)
            native = invoke([compiler, src, "--emit-llvm"], cwd, args.timeout)
        passed = host == row["expected"] and rejected(native, row["expected"])
        rows.append(dict(**row, host=host, native=native, passed=passed))
        if not passed:
            print(row["name"], "host", host, "native", native["status"], native["stdout"][:120])
    count = sum(row["passed"] for row in rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(passed=count, rows=rows), indent=2) + "\n", encoding="utf-8")
    print(f"{count}/{len(rows)} diagnostics matched")
    return int(not rows or count != len(rows))


if __name__ == "__main__":
    raise SystemExit(main())
