"""Cross the C ABI through an independent translation unit on the host paths."""
import shutil
import subprocess

import pytest

from bootstrap.check_direct import HERE
from lanflow import backend
from lanflow.compiler import check_source, emit_c11_source, emit_llvm_source
from lanflow.errors import LanFlowError
from lanflow.llvm_io import with_io_runtime
from lanflow.llvm_rt import LLVM_RUNTIME_C


@pytest.mark.parametrize("decl", [
    "record R { x: Text }", "record R { x: Int32, y: Int32, z: Int32 }",
    "record R { x: UInt8, y: UInt8, z: UInt8 }", "record R { n: Float64 }",
    "record R { p: &Int32 }",
])
def test_unimplemented_record_layout(decl):
    src = decl + '\nextern "C" fn take(x: R) -> Int32\nfn main() -> Int32 { return 0 }'
    with pytest.raises(LanFlowError, match="non-FFI type R"):
        check_source(src)


@pytest.mark.parametrize("name", ["ffi_records", "ffi_bytes", "aliases", "invalid_length", "invalid_null", "missing_length"])
@pytest.mark.parametrize("mode", ["ast", "ssa", "llvm"])
@pytest.mark.parametrize("level", [0, 3])
def test_foreign_calls(tmp_path, monkeypatch, name, mode, level):
    cc = shutil.which("clang") or shutil.which("clang-20")
    if not cc:
        pytest.skip("requires Clang")
    invalid = {"invalid_length": -2, "invalid_null": -1, "missing_length": -3}
    if name in invalid:
        source = ('extern "C" fn bridge_buffer(which: Int32) -> Bytes\n'
                  f'fn main() -> Int32 {{ return bytes_len(bridge_buffer({invalid[name]})) }}')
    elif name == "aliases":
        source = "type Data = Bytes\ntype Buffer = Data\n" + (
            HERE / "ffi_bytes.lf").read_text(encoding="utf8").replace("Bytes", "Buffer")
    else:
        source = (HERE / (name + ".lf")).read_text(encoding="utf8")
    runtime = []
    if mode == "llvm":
        target = subprocess.check_output([cc, "-dumpmachine"], text=True).strip()
        code = emit_llvm_source(source, target=target, optimize=level)
        path = tmp_path / "probe.ll"
        if "@lf_llvm_" in code:
            rt = tmp_path / "runtime.c"
            rt.write_text(with_io_runtime(code, LLVM_RUNTIME_C), encoding="utf8")
            runtime.extend([rt, "-pthread"] if "linux" in target else [rt])
    else:
        if mode == "ssa":
            monkeypatch.setattr(backend, "emit_c11", lambda *_a, **_kw: pytest.fail("unexpected fallback"))
        code = emit_c11_source(source, via_ssa=mode == "ssa", optimize=level)
        path = tmp_path / "probe.c"
    path.write_text(code, encoding="utf8")
    exe = tmp_path / "app.exe"
    subprocess.run([cc, f"-O{level}", path, HERE / "ffi_probe.c", *runtime, "-o", exe], check=True, timeout=40)
    result = subprocess.run([exe], capture_output=True, timeout=10)
    expected = (70, b"", b"invalid Bytes from C") if name in invalid else (42, b"", b"")
    assert (result.returncode, result.stdout, result.stderr.rstrip(b"\r\n")) == expected
