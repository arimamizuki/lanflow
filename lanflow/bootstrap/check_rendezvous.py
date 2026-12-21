"""Stress a verified build's rendezvous probes, with a fresh process per run."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from bootstrap.check_direct import EXE, HERE, ROOT, invoke


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.runs <= 0 or args.timeout <= 0:
        parser.error("runs and timeout must be positive")
    probe = HERE / "direct_rendezvous.lf"
    modes = {
        "interpreter": [sys.executable, "-B", "-c",
                        "from lanflow.compiler import run_file; import sys; "
                        "sys.exit(run_file(sys.argv[1]))", probe],
        **{f"O{level}": [args.build.resolve() / f"rendezvous{level}{EXE}"] for level in (0, 3)},
    }
    reasons = {1: "cancel", 2: "default", 3: "early_send", 4: "wrong_value",
               5: "poll_starvation", 6: "wrong_value", 7: "duplicate", 8: "out_of_order",
               9: "count_mismatch", 10: "closed_receive", 11: "closed_poll"}
    rows = []
    for i in range(args.runs):
        for mode, cmd in modes.items():
            row = invoke(cmd, ROOT, args.timeout)
            if row["reason"] != "exit":
                result = row["reason"]
            elif (row["status"], row["stdout"], row["stderr"]) == (0, "42\n", ""):
                result = "pass"
            else:
                result = reasons.get(row["status"], "unexpected")
            rows.append(dict(run=i, mode=mode, result=result, **row))
    counts = {m: Counter(r["result"] for r in rows if r["mode"] == m) for m in modes}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(counts=counts, rows=rows), indent=2) + "\n", encoding="utf-8")
    print(json.dumps(counts))
    return int(any(row["result"] != "pass" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
