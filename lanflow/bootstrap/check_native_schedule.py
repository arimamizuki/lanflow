"""Prove native scheduling contracts through emitted IR, actual linker inputs and final programs.

Not a timing gate. No replacements for the frontend, verifier, linker, or runtime.
"""
import argparse
import contextlib
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
EXT=".exe" if os.name=="nt" else ""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cmd, cwd, status=0):
    cmd=list(map(str,cmd))
    r=subprocess.run(cmd,cwd=cwd,capture_output=True,timeout=90)
    if r.returncode!=status:
        raise RuntimeError(f"{cmd}: expected status {status}, got {r.returncode}; "
                           f"stdout={r.stdout[:300]!r}, stderr={r.stderr[-1400:]!r}")
    return r.stdout.replace(b"\r\n",b"\n"),r.stderr.decode(errors="replace").splitlines()


@contextlib.contextmanager
def one_cpu():
    # Only this test process and its children. Never change the machine default.
    if os.name=="nt":
        kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        h=ctypes.c_void_p(-1)
        mask,system=ctypes.c_size_t(),ctypes.c_size_t()
        if not kernel.GetProcessAffinityMask(h,ctypes.byref(mask),ctypes.byref(system)) or not mask.value:
            raise OSError("cannot read process affinity")
        chosen=mask.value & -mask.value
        if not kernel.SetProcessAffinityMask(h,ctypes.c_size_t(chosen)): raise OSError("cannot set affinity")
        try: yield chosen.bit_length()-1
        finally:
            if not kernel.SetProcessAffinityMask(h,mask): raise OSError("cannot restore affinity")
    else:
        old=os.sched_getaffinity(0)
        chosen=min(old)
        os.sched_setaffinity(0,{chosen})
        try: yield chosen
        finally: os.sched_setaffinity(0,old)


def host_calls(ir):
    return {name:len(re.findall(rb"\bcall i32 @"+symbol+rb"\(",ir)) for name,symbol in (
        ("serial",b"lf_plan_run_v2"),("parallel",b"lf_plan_run_v2_parallel"),("adaptive",b"lf_plan_run_v2_adaptive"))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",required=True,type=Path)
    p.add_argument("--clang",required=True)
    p.add_argument("--lto",action="store_true")
    p.add_argument("--json",type=Path)
    args=p.parse_args()
    b=args.build.resolve(strict=True);driver=b/("lanflow-native"+EXT)
    products=[driver,b/("lanflow-front"+EXT),b/("verify-ssa"+EXT),b/"llvm_runtime.o",b/"plan_runtime.o"]
    if args.lto: products += [b/"runtime-lto-toolchain.txt",b/"llvm_runtime.bc",b/"plan_runtime.bc"]
    report={"artifacts":{x.name:digest(x) for x in products},"sources":{},"builds":[],"ir":{},
            "clang":run([args.clang,"--version"],b)[0].decode().splitlines()[0],
            "target":run([args.clang,"-dumpmachine"],b)[0].decode().strip()}
    with tempfile.TemporaryDirectory(prefix="lf-native-schedule-") as tmp:
        root=Path(tmp); exe=root/("tested"+EXT); ir=root/"module.ll"
        mixed=HERE/"experimental_mixed_cli.lf"; legacy=HERE/"experimental_plan.lf"
        for f in (mixed,legacy): report["sources"][f.name]=digest(f)
        def cli(src,cmd,*opts,status=0):
            return run([driver,src,cmd,"--clang",args.clang,"--locations","--verbose",*opts],root,status)
        ordinary=[]; old=["--pipeline-plan"]
        serial=old+["--pipeline-schedule","serial"]; forced=old+["--pipeline-schedule","parallel"]
        auto=["--pipeline-auto","--pipeline-schedule","parallel"]
        adapt=old+["--pipeline-schedule","adaptive"]
        adapt_auto=["--pipeline-auto","--pipeline-schedule","adaptive"]
        modes=[("ordinary",ordinary,None),("old",old,"serial"),("serial",serial,"serial"),
               ("parallel",forced,"parallel"),("parallel-auto",auto,"parallel"),
               ("adaptive",adapt,"adaptive"),("adaptive-auto",adapt_auto,"adaptive")]
        modules={}
        for label,flags,abi in modes:
            cli(mixed,"emit-llvm",*flags,"-o",ir)
            data=ir.read_bytes();modules[label]=data
            assert host_calls(data)=={n:int(n==abi) for n in ("serial","parallel","adaptive")},(label,host_calls(data))
            report["ir"][label]=digest(ir)
        assert modules["serial"]==modules["old"] and modules["parallel-auto"]==modules["parallel"]
        assert modules["adaptive-auto"]==modules["adaptive"]
        foo=root/"file.txt"; foo.write_bytes("ab水".encode())
        value=sum((x+1)*3 for x in foo.read_bytes())
        expected=b"before\n"+4*(str(value).encode()+b"\n")+b"after\n"
        variants=[(label,flags) for label,flags,_ in modes if label not in ("old","ordinary")]
        for label,flags in variants:
            for opt,lto in ([("0",False),("3",False)]+([("3",True)] if args.lto else [])):
                _,log=cli(mixed,"build",*flags,"--opt",opt,*(["--lto"] if lto else []),"-o",exe)
                argv=[x[6:] for x in log if x.startswith("argv: ")]
                mode={"serial":"--emit-pipeline-plan","parallel":"--emit-parallel-pipeline-plan",
                      "parallel-auto":"--probe-parallel-pipeline-plan",
                      "adaptive":"--emit-adaptive-pipeline-plan","adaptive-auto":"--probe-adaptive-pipeline-plan"}[label]
                suf=".bc" if lto else ".o"
                inputs=[Path(x).name for x in argv]
                assert mode in argv and "plan_runtime"+suf in inputs and "llvm_runtime"+suf in inputs
                assert ("-flto=full" in argv)==lto and "-O"+opt in argv
                assert run([exe,foo],root,11)[0]==expected
                assert run([exe],root,7)[0]==b"usage\n"
                with one_cpu() as cpu:
                    assert run([exe,foo],root,11)[0]==expected
                report["builds"].append({"mode":label,"opt":opt,"lto":lto,"cpu_pinned":cpu,
                                         "exe_sha256":digest(exe),"linked":inputs})
        # The child process can legitimately return 3 even after parallel plan
        # selection. It is not a compiler probe and must not be replayed.
        returning=root/"return3.lf"
        text=mixed.read_text(encoding="utf-8")
        assert text.count("return 11")==1
        returning.write_text(text.replace("return 11","return 3"),encoding="utf-8")
        for probe,sched in ((auto,"parallel"),(adapt_auto,"adaptive")):
            out,trace=cli(returning,"run",*probe,"--",foo,status=3)
            assert out==expected and f"argv: --probe-{sched}-pipeline-plan" in trace
            assert not any("using ordinary threads" in x for x in trace)
        # The proof succeeded, but this genuine incomplete kit cannot link it.
        # Do not use its perfectly functional ordinary route as a rescue path.
        kit=root/"incomplete";kit.mkdir()
        for item in products[:4]: shutil.copy2(item,kit/item.name)
        for probe in (auto,adapt_auto):
            out,trace=run([kit/driver.name,mixed,"run","--clang",args.clang,*probe,"--",foo],root,1)
            assert not out and any("missing pipeline plan host" in x for x in trace)
        # Target mismatch is a toolchain error, not proof rejection. An
        # otherwise real kit with an incompatible LTO target stamp must fail
        # without replacing an existing destination. No linker is substituted.
        if args.lto:
            for file in ("llvm_runtime.bc","plan_runtime.bc"):
                shutil.copy2(b/file,kit/file)
            target=(b/"runtime-lto-toolchain.txt").read_text().splitlines()
            (kit/"runtime-lto-toolchain.txt").write_text("incompatible-target\n"+target[1]+"\n",encoding="ascii")
            dest=root/"preserved.out";dest.write_bytes(b"previous")
            _,errors=run([kit/driver.name,mixed,"build","--clang",args.clang,*adapt_auto,
                          "--verbose","--lto","-o",dest],root,1)
            assert any("target or Clang version mismatch" in x for x in errors)
            assert not any("using ordinary threads" in x for x in errors) and dest.read_bytes()==b"previous"
        # A legacy plan may succeed in serial mode but must not pretend to be
        # parallel. Auto falls back to ordinary LLVM on eligibility status 3 only.
        cli(legacy,"emit-llvm","-o",ir)
        plain=ir.read_bytes()
        cli(legacy,"emit-llvm",*old,"-o",ir)
        assert b"call i32 @lf_plan_run(" in ir.read_bytes()
        for require,probe in ((forced,auto),(adapt,adapt_auto)):
            _,err=cli(legacy,"emit-llvm",*probe,"-o",ir)
            assert ir.read_bytes()==plain and any("unsupported; using ordinary threads" in x for x in err)
            exe.write_bytes(b"old artifact")
            cli(legacy,"build",*require,"-o",exe,status=1)
            assert exe.read_bytes()==b"old artifact"
            _,logs=cli(legacy,"build",*probe,"-o",exe)
            assert not any(x.startswith("argv: ") and Path(x[6:]).name.startswith("plan_runtime.") for x in logs)
            run([exe],root,476 if EXT else 476%256)
        for bad in (["--pipeline-schedule","parallel"], old+["--pipeline-schedule","guess"],
                    forced+["--pipeline-schedule","serial"],forced+["--cache"],adapt+["--cache"], ["--pipeline-schedule","adaptive"],
                    adapt_auto+["--runtime",b/"llvm_runtime.o"],old+["--pipeline-auto"],
                    old+["--pipeline-schedule"]):
            cli(mixed,"run",*bad,status=2)
        cli(mixed,"run",*forced,"--opt","0","--lto",status=2)
        invalid=root/"invalid.lf";invalid.write_text("fn main() -> Int32 { return false }")
        _,bad=cli(invalid,"run",*auto,status=1)
        assert any("line=1" in x for x in bad) and not any("using ordinary threads" in x for x in bad)
        _,bad=cli(invalid,"run",*adapt_auto,status=1)
        assert any("line=1" in x for x in bad) and not any("using ordinary threads" in x for x in bad)
        invalid.write_text("fn main() -> Int32 { print(99) return 3 }")
        assert cli(invalid,"run",*auto,status=3)[0]==b"99\n"
        assert not list(root.glob(".lf-tmp-*"))
    if args.json: args.json.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(f"{len(report['builds'])} native schedule builds passed on default and single-CPU affinity; IR/links/diagnostics verified")


if __name__=="__main__": main()
