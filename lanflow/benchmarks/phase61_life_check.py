"""Check all Life cells across five languages. This is a correctness run only."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import sys

from benchmarks.bounded_run import bounded
from benchmarks.run_rattle_eval import EXE, LIFE_C, LIFE_LF, LIFE_PY, ROOT


def grids():
    """Independent oracle with periodic boundaries and simultaneous updates."""
    seed = 17
    a = []
    for _ in range(4096):
        seed = (seed * 1665 + 1013903) % 1048576
        a.append(seed // 524288)
    yield bytes(a)
    neighbors = [
        [((y + j) % 64) * 64 + (x + i) % 64
         for j in (-1, 0, 1) for i in (-1, 0, 1) if i or j]
        for y in range(64) for x in range(64)
    ]
    for _ in range(200):
        counts = [sum(a[n] for n in ns) for ns in neighbors]
        a = [int(n == 3 or (n == 2 and cell)) for cell, n in zip(a, counts)]
    yield bytes(a)


def instrument(source, before, after, dump):
    for marker in (before, after):
        if source.count(marker) != 1:
            raise ValueError(f"Life kernel changed near {marker!r}")
    return source.replace(before, dump + "\n" + before).replace(after, dump + "\n" + after)


def sources():
    c = instrument(LIFE_C, " for(int i=0;i<100;i++)", " for(int i=0;i<4096;i++)s+=",
                   ' for(int i=0;i<4096;i++) printf("%d\\n",a[i]);')
    rs = (ROOT / "benchmarks/kernels/life.rs").read_text(encoding="utf8")
    return {
        "lf": instrument(LIFE_LF, " for i in 0..100 {", " var s=0",
                         " for j in 0..4096 { print(a[j]) }"),
        "c": c,
        "cpp": c,
        "rs": instrument(rs, "    for _ in 0..100", "    let s: i32 =",
                         '    for cell in &a { println!("{cell}"); }'),
        "py": instrument(LIFE_PY, "for _ in range(100):", "print(sum(",
                         "for cell in a: print(cell)"),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--package", type=Path, required=True, help="unpacked local preview")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--mib", type=int, default=512)
    args = p.parse_args()
    package = args.package.resolve(strict=True)
    meta = json.loads((package / "manifest.json").read_text(encoding="utf8"))
    build = package / "bin"
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    manifest = dict(compiler=meta["compiler"], system=platform.platform(), seed=17,
                    rows=64, columns=64, generations=200, purpose="correctness only",
                    inputs={}, tools={}, results={})

    def run(*cmd):
        row = bounded(cmd, out, args.mib, timeout=90)
        with (out / "commands.jsonl").open("a", encoding="utf8") as log:
            log.write(json.dumps(row) + "\n")
        if row["status"] != 0:
            raise RuntimeError(f"{cmd[0]} exited {row['status']}: {row['stderr'][-400:]}")
        return row

    def save():
        (out / "check.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")

    required = {"manifest.json", "bin/llvm_runtime.o",
                *(f"bin/{name}{EXE}" for name in ("lanflow-native", "lanflow-front", "verify-ssa"))}
    for line in (package / "SHA256SUMS").read_text(encoding="utf8").splitlines():
        pin, name = line.split("  ", 1)
        if name in required:
            if sha256((package / name).read_bytes()).hexdigest() != pin:
                raise ValueError(f"package mismatch: {name}")
            manifest["inputs"][name] = pin
    if required != manifest["inputs"].keys():
        raise ValueError("missing tool or manifest digest")
    clang, cxx, rust = (shutil.which(tool) for tool in ("clang", "clang++", "rustc"))
    if not all((clang, cxx, rust)):
        p.error("clang, clang++ and rustc must be on PATH")
    for tool in (clang, cxx, rust, sys.executable):
        manifest["tools"][Path(tool).name] = run(tool, "--version")["stdout"].splitlines()[0]
    initial, final = grids()
    checksum = sum(i * value for i, value in enumerate(final, 1))
    if checksum != 983886:
        raise ValueError(f"oracle changed: {checksum}")
    for name, grid in [("initial", initial), ("final", final)]:
        (out / (name + ".bin")).write_bytes(grid)
        manifest[name] = sha256(grid).hexdigest()
        manifest[name + "_live"] = sum(grid)
    manifest["checksum"] = checksum
    for suffix, source in sources().items():
        path = out / ("life." + suffix)
        path.write_bytes((source + "\n").encode())
        manifest["inputs"][path.name] = sha256(path.read_bytes()).hexdigest()
    save()
    link = [] if EXE else ["-pthread", "-lm"]
    rust_link = ["-C", "link-self-contained=yes", "-C", f"linker={clang}"] if EXE else []
    builds = {
        "LanFlow": [clang, "-O3", "life.ll", build / "llvm_runtime.o", *link],
        "C": [clang, "-std=c11", "-O3", "life.c"],
        "C++": [cxx, "-std=c++17", "-O3", "life.cpp"],
        "Rust": [rust, "--edition", "2021", "-C", "opt-level=3", *rust_link, "life.rs"],
        "Python": None,
    }
    expected = [*initial, *final, checksum]
    for language, command in builds.items():
        manifest["results"][language] = "started"
        save()
        try:
            if language == "LanFlow":
                emitted = run(build / ("lanflow-native" + EXE), "life.lf", "emit-llvm",
                              "--verbose", "-o", "life.ll")
                if "backend: selfhost SSA -> LLVM" not in emitted["stderr"]:
                    raise ValueError("unexpected backend")
                run(build / ("verify-ssa" + EXE), "life.ll")
            if command:
                exe = out / (language + EXE)
                run(*command, "-o", exe)
                row = run(exe)
            else:
                row = run(sys.executable, "life.py")
            cells = [int(v) for v in row["stdout"].splitlines()]
            if cells != expected or row["stderr"]:
                pos = next((i for i, (x, y) in enumerate(zip(cells, expected)) if x != y), None)
                raise ValueError(f"first different item {pos}, output length {len(cells)}, "
                                 f"stderr {row['stderr'][:160]}")
            manifest["results"][language] = "pass"
        except (OSError, ValueError, RuntimeError) as e:
            manifest["results"][language] = str(e)
        save()
        print(language, manifest["results"][language], flush=True)
    return int(any(v != "pass" for v in manifest["results"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
