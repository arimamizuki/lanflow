"""Audit mixed plan/thread call sites through the real shipped native driver.

The checks operate on original source. Nothing patches generated IR or supplies
its own entry point, linker, compiler, callbacks or host. No timing measurements.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
EXT = ".exe" if os.name == "nt" else ""


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def proc(args, root, code=0):
    r = subprocess.run([str(x) for x in args], cwd=root, capture_output=True, timeout=90)
    if r.returncode != code:
        raise RuntimeError(f"{args}: expected {code}, got {r.returncode}: {r.stdout[:700]!r} {r.stderr[:1300]!r}")
    return r.stdout.replace(b"\r\n",b"\n"), r.stderr.decode("utf-8",errors="replace").splitlines()


def linked(trace):
    # Only positional Clang link inputs, not a flag announcement or IR declaration.
    return [Path(line[6:]).name for line in trace if line.startswith("argv: ")]


def shape(module):
    plan = rb"\bcall i32 @lf_plan_run_v2\("
    callsite = rb"\bcall void @lf_v2_call_[0-9]+\("
    thread = rb"\bcall ptr @lf_stage\("
    bodies = [
        m.group(1) for m in re.finditer(rb"^define [^\n]*\{\r?\n(.*?)^\}",module,re.M|re.S)]
    return dict(plan_calls=len(re.findall(plan,module)),thread_calls=len(re.findall(thread,module)),
                plan_functions=sum(bool(re.search(plan,b)) for b in bodies),
                thread_functions=sum(bool(re.search(thread,b)) for b in bodies),
                mixed_functions=sum(bool(re.search(thread,b) and re.search(callsite,b)) for b in bodies),
                plan_sites=len(re.findall(callsite,module)))


def verify(args):
    build=args.build.resolve(strict=True)
    driver=build/("lanflow-native"+EXT)
    base=(HERE/"experimental_mixed_cli.lf").read_text(encoding="utf-8")
    manifest={"sources":{}, "kits":{}, "cases":[], "ir":{}, "timings_measured":False}
    files=[driver, build/("lanflow-front"+EXT),build/("verify-ssa"+EXT),build/"llvm_runtime.o",build/"plan_runtime.o"]
    if args.lto: files.extend(build/x for x in ("plan_runtime.bc","llvm_runtime.bc","runtime-lto-toolchain.txt"))
    manifest["kits"]={f.name:sha(f) for f in files}
    manifest["clang_version"]=proc([args.clang,"--version"],build)[0].decode().splitlines()[0]
    manifest["clang_target"]=proc([args.clang,"-dumpmachine"],build)[0].decode().strip()
    with tempfile.TemporaryDirectory(prefix="lf-mixed-cli-") as d:
        root=Path(d); src=root/"driver study.lf"; ir=root/"verified.ll"; exe=root/("verified"+EXT)
        # Same runtime result, but main no longer has the same immutable
        # binding for all counts. No positive site remains in this variant.
        other=base.replace("batch(raw,n,n,n,dest)","let distinct = n+0\n        batch(raw,n,distinct,n,dest)")
        assert other != base
        data=root/"actual input.txt"; normal={}
        for case,source in (("mixed",base),("ordinary_only",other)):
            src.write_text(source,encoding="utf-8")
            manifest["sources"][case]=sha(src)
            for mode in ("ordinary","auto","plan"):
                flags=[] if mode=="ordinary" else ["--pipeline-"+mode]
                common=[driver,src,"--locations","--verbose","--clang",args.clang,*flags]
                if case=="ordinary_only" and mode=="plan":
                    ir.write_bytes(b"save old output")
                    _,log=proc([*common,"emit-llvm","-o",ir],root,1)
                    assert "unsupported experimental pipeline plan" in "\n".join(log)
                    assert ir.read_bytes()==b"save old output"
                    continue
                proc([*common,"emit-llvm","-o",ir],root)
                raw=ir.read_bytes()
                counts=shape(raw)
                plan=case=="mixed" and mode!="ordinary"
                assert counts["plan_calls"] == int(plan), (case,mode,counts)
                assert counts["plan_functions"]==counts["mixed_functions"]==int(plan) and counts["plan_sites"]==2*int(plan),(case,mode,counts)
                assert counts["thread_calls"]==(3 if plan else 9) and counts["thread_functions"]==(1 if plan else 2),(case,mode,counts)
                if mode=="ordinary": normal[case]=raw
                if case=="ordinary_only" and mode=="auto": assert raw==normal[case]
                manifest["ir"][case+"/"+mode]={"sha256":sha(ir),**counts}
                for level,lto in ([("0",False),("3",False)]+([("3",True)] if args.lto else [])):
                    _,log=proc([*common,"build","--opt",level,*(["--lto"] if lto else []),"-o",exe],root)
                    libs=linked(log)
                    suffix=".bc" if lto else ".o"
                    assert ("llvm_runtime"+suffix) in libs
                    assert ("plan_runtime"+suffix in libs)==plan
                    assert not any(x in libs for x in ("plan_runtime"+(".o" if lto else ".bc"),"llvm_runtime"+(".o" if lto else ".bc")))
                    assert ("-flto=full" in libs)==lto and "-O"+level in libs
                    content=[b"",b"ABC","\u6c34\n\u00e9".encode(),b"Z"*259]
                    for blob in content:
                        data.write_bytes(blob)
                        val=str(sum((b+1)*3 for b in blob)).encode()+b"\n"
                        out,_=proc([exe,data],root,11)
                        assert out==b"before\n"+4*val+b"after\n",(case,mode,level,out)
                    assert proc([exe],root,7)[0]==b"usage\n"
                    manifest["cases"].append(dict(case=case,mode=mode,optimization=level,lto=lto,
                        host="plan_runtime"+suffix if plan else None,link_inputs=libs,fixture_runs=5))
        assert not list(root.glob(".lf-tmp-*"))
    return manifest


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,required=True)
    p.add_argument("--clang",required=True)
    p.add_argument("--lto",action="store_true")
    p.add_argument("--json",type=Path)
    args=p.parse_args()
    result=verify(args)
    if args.json: args.json.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(f"{len(result['cases'])} actual native builds, {sum(x['fixture_runs'] for x in result['cases'])} executable observations; mixed and fallback contracts passed")
