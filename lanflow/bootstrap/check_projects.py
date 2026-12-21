"""Offline projects, package locks and cache invalidation in a clean external directory."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from bootstrap.check_direct import EXE, invoke
from lanflow.pkg import PackageGraph


def exercise(build: Path, work: Path):
    driver = build / ("lanflow-native" + EXE)
    app = work / "示例 Ω"
    lib = work / "helper"
    base = work / "base"
    cache = work / "缓存 ä"
    for path in app, lib, base:
        (path / "src").mkdir(parents=True)
    for path, name, entry, deps in (
        (app, "app", "main", 'helper = { version = "^1.0.0", path = "../helper" }'),
        (lib, "helper", "helper", 'base = ">=1.1.0"'),
        (base, "base", "value", ""),
    ):
        (path / "lanflow.toml").write_bytes((
            f'[package]\nname = "{name}" # comment\nversion = "1.2.0"\nentry = "src/{entry}.lf"\n\n'
            f'[dependencies]\n{deps}\n').encode())
    entry = app / "src/main.lf"
    entry.write_bytes(b"import helper\nfn main() -> Int32 effects {io} { print(answer()) return 0 }\n")
    module = lib / "src/helper.lf"
    module.write_bytes(b"import value\nfn answer() -> Int32 { return twice(21) }\n")
    leaf = base / "src/value.lf"
    leaf.write_bytes(b"fn twice(i: Int32) -> Int32 { return i*2 }\n")
    lock = app / "lanflow.lock"
    rows = []

    def expect(label, args, code=0, output=None, diagnostic=None, extra=lambda: True):
        proc = invoke([driver, *args], work, 60)
        ok = (proc["status"] == code and (output is None or proc["stdout"] == output)
              and (diagnostic is None or diagnostic in proc["stderr"]) and extra())
        rows.append(dict(name=label, process=proc, passed=ok))

    graph = PackageGraph.from_dir(app)
    locked = [app, "run", "--offline", "--locked"]
    cached = [app, "run", "--offline", "--cache-dir", cache, "--verbose"]
    expect("missing_lock", locked, 1, diagnostic="lock")
    expect("lock", ["pkg", "lock", app], extra=lambda: lock.is_file()
           and json.loads(lock.read_text(encoding="utf8")) == graph.to_lock_dict())
    expect("host_reads_lock", ["pkg", "check", app, "--locked"], extra=graph.verify_lockfile)
    graph.write_lockfile()
    expect("driver_reads_lock", locked, output="42\n")
    expect("cold", cached, output="42\n", diagnostic="cache miss")
    expect("warm", cached, output="42\n", diagnostic="cache hit")
    for binary in cache.glob("*.native"):
        binary.write_bytes(b"truncated")
    expect("corrupt_artifact", cached, output="42\n", diagnostic="cache miss")
    expect("recovered", cached, output="42\n", diagnostic="cache hit")
    expect("missing_tool", [*cached, "--clang", work / "no compiler"], 1, diagnostic="cannot start")
    expect("release", [*cached, "--release"], output="42\n", diagnostic="cache miss")
    expect("release_reuse", [*cached, "--release"], output="42\n", diagnostic="cache hit")
    expect("optimization", [*cached, "--opt", "0"], output="42\n", diagnostic="cache miss")
    expect("restore", cached, output="42\n", diagnostic="cache hit")
    leaf.write_bytes(b"fn twice(i: Int32) -> Int32 { return i*3 }\n")
    expect("changed_lock", locked, 1, diagnostic="lock")
    expect("transitive", cached, output="63\n", diagnostic="cache miss")
    expect("uncached", [app, "run", "--offline"], output="63\n")
    leaf.write_bytes(b"fn twice(i: Int32, j: Int32) -> Int32 { return i*j }\n")
    expect("interface", cached, 1, diagnostic="helper.lf")
    module.write_bytes(b"import value\nfn answer() -> Int32 { return twice(13,5) }\n")
    expect("repaired", cached, output="65\n", diagnostic="cache miss")
    expect("reused", cached, output="65\n", diagnostic="cache hit")
    expect("relocked", ["pkg", "lock", app],
           extra=lambda: PackageGraph.from_dir(app).verify_lockfile())
    (base / "lanflow.toml").write_bytes(b'[package]\nname="base"\nversion="0.1.0"\nentry="src/value.lf"\n')
    expect("version", [app, "check"], 1, diagnostic="version")
    (base / "lanflow.toml").write_bytes(b'[package]\nname="base"\nversion="1.2.0"\n'
                                       b'entry="src/value.lf"\n[dependencies]\nhelper="*"\n')
    expect("cycle", [app, "check"], 1, diagnostic="cyclic")
    (base / "lanflow.toml").unlink()
    expect("missing", [app, "check"], 1, diagnostic="cannot resolve")
    # A plain file has no package-wide hash. These checks depend entirely on
    # the same parser and import resolver used for direct compilation.
    plain = work / "standalone"
    plain.mkdir()
    (plain / "main.lf").write_bytes(entry.read_bytes())
    (plain / "helper.lf").write_bytes(module.read_bytes())
    local = plain / "value.lf"
    local.write_bytes(leaf.read_bytes())
    standalone = [plain / "main.lf", "run", "--cache", "--verbose"]
    expect("file_cold", standalone, output="65\n", diagnostic="cache miss")
    (plain / "unrelated.lf").write_bytes(b"fn broken(\n")
    expect("file_unrelated", standalone, output="65\n", diagnostic="cache hit")
    local.write_bytes(b"fn twice(i: Int32, j: Int32) -> Int32 { return i+j }\n")
    expect("file_transitive", standalone, output="18\n", diagnostic="cache miss")
    local.unlink()
    expect("file_missing", standalone, 1, diagnostic="cannot read module")
    expect("unknown_flags", [app, "build", "--via-ssa"], 2,
           extra=lambda: not list(work.rglob(".lf-tmp-*")))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="lf pkg ") as tmp:
        rows = exercise(args.build.resolve(strict=True), Path(tmp))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    failed = [r for r in rows if not r["passed"]]
    for r in failed:
        p = r["process"]
        print(r["name"], p["status"], p["stdout"][:100], p["stderr"][-200:])
    print(f"{len(rows)-len(failed)}/{len(rows)} project cases")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
