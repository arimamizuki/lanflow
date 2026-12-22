"""Exercise the real CLI and the same module's continuations. No timings."""
import argparse
import os
from pathlib import Path
import subprocess as sp

HERE = Path(__file__).resolve().parent

def run(*a, **kw):
    return sp.run(list(map(str,a)),timeout=45,check=True,**kw)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("front","runtime","clang","out"):
        p.add_argument("--"+key,required=True,type=Path)
    p.add_argument("--fixture",type=Path,default=HERE.parent/"experimental_byte_plan.lf")
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    ext=".exe" if os.name=="nt" else ""
    flags=["-Wno-override-module"]+([] if os.name=="nt" else ["-pthread"])
    plan=a.out/"plan.ll"
    native=a.out/"native.ll"
    for mode,path in [("--emit-pipeline-plan",plan),("--emit-llvm",native)]:
        with path.open("wb") as f:run(a.front,a.fixture,mode,stdout=f)
    ir=plan.read_text()
    assert "call i32 @lf_plan_run_bytes(" in ir and "@callbacks = private constant [3 x ptr]" in ir
    assert ir.count("define i32 @main(")==1
    # Only the reentrancy probe renames main and exports a test wrapper.
    # Both ordinary process-entry comparisons use unmodified modules.
    bridge=ir.replace("define i32 @main(","define i32 @orig_main(")
    bridge+='\ndefine i32 @probe_compiled_bytes(ptr %b,i32 %n,ptr %out) {\n'
    bridge+=' %r=call i32 @lf_plan_run_bytes(i32 3,ptr @callbacks,ptr @caps,ptr %b,i32 %n,ptr %out)\n ret i32 %r\n}\n'
    testir=a.out/"probe.ll";testir.write_text(bridge)
    for opt in ("-O0","-O3"):
        preflight=a.out/("contract"+opt+ext)
        run(a.clang,opt,*flags,HERE/"plan_bytes_contract_test.c","-o",preflight)
        run(preflight)
        for name,path,libs in [("native",native,[]),("plan",plan,[HERE/"plan_runtime.c"])]:
            exe=a.out/(name+opt+ext)
            run(a.clang,opt,*flags,path,a.runtime,*libs,"-o",exe)
            for word in ["", "A", "runtime inputs 07", "abcdefghij"*100]:
                got=run(exe,word,stdout=sp.PIPE).stdout.strip()
                assert got==str(sum(3*(b+1) for b in word.encode("ascii"))).encode(),(opt,name,word,got)
        exe=a.out/("probe"+opt+ext)
        run(a.clang,opt,*flags,testir,a.runtime,HERE/"plan_runtime.c",HERE/"plan_bytes_generated_probe.c","-o",exe)
        run(exe)
        print(opt, "4 actual CLI values match both paths")
if __name__=="__main__":main()
