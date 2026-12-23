"""Semantic/contract checks for the optional native runtime LTO route (not a benchmark)."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
EXT = ".exe" if os.name == "nt" else ""


def check(build, clang):
    driver = build / ("lanflow-native" + EXT)
    checked = 0
    with tempfile.TemporaryDirectory(prefix="lf-lto-") as tmp:
        work = Path(tmp)

        def expect(cmd, code=0, output=b"", diagnostic=b""):
            nonlocal checked
            proc = subprocess.run(cmd, cwd=work, capture_output=True, timeout=90)
            if (proc.returncode != code or proc.stdout.replace(b"\r\n", b"\n") != output
                    or diagnostic not in proc.stderr):
                raise RuntimeError(f"{cmd}: exit={proc.returncode}, stdout={proc.stdout!r}, "
                                   f"stderr={proc.stderr[:2000]!r}")
            checked += 1

        src = HERE / "direct_scalar_float.lf"
        for opts in (["--opt", "0"], ["--opt", "3"], ["--opt", "2", "--lto"],
                     ["--release", "--lto"]):
            expect([driver, src, "run", "--clang", clang, *opts], output=b"4000000000\n4.25\n42\n")
        for unit in ("snapshot", "rendezvous"):
            expect([driver, HERE / f"direct_{unit}.lf", "run", "--clang", clang, "--opt", "3",
                    "--lto"], output=b"42\n")
        expect([driver, HERE / "ffi_scalars.lf", "run", "--clang", clang, "--c-src",
                HERE / "ffi_probe.c", "--opt", "3", "--lto"], code=42, output=b"-42\n")
        for flags, message in ((["--opt", "0"], b"requires --opt"), (["--opt", "1"], b"requires --opt"),
                               (["--runtime", build / "llvm_runtime.o"], b"matching bundled runtime"),
                               (["--cache"], b"cannot cache")):
            expect([driver, src, "run", "--lto", *flags], 2, diagnostic=message)
        expect([driver, src, "emit-llvm", "--lto"], 2, diagnostic=b"requires build")
        out = work / ("preserved" + EXT)
        previous = b"previous output"
        out.write_bytes(previous)
        expect([driver, src, "build", "--clang", clang, "--lto", "-l", "lf_missing_lto_smoke_lib",
                "-o", out], 1, diagnostic=b"lf_missing_lto_smoke_lib")
        if out.read_bytes() != previous:
            raise RuntimeError("failed LTO link overwrote the previous output")
        # No installed artifact is changed. Fail early on a missing/mismatched
        # opt-in sidecar, with no fallback that would invalidate comparisons.
        local = work / "kit"
        local.mkdir()
        for name in ("lanflow-native" + EXT, "lanflow-front" + EXT, "verify-ssa" + EXT,
                     "llvm_runtime.o"):
            shutil.copy2(build / name, local / name)
        clone = local / driver.name
        exe = work / ("out" + EXT)
        cmd = [clone, src, "build", "--clang", clang, "--lto", "-o", exe]
        expect([clone, src, "run", "--clang", clang, "--opt", "3"], output=b"4000000000\n4.25\n42\n")
        expect(cmd, 1, diagnostic=b"missing runtime bitcode")
        shutil.copy2(build / "llvm_runtime.bc", local / "llvm_runtime.bc")
        expect(cmd, 1, diagnostic=b"missing LTO toolchain record")
        actual = (build / "runtime-lto-toolchain.txt").read_text().splitlines()
        for meta in (["different-target", actual[1]], [actual[0], "different-version"]):
            (local / "runtime-lto-toolchain.txt").write_text("\n".join(meta)+"\n", encoding="ascii")
            expect(cmd, 1, diagnostic=b"target or Clang version mismatch")
        if exe.exists():
            raise RuntimeError("LTO error unexpectedly published an executable")
    return checked


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", type=Path, required=True)
    p.add_argument("--clang", required=True)
    args = p.parse_args()
    print(f"{check(args.build.resolve(), args.clang)} native LTO checks passed")
