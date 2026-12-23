"""Check static literal BV lowering and aliasing through the real frontend.

Usage: python3 bootstrap/check_static_values.py FRONT CLANG RUNTIME_OBJECT [VERIFY_SSA]
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRONT = Path(sys.argv[1]).resolve()
CLANG = sys.argv[2]
RUNTIME = Path(sys.argv[3]).resolve()


def check(cmd, **kwargs):
    return subprocess.run(cmd, check=True, timeout=60, **kwargs)


def main():
    src = HERE / "direct_static_values.lf"
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        ir = work / "program.ll"
        with ir.open("wb") as stream:
            check([FRONT, src, "--emit-llvm"], stdout=stream)
        code = ir.read_text(encoding="utf8")
        functions = re.findall(r"^define (?!private )[^\n]+\{\n(.*?)^}", code, re.S | re.M)
        assert functions, "missing direct function definitions"
        user = "\n".join(functions)
        assert "call ptr @lf_text(" not in user, "string/char constructed at run time"
        # There are three payload constructors in the fixture. Only they
        # should dynamically build an enum, while Idle/Busy are shared.
        assert user.count("call ptr @lf_record(i32 2)") == 3
        assert "call ptr @lf_record(i32 1)" not in user
        assert len(re.findall(r"^@lf\.enum\.\d+\.\d+ = private constant", code, re.M)) == 2
        assert len(re.findall(r'^@str\d+ = private constant \[4 x i8\] c"a\\09b\\00"', code, re.M)) == 1
        if len(sys.argv) > 4:
            check([Path(sys.argv[4]).resolve(), ir])
        for opt in ("-O0", "-O3"):
            binary = work / ("test" + opt + (".exe" if sys.platform == "win32" else ""))
            check([CLANG, opt, "-Wno-override-module", "-pthread", ir, RUNTIME, "-o", binary])
            assert check([binary], capture_output=True).stdout.splitlines() == [b"42"]
        print("static BV: IR shape, O0 and O3 semantics passed")


if __name__ == "__main__":
    main()
