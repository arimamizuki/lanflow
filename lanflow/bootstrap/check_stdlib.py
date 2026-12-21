"""Check the standard library object's isolation, outputs and arena teardown."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile

from bootstrap.check_direct import EXE, HERE, find_tool, invoke
from bootstrap.check_rejections import rejected
from bootstrap.runtime_inventory import CORE, symbols

EXPECTED = "decodes=75833 searches=74899"
UTF = "fn utf8_error(x: Bytes) -> Int32 { return 0 }\n"
HEAD = "fn contains(x: Text, y: Text) -> Int32 "
BAD = [
    ("arity", UTF, "unexpected function list"),
    ("missing", UTF + "fn other() -> Int32 { return 0 }", "missing contains"),
    ("signature", UTF + "fn contains(x: Text) -> Int32 { return 0 }", "bad signature contains"),
    ("recursion", UTF + HEAD + "{return contains(x,y)}", "unexpected call contains"),
    ("builtin", UTF + HEAD + "{if text_contains(x,y) {return 1} return 0}", "disallowed dependency text_contains"),
    ("foreign", UTF + HEAD + '{return 0}\nextern "C" fn f() -> Int32', "unsupported declaration"),
]


def run(build, clang, nm, work, level):
    obj = work / f"core-{level}.o"
    options = [clang, f"-O{level}"]
    compile_core = invoke([*options, "-c", build / "stdlib.ll", "-o", obj], work, 45)
    row = dict(opt=level, emit=compile_core, passed=False)
    if compile_core["status"] != 0 or not obj.exists():
        return row
    row["imports"] = symbols(nm, obj, "--undefined-only")
    row["exports"] = symbols(nm, obj, "--defined-only")
    if row["imports"] or row["exports"] != CORE:
        return row
    exe = work / ("compare" + EXE)
    results = []
    for name, extra in [("reference", []), ("migrated", ["-DLF_STDLIB", obj])]:
        command = [*options, "-std=c11", "-Wall", "-Werror", "-DLF_TEXT_AUDIT",
                   HERE / "runtime_text_compare.c", *extra, "-o", exe]
        if os.name != "nt":
            command.append("-pthread")
        cc = row[name + "_cc"] = invoke(command, work, 45)
        if cc["status"] != 0 or not exe.exists():
            return row
        proc = row[name] = invoke([exe], work, 45)
        output = proc["stdout"].splitlines()
        if proc["status"] != 0 or proc["stderr"] or len(output) != 2 or output[0] != EXPECTED:
            return row
        if not output[1].endswith(" after_cleanup=0"):
            return row
        results.append(output[0])
    policy = work / ("policy" + EXE)
    cmd = [*options, "-std=c11", "-Wall", "-Werror", HERE / "runtime_policy_compare.c", obj, "-o", policy]
    if os.name != "nt":
        cmd.append("-pthread")
    cc = row["policy_cc"] = invoke(cmd, work, 45)
    if cc["status"] != 0 or not policy.exists():
        return row
    proc = row["policy"] = invoke([policy], work, 45)
    row["passed"] = (results == [EXPECTED, EXPECTED] and proc["status"] == 0 and
                     proc["stdout"] == "policy_checks=87301\n" and not proc["stderr"])
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True, type=Path)
    parser.add_argument("--clang", default=find_tool("clang", "clang-20"))
    parser.add_argument("--nm", default=find_tool("llvm-nm", "llvm-nm-20", "nm"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    build = args.build.resolve(strict=True)
    if not args.clang or not args.nm:
        parser.error("need clang and llvm-nm or nm")
    with tempfile.TemporaryDirectory(prefix="lf-core-") as tmp:
        work = Path(tmp)
        rows = [run(build, args.clang, args.nm, work, level) for level in (0, 3)]
        diagnostics = []
        for case, source, error in BAD:
            src = work / f"{case}.lf"
            src.write_bytes(source.encode())
            proc = invoke([build / ("stage3" + EXE), src, "--emit-stdlib"], work, 15)
            expected = "stdlib: " + error
            diagnostics.append(dict(case=case, expected=expected, process=proc, passed=rejected(proc, expected)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(rows=rows, diagnostics=diagnostics), indent=2) + "\n", encoding="utf8")
    for row in rows:
        print("O", row["opt"], row["passed"], row.get("imports"), row.get("migrated", {}).get("stdout", ""))
    for diag in diagnostics:
        if not diag["passed"]:
            print(diag["case"], diag["process"]["stdout"][:120])
    print(sum(d["passed"] for d in diagnostics), "of", len(BAD), "diagnostics")
    return int(not all(d["passed"] for d in rows + diagnostics))


if __name__ == "__main__":
    raise SystemExit(main())
