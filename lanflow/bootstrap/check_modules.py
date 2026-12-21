"""Verify direct module resolution, source diagnostics and reproducible output."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from bootstrap.check_direct import EXE, invoke

ENTRY = "module main\nimport lib.left\nimport lib.right\nfn main() -> Int32 { return left() + right() }\n"
GRAPH = {
    "main.lf": ENTRY,
    "lib/left.lf": "import value\nfn left() -> Int32 { return value() }\n",
    "lib/right.lf": "import value\nfn right() -> Int32 { return value() }\n",
    "lib/value.lf": "fn value() -> Int32 { return 21 }\n",
}
# Names are visible through the transitive, flat import graph. A sibling on
# disk is invisible until imported. Check diagnostics before invoking clang.
NEGATIVE = {
    "cycle": ({"lib/value.lf": "import left\n"}, "cyclic module import: lib/left.lf"),
    "duplicate": ({"lib/right.lf": GRAPH["lib/right.lf"] + "fn left() -> Int32 { return 1 }\n"},
                  "duplicate function declaration"),
    "missing": ({"lib/left.lf": "import absent\n"}, "cannot read module lib/absent.lf"),
    "syntax": ({"lib/value.lf": "// x\nfn x( }\n"}, "lib/value.lf line=2"),
    "invisible": ({"main.lf": "fn main() -> Int32 { return value() }\n",
                   "value.lf": GRAPH["lib/value.lf"]}, "unknown function value"),
    "type_location": ({"lib/value.lf": "// x\nfn value() -> Int32 {\n    return true\n}\n"},
                      "lib/value.lf line=3 expected Int32, got Bool"),
    "sibling_location": ({"lib/right.lf": "import value\r\nfn right() -> Int32 {\r\n return true\r\n}\r\n"},
                         "lib/right.lf line=3 expected Int32, got Bool"),
    "entry_location": ({"main.lf": ENTRY.replace("left() + right()", "false")},
                       "main.lf line=4 expected Int32, got Bool"),
    "duplicate_location": ({"lib/right.lf": GRAPH["lib/right.lf"] + "fn left() -> Int32 { return 1 }\n"},
                           "lib/right.lf line=3 duplicate function declaration"),
}


def run(compiler, runtime, clang, work):
    rows = []
    hashes = []
    for number in range(2):
        folder = work / f"project {number}"
        for name, src in GRAPH.items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(src.encode())
        ir = folder / "app.ll"
        entry = "main.lf" if number == 0 else folder / "main.lf"
        flags = ["--locations"] if number else []
        emit = invoke([compiler, entry, "--emit-llvm", *flags], folder, 15, ir=ir)
        row = dict(name=f"diamond_{number}", emit=emit, passed=False)
        rows.append(row)
        if not ir.is_file():
            continue
        hashes.append(hashlib.sha256(ir.read_bytes()).hexdigest())
        exe = folder / ("app" + EXE)
        cmd = [clang, "-O3", ir.name, runtime, "-o", exe.name]
        if not EXE:
            cmd.append("-pthread")
        link = row["link"] = invoke(cmd, folder, 30)
        if link["status"] != 0 or not exe.is_file():
            continue
        result = row["run"] = invoke([exe], folder, 10)
        row["passed"] = (result["status"], result["stdout"], result["stderr"]) == (42, "", "")
    rows.append(dict(name="determinism", hashes=hashes, passed=len(hashes) == 2 and hashes[0] == hashes[1]))
    folder = work / "多模块 äΩ"
    folder.mkdir()
    entry = folder / "参数.lf"
    entry.write_text('''import utility
fn main() -> Int32 effects {io} {
    let args = program_args()
    if len(args) != 4 { return 1 }
    let cap = file_cap()
    if !is_ok(write_file(cap,args[0],args[1])) { return 2 }
    if unwrap(read_file(cap,args[0])) != args[1] { return 3 }
    print(unwrap(env_get("LANFLOW_UTF8_TEST")))
    print(args[2])
    print(args[3])
    return answer()
}
''', encoding="utf8")
    (folder / "utility.lf").write_bytes(b"fn answer() -> Int32 { return 37 }\n")
    ir = work / "unicode.ll"
    emit = invoke([compiler, entry, "--emit-llvm", "--locations"], folder, 15, ir=ir)
    row = dict(name="unicode_args_and_files", emit=emit, passed=False)
    rows.append(row)
    if ir.is_file():
        exe = work / ("args" + EXE)
        cmd = [clang, "-O2", ir, runtime, "-o", exe] + ([] if EXE else ["-pthread"])
        link = row["link"] = invoke(cmd, work, 30)
        if link["status"] == 0:
            from unittest.mock import patch
            path = folder / "文件 Ωä.txt"
            with patch.dict("os.environ", LANFLOW_UTF8_TEST="目录 Ωä"):
                proc = row["run"] = invoke([exe, path, "字符 Ωä", "", '1"2\\'], folder, 10)
            row["passed"] = ((proc["status"], proc["stdout"], proc["stderr"]) ==
                             (37, '目录 Ωä\n\n1"2\\\n', "") and path.is_file() and
                             path.read_bytes() == "字符 Ωä".encode())
    for title, (changes, expected) in NEGATIVE.items():
        folder = work / title
        for name, src in {**GRAPH, **changes}.items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(src.encode())
        args = [compiler, "main.lf", "--emit-llvm"]
        if title.endswith("_location"):
            args.append("--locations")
        proc = invoke(args, folder, 10)
        ok = (proc["status"], proc["stdout"], proc["stderr"]) == (1, "err " + expected + "\n", "")
        rows.append(dict(name=title, expected=expected, emit=proc, passed=ok))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="lf-modules-") as folder:
        rows = run(args.compiler.resolve(strict=True), args.runtime.resolve(strict=True),
                   args.clang, Path(folder))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    failed = [row for row in rows if not row["passed"]]
    for row in failed:
        print(row["name"], str(row.get("emit", {}).get("stdout", ""))[:140])
    print(f"{len(rows) - len(failed)}/{len(rows)} module checks passed")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
