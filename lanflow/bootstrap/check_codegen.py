"""Verify the bootstrap C11 subset and the compiler fixed point with real executables."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
FRONT = HERE / "lanflow_front.lf"


def invoke(cmd, work, status=0, timeout=60):
    result = subprocess.run(cmd, cwd=work, capture_output=True, timeout=timeout)
    if result.returncode != status:
        raise AssertionError(
            f"{cmd}: exit {result.returncode} expected {status}\n"
            f"{result.stdout[:300]!r}\n{result.stderr[:900]!r}"
        )
    return result.stdout


def compile_c(source, work, name, cc):
    path = work / (name + ".c")
    exe = work / (name + ".exe")
    path.write_bytes(source)
    invoke([cc, "-std=c11", "-O2", "-Wall", "-Werror", "-I", HERE, path, "-o", exe], work, timeout=120)
    return exe


def emit_all(fronts, source, work):
    expected = None
    for exe in fronts:
        data = invoke([exe, source, "--emit-c"], work)
        if not data.startswith(b'#include "lf_boot.h"'):
            raise AssertionError(f"{exe} did not emit C for {source.name}")
        if expected is None:
            expected = data
        elif data != expected:
            first = next((i for i, (a, b) in enumerate(zip(expected, data)) if a != b),
                         min(len(expected), len(data)))
            raise AssertionError(f"{exe} differs at byte {first} for {source.name}")
    if expected is None:
        raise ValueError("at least one compiler required")
    return expected


def verify(fronts, cc="gcc", host_reference=False, *, install_dir=None):
    """Build two successive native generations. Never normalize C bytes."""
    fronts = [Path(p).resolve() for p in fronts]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        seed = emit_all(fronts, FRONT, work)
        for stage in ("stage2", "stage3"):
            exe = compile_c(seed, work, stage, cc)
            regenerated = invoke([exe, FRONT, "--emit-c"], work)
            if regenerated != seed:
                raise AssertionError(f"{stage} failed byte-for-byte self-reproduction")
            fronts.append(exe)
            seed = regenerated

        rows = json.loads((HERE / "codegen_cases.json").read_text(encoding="utf8"))
        rows.append(dict(name="uint64_max", source="""
            fn main() -> Int32 {
                let x: UInt64 = 18446744073709551615
                print(x)
                print(x + 1)
                return 0
            }""", stdout="18446744073709551615\n0\n", status=0))
        rows.append(dict(name="file_roundtrip", source="""
            fn main() -> Int32 {
                let cap = file_cap()
                if is_ok(read_file(cap, "absent.txt")) { return 2 }
                if !is_ok(write_file(cap, "roundtrip.txt", "payload")) { return 3 }
                print(unwrap(read_file(cap, "roundtrip.txt")))
                return 0
            }""", stdout="payload\n", status=0))
        path = work / "sample.lf"
        for i, row in enumerate(rows):
            path.write_bytes(row["source"].encode())
            source = emit_all(fronts, path, work)
            if row["name"].startswith("generic_"):
                # Count definitions, not prototypes or calls.
                expected = {"generic_reuse": 2, "generic_nested": 4,
                            "generic_recursive": 1, "generic_pair": 2}
                symbols = re.findall(rb"^BV (g_[0-9]+_\w+)\([^)]*\)\{", source, re.M)
                if len(set(symbols)) != expected[row["name"]]:
                    raise AssertionError(f"{row['name']}: unexpected specializations {symbols}")
            programs = [compile_c(source, work, f"case{i}", cc)]
            if host_reference:
                from lanflow.compiler import build_native_file
                for via_ssa in (False, True):
                    target = work / f"host{i}_{int(via_ssa)}.exe"
                    programs.append(build_native_file(path, target, via_ssa=via_ssa))
            for program in programs:
                output = invoke([program], work, row["status"], timeout=10)
                if output.decode("utf8").replace("\r\n", "\n") != row["stdout"]:
                    raise AssertionError(f"{program} {row['name']}: {output!r}")

        for source, reason in [
            ("fn main() -> Int32 { return true }", "expected Int32, got Bool"),
            ("fn main() -> Int32 { var x = 1 let p = &x x = 2 return *p }",
             "cannot write borrowed binding x"),
            ("fn main() -> Int32 { let x = 1 let p = &x\n*p = 2 return x }",
             "cannot assign through immutable reference"),
            ("fn local() -> &Int32 { let x = 1 return &x } fn main() -> Int32 { return 0 }",
             "cannot return reference to local variable x"),
            ("fn main() -> Int32 { let x: UInt64 = 18446744073709551616 print(x) return 0 }",
             "integer literal out of range for UInt64"),
        ]:
            path.write_bytes(source.encode())
            for exe in fronts:
                msg = invoke([exe, path, "--emit-c"], work, 1)
                if not msg.startswith(("err " + reason).encode()) or b"#include" in msg:
                    raise AssertionError(f"unexpected rejection from {exe}: {msg[:200]!r}")
        if install_dir is not None:
            # Publish only after all three generations agree and tests pass.
            target = Path(install_dir)
            target.mkdir(parents=True, exist_ok=False)
            shutil.copy2(fronts[-1], target / ("lanflow-front.exe" if os.name == "nt" else "lanflow-front"))
            shutil.copy2(HERE / "lf_boot.h", target)
            (target / "lanflow-front.c").write_bytes(seed)
        return len(rows), len(seed), hashlib.sha256(seed).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executables", nargs="*", type=Path, help="reuse prebuilt stage 1 executables")
    parser.add_argument("--cc", default=shutil.which("gcc") or "gcc")
    parser.add_argument("--host-reference", action="store_true", help="also compile fixtures with the Python C11 backend")
    parser.add_argument("--install-dir", type=Path,
                        help="save the verified stage 3 compiler, generated C and runtime header in a new directory")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        fronts = args.executables
        if not fronts:
            from lanflow.compiler import build_native_file
            fronts = [build_native_file(FRONT, Path(tmp) / f"stage1_{i}.exe", via_ssa=bool(i), release=True)
                      for i in (0, 1)]
        count, size, digest = verify(fronts, args.cc, args.host_reference, install_dir=args.install_dir)
        print(f"{count} native programs passed, fixed point {size} bytes, SHA-256 {digest}")


if __name__ == "__main__":
    main()
