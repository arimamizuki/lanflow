"""Check division failure separately from ordinary program exit status."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import signal

from bootstrap import check_direct as direct
from bootstrap.width_cases import zero_cases


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler", type=Path, required=True)
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--clang", default=direct.find_tool("clang", "clang-20"))
    p.add_argument("--verifier", default=direct.find_tool("opt", "opt-20"))
    p.add_argument("--timeout", type=float, default=15)
    args = p.parse_args()
    args.compiler = args.compiler.resolve(strict=True)
    args.runtime = args.runtime.resolve(strict=True)
    args.opt = [0, 3]
    if not args.clang:
        p.error("Clang is required")
    status = 0xC000001D if os.name == "nt" else -signal.SIGILL
    reason = "exit" if os.name == "nt" else "signal"
    rows = []
    for case in zero_cases():
        for row in direct.check(case, args):
            run = row["run"]
            expected = dict(status=status, reason=reason, stdout="", stderr="")
            # On x86-64 llvm.trap lowers to ud2. A generic failure, timeout,
            # stale executable or segmentation fault is never a passing trap.
            row["expected"] = expected
            if all(run.get(k) == v for k, v in expected.items()):
                row["result"] = "expected_trap"
            elif row["result"] == "pass":
                row["result"] = "missing_trap"
            rows.append(row)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    count = sum(row["result"] == "expected_trap" for row in rows)
    print(f"{count}/{len(rows)} x86-64 division traps")
    return int(not rows or count != len(rows))


if __name__ == "__main__":
    raise SystemExit(main())
