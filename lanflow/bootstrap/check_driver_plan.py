"""End-to-end native-driver contract of the explicit closed-graph pipeline mode."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess as sp
import tempfile

HERE = Path(__file__).resolve().parent
BASE = (HERE / "experimental_plan.lf").read_text(encoding="utf-8")
EXT = ".exe" if os.name == "nt" else ""


def check(build, clang, lto, byte_fixture=None):
    driver = build / ("lanflow-native" + EXT)
    with tempfile.TemporaryDirectory(prefix="lf-driver-plan-") as tmp:
        root = Path(tmp)
        src, ir, exe = root/"graph.lf", root/"graph.ll", root/("app" + EXT)

        def run(args, code=0, match=None, forbidden=None):
            r = sp.run(args, cwd=root, capture_output=True, timeout=60)
            if r.returncode != code or (match and match not in r.stderr) or (forbidden and forbidden in r.stderr):
                raise RuntimeError(f"{args}: {r.returncode}; {r.stdout[:400]!r}; {r.stderr[:1200]!r}")
            return r.stdout

        def cli(cmd, *flags, code=0, match=None, forbidden=None):
            return run([driver, src, cmd, "--locations", "--clang", clang, *flags],
                       code, match, forbidden)

        # Exercise run and built exe. POSIX exit status is modulo 256.
        # Independently call the emitted user main and print its complete i32.
        for source, answer in [(BASE,476),
                               (BASE.replace("i+1","0-715827883").replace("acc = acc+x","acc = acc ^ x"),
                                -2147483648)]:
            src.write_text(source, encoding="utf-8")
            status = answer & (0xffffffff if EXT else 255)
            for is_plan in (False, True):
                flags = ["--pipeline-plan"] if is_plan else []
                cli("emit-llvm", *flags, "-o", ir)
                raw = ir.read_bytes()
                assert (b"@lf_plan_run(" in raw) == is_plan
                assert raw.count(b"define i32 @main(") == 1
                bridge = root/"return.c"
                if is_plan:
                    assert b"define i32 @main()" in raw
                    signature, call = "(void)", "()"
                else:
                    signature, call = "(int,char**)", "(argc,argv)"
                bridge.write_text("#include <stdio.h>\nextern int lf_test_main"+signature+";\n"
                                  "int main(int argc,char **argv){printf(\"%d\\n\",lf_test_main"+
                                  call+");return 0;}\n",encoding="ascii")
                ir.write_bytes(raw.replace(b"define i32 @main(",b"define i32 @lf_test_main("))
                libs=[build/"llvm_runtime.o"]
                if is_plan: libs.append(build/"plan_runtime.o")
                for level in ("0","3"):
                    cli("run", *flags, "--opt", level, code=status)
                    cli("build", *flags, "--opt", level, "-o", exe)
                    run([exe],status)
                    threads=[] if EXT else ["-pthread"]
                    run([clang,"-Wno-override-module","-O"+level,ir,*libs,bridge,*threads,"-o",exe])
                    assert run([exe]).strip()==str(answer).encode()
                if lto: cli("test",*flags,"--opt","3","--lto",code=status)
        # Same emitted plan; auto never inspects diagnostics or program status.
        cli("emit-llvm","--pipeline-plan","-o",ir)
        plan = ir.read_bytes()
        cli("emit-llvm","--pipeline-auto","-o",ir)
        assert ir.read_bytes() == plan
        cli("run","--pipeline-auto",code=status)
        # A plan link failure must not replay even when ordinary runtime works.
        kit = root/"partial-kit"
        kit.mkdir()
        for file in (driver,build/("lanflow-front"+EXT),build/("verify-ssa"+EXT),build/"llvm_runtime.o"):
            shutil.copy2(file,kit/file.name)
        run([kit/driver.name,src,"run","--pipeline-auto","--clang",clang],1,b"missing pipeline plan host")
        # An unproved but valid graph succeeds only via the normal backend.
        src.write_text(BASE.replace("let x = recv(a)", "defer { let unused = 1 } let x = recv(a)"),
                       encoding="utf-8")
        cli("run",code=476 & (0xffffffff if EXT else 255))
        cli("emit-llvm","-o",ir)
        ordinary = ir.read_bytes()
        cli("emit-llvm","--pipeline-auto","--verbose","-o",ir,match=b"unsupported; using ordinary threads")
        assert ir.read_bytes() == ordinary
        run([kit/driver.name,src,"run","--pipeline-auto","--clang",clang],476 & (0xffffffff if EXT else 255))
        for cmd in ("emit-llvm","build"):
            dest=ir if cmd=="emit-llvm" else exe
            dest.write_bytes(b"previous")
            cli(cmd,"--pipeline-plan","-o",dest,code=1,match=b"unsupported experimental pipeline plan")
            assert dest.read_bytes()==b"previous"
        for flags, msg in [(["--cache"],b"artifact cache"),
                           (["--runtime",build/"llvm_runtime.o"],b"bundled runtime")]:
            cli("build","--pipeline-plan",*flags,code=2,match=msg)
        cli("check","--pipeline-plan",code=2,match=b"requires emit-llvm")
        src.write_text("fn main() -> Int32 { return false }",encoding="ascii")
        cli("run","--pipeline-plan",code=1,match=b"line=1")
        cli("run","--pipeline-auto","--verbose",code=1,match=b"line=1",forbidden=b"unsupported; using ordinary threads")
        cli("run","--pipeline-auto","--pipeline-plan",code=2,match=b"choose one")
        src.write_text('fn main() -> Int32 effects {io} { print(99) return 3 }',encoding="ascii")
        assert cli("run","--pipeline-auto",code=3).strip()==b"99"
        if byte_fixture:
            src.write_bytes(byte_fixture.read_bytes())
            for mode in ([],["--pipeline-plan"],["--pipeline-auto"]):
                for link in ([[],["--lto"]] if lto else [[]]):
                    for data in ("","abc","\u6c34"*37,"~"*600):
                        expected = sum((v+1)*3 for v in data.encode("utf-8"))
                        assert cli("run",*mode,*link,"--opt","3","--",data).strip()==str(expected).encode()
                    cli("run",*mode,*link,"--opt","3",code=2)
        assert not list(root.glob(".lf-tmp-*"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,required=True)
    p.add_argument("--clang",required=True)
    p.add_argument("--lto",action="store_true")
    p.add_argument("--byte-fixture",type=Path,help="optional compatible argv Bytes input fixture from R7")
    a=p.parse_args()
    check(a.build.resolve(),a.clang,a.lto,a.byte_fixture)
    print("native CLI ordinary/plan, i32 differential and failure contracts passed")
