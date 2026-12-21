"""Post-build audit of two independent source, compiler and runtime manifests."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
from pathlib import Path

ROUTES = ("cold", "upgrade", "trial")
MODULES = ("stage2", "stage3", "reproduced", "stdlib", "errors", "verify-ssa", "stage3-driver")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_chain(root: Path):
    text = (root / "manifest.txt").read_text(encoding="utf8")
    lines = text.splitlines()
    need(lines[-1:] == ["result=matched cold upgrade trial"], f"incomplete run: {root}")
    records = {}
    sources = {}
    for line in lines:
        if line.startswith("source-lf "):
            _, h, name = line.split(" ", 2)
            sources[name] = h
        if not line.startswith("artifact "):
            continue
        _, h, name = line.split(" ", 2)
        path = (root / name).resolve(strict=True)
        need(root.resolve() in path.parents and name not in records, f"invalid artifact: {name}")
        data = path.read_bytes()
        need(sha256(data).hexdigest() == h, f"invalid checksum: {path}")
        records[name] = h, sha256(data.replace(b"\r\n", b"\n")).hexdigest()
    for name in ("lanflow_front.lf", "lf_boot.h", "verify_ssa.lf", "llvm_runtime.c", "driver.lf", "seed.c"):
        need(name in sources, f"missing source: {name}")
    for name in MODULES:
        need(len({records[f"{r}/{name}.ll"][0] for r in ROUTES}) == 1, f"route differs: {name}")
    for route in ROUTES:
        need(len({records[f"{route}/{n}.ll"][0] for n in MODULES[:3]}) == 1, f"unstable: {route}")
    need((root / "reject.log").read_text(encoding="utf8").find("Unexpected trial seed") >= 0, "missing rejection")
    need("upgrade/stage1.ll" in records and "upgrade/stage1.c" not in records, "missing direct upgrade")
    seed = (root / "cold-seed.c").read_bytes()
    need(seed == (root / "upgrade-seed.c").read_bytes(), "candidate sources differ")
    raw = sha256(seed).hexdigest()
    lf = sha256(seed.replace(b"\r\n", b"\n")).hexdigest()
    need("candidate-native " + raw in lines and "candidate-lf " + lf in lines, "candidate fingerprint")
    records["candidate.c"] = raw, lf
    print(root, len(records) - 1, "artifacts", len(sources), "source entries")
    return lines[:2], sources, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows", type=Path)
    parser.add_argument("linux", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    wrev, ws, win = read_chain(args.windows)
    lrev, ls, linux = read_chain(args.linux)
    need(wrev == lrev and ws == ls, "source revisions or normalized source files differ")
    rows = []
    for name in ["candidate.c", "previous/stage3.ll", "upgrade/stage1.ll",
                 *(f"cold/{m}.ll" for m in MODULES)]:
        need(win[name][1] == linux[name][1], f"normalized output differs: {name}")
        rows.append([name, win[name][0], linux[name][0], win[name][1]])
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", encoding="utf8", newline="") as dest:
        writer = csv.writer(dest, lineterminator="\n")
        writer.writerow(["module", "windows_raw", "linux_raw", "both_lf"])
        writer.writerows(rows)
    print(*wrev, len(rows), "matching normalized outputs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
