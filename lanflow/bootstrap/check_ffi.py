"""Link independently compiled C with direct LanFlow IR and exercise the C ABI."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from bootstrap.check_direct import HERE, Case, check, find_tool, invoke
from bootstrap.check_rejections import rejected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler", type=Path, required=True)
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--cc", default=find_tool("gcc", "clang", "clang-20"))
    p.add_argument("--clang", default=find_tool("clang", "clang-20"))
    p.add_argument("--verifier", default=find_tool("opt", "opt-20"))
    p.add_argument("--ssa-verifier", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--timeout", type=float, default=30)
    args = p.parse_args()
    args.compiler = args.compiler.resolve(strict=True)
    if args.ssa_verifier:
        args.ssa_verifier = args.ssa_verifier.resolve(strict=True)
    args.runtime = args.runtime.resolve(strict=True)
    args.opt = [0, 3]
    if not args.cc or not args.clang or args.timeout <= 0:
        p.error("need a C compiler, clang and a positive timeout")
    outputs = {"ffi_scalars": "-42\n", "ffi_text": "null Text from C\ninvalid UTF-8\ncopy\n"}
    outputs["ffi_records"] = ""
    outputs["ffi_bytes"] = ""
    outputs["ffi_bytes_errors"] = "null Bytes from C\ninvalid Bytes length from C\ninvalid Bytes length from C\n"
    negatives = {
        "reserved": ('extern "C" fn printf(x: Int32) -> Int32', "direct LLVM: conflicting C symbol printf"),
        "stdlib": ('extern "C" fn lfcore_contains(x: Int32) -> Int32',
                   "direct LLVM: conflicting C symbol lfcore_contains"),
        "opaque": ('extern "C" fn take(x: PyValue) -> Int32', "direct LLVM: unsupported C ABI type PyValue"),
        "char": ('extern "C" fn take(x: Char) -> Int32', "direct LLVM: unsupported C ABI type Char"),
        "array": ('extern "C" fn take(x: Array<Int32>) -> Int32',
                  "extern take parameter x has non-FFI type Array<Int32>"),
        "record": ('record R { value: Text }\nextern "C" fn take(x: R) -> Int32',
                   "extern take parameter x has non-FFI type R"),
        "large": ('record R { x: Int32, y: Int32, z: Int32 }\nextern "C" fn take() -> R',
                  "extern take returns non-FFI type R"),
        "odd": ('record R { x: UInt8, y: UInt8, z: UInt8 }\nextern "C" fn take(x: R) -> Int32',
                "extern take parameter x has non-FFI type R"),
    }
    rows, diagnostics = [], []
    with tempfile.TemporaryDirectory(prefix="lf-abi-") as folder:
        work = Path(folder)
        obj = work / "probe.o"
        build = invoke([args.cc, "-std=c11", "-O2", "-Wall", "-Werror", "-c",
                        HERE / "ffi_probe.c", "-o", obj], work, args.timeout)
        if build["status"] == 0 and obj.is_file():
            for name, expected in outputs.items():
                src = (HERE / f"{name}.lf").read_text(encoding="utf-8")
                rows.extend(check(Case("ffi", name, 42, expected, src), args, objects=(obj,)))
        for name, (decl, expected) in negatives.items():
            src = work / f"{name}.lf"
            src.write_bytes((decl + "\nfn main() -> Int32 { return 0 }\n").encode("utf8"))
            proc = invoke([args.compiler, src, "--emit-llvm"], work, args.timeout)
            diagnostics.append(dict(name=name, expected=expected, passed=rejected(proc, expected), process=proc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(build=build, runs=rows, diagnostics=diagnostics), indent=2) + "\n",
                           encoding="utf-8")
    passed = sum(row["result"] == "pass" for row in rows)
    caught = sum(row["passed"] for row in diagnostics)
    size = len(outputs) * len(args.opt)
    print(f"{passed}/{size} C interop runs, {caught}/{len(negatives)} precise diagnostics")
    return int(passed != size or caught != len(negatives))


if __name__ == "__main__":
    raise SystemExit(main())
