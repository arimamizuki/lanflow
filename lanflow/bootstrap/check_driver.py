"""Exercise the standalone native driver outside the source and tool directories."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from bootstrap.check_direct import EXE, invoke


def test_driver(driver, work, clang):
    rows = []
    app = work / "试验 äΩ & build"
    app.mkdir()
    source = app / "入口.lf"
    source.write_text('''import helper
fn main() -> Int32 effects {io} {
    let args = program_args()
    for i in 0..len(args) { print(args[i]) }
    print(answer())
    return 37
}
''', encoding="utf8")
    util = app / "helper.lf"
    util.write_bytes(b'import numbers\nfn answer() -> Int32 { return twice(21) }\n')
    (app / "numbers.lf").write_bytes(b'fn twice(i: Int32) -> Int32 { return i*2 }\n')
    out = app / ("外部 program" + EXE)
    ir = app / "file name.ll"

    def verify(name, cmd, status=0, stdout=None, error=None, extra=lambda: True):
        result = invoke(cmd, work, 60)
        success = (result["status"] == status and (stdout is None or result["stdout"] == stdout)
                   and (error is None or error in result["stderr"]) and extra())
        rows.append(dict(name=name, process=result, passed=success))

    verify("check", [driver, "check", source], stdout="ok\n")
    verify("default_check", [driver, source], stdout="ok\n")
    verify("emit", [driver, source, "emit-llvm", "-o", ir],
           extra=lambda: ir.is_file() and b"define i32 @main(" in ir.read_bytes())
    verify("build", [driver, source, "build", "--via-llvm", "--opt", "3", "--clang", clang, "-o", out],
           extra=out.is_file)
    args = ["含 空格", "äΩ", "", '1"2\\', "&echo hi", "--opt", "x \\\\", 'x\\"y']
    expected = "\n".join(args) + "\n42\n"
    verify("executable", [out, *args], 37, expected)
    verify("run", [driver, "run", source, "--clang", clang, "--", *args], 37, expected)
    (app / "passing.lf").write_bytes(b'fn main() -> Int32 effects {io} { print("passed") return 0 }\n')
    verify("test_success", [driver, "test", app / "passing.lf", "--clang", clang], 0, "passed\n")
    verify("test_failure", [driver, "test", source, "--clang", clang], 37, "42\n")
    ffi = app / "ffi.lf"
    ffi.write_bytes(b'extern "C" fn probe(x: Int32) -> Int32\nfn main() -> Int32 { return probe(21) }\n')
    native = app / "桥 接.c"
    native.write_bytes(b"int probe(int x){return x*2;}\n")
    runtime = driver.parent / "llvm_runtime.o"
    verify("ffi", [driver, ffi, "run", "--c-src", native, "--runtime", runtime, "--clang", clang], 42, "")
    verify("missing_runtime", [driver, source, "build", "--runtime", work / "absent.o"], 1,
           error="missing runtime")
    verify("uncached_link_input", [driver, source, "run", "--cache", "--c-src", native], 2)
    library = Path(__file__).resolve().parent / "stdlib/core.lf"
    verify("stdlib", [driver, library, "emit-stdlib", "-o", ir],
           extra=lambda: ir.is_file() and b"@lfcore_partition(" in ir.read_bytes())
    verify("bad_opt", [driver, source, "build", "--opt", "9"], 2)
    verify("no_fallback", [driver, source, "build", "--clang", work / "missing", "-o", out],
           127, error="missing")
    verify("preserved_after_link_error", [out], 37, "42\n")
    util.write_text('fn answer() -> Int32 {\n return false\n}\n', encoding="utf8")
    verify("source_error", [driver, source, "build", "-o", out], 1, error="helper.lf line=2")
    verify("preserved_after_input_error", [out], 37, "42\n")
    verify("cleanup", [driver, source, "check"], 1, error="helper.lf line=2",
           extra=lambda: not list(work.rglob(".lf-tmp-*")))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    driver = args.build.resolve(strict=True) / ("lanflow-native" + EXE)
    with tempfile.TemporaryDirectory(prefix="lf driver ") as directory:
        work = Path(directory)
        rows = test_driver(driver, work, args.clang)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    failed = [r for r in rows if not r["passed"]]
    for row in failed:
        proc = row["process"]
        print(row["name"], proc["status"], repr(proc["stdout"][:130]), repr(proc["stderr"][:130]))
    print(f"{len(rows)-len(failed)}/{len(rows)} driver cases")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
