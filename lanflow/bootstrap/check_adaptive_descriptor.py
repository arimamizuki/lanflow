"""Compiler/host contract. No profiling, timing or benchmark constants."""
import argparse,re,subprocess as sp,sys,tempfile,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"experimental"))
from plan_work import read_tables,evaluate
from check_plan_work import BASE,EXACT,program,INIT,LOOP,RET
def run(argv): return sp.run(list(map(str,argv)),capture_output=True,timeout=90)
def ok(argv):
    r=run(argv);assert r.returncode==0,(argv,r.returncode,r.stdout[:200],r.stderr[:500]);return r.stdout
def inspect(ir):
    shapes,tables=read_tables(ir)
    for g,(n,sc,ext) in shapes.items():
        refs=re.findall(rf"^@lf_cost_tables_{g} = private constant \[{n} x ptr\] \[(.*?)\]$",ir,re.M)
        lens=re.findall(rf"^@lf_cost_counts_{g} = private constant \[{n} x i32\] \[(.*?)\]$",ir,re.M)
        assert refs==[", ".join(f"ptr @lf_v2_work1_{g}_{s}" for s in range(n))]
        assert lens==[", ".join("i32 "+str(len(tables[g,s])) for s in range(n))]
        desc=f"@lf_cost_desc_{g} = private constant {{i32,i32,i32,i32,ptr,ptr}} {{i32 1,i32 {n},i32 {sc},i32 {ext},ptr @lf_cost_counts_{g},ptr @lf_cost_tables_{g}}}"
        assert ir.count(desc)==1
        actual=[line for line in ir.splitlines() if "call i32 @lf_plan_run_v2_adaptive(" in line and f",ptr @lf_v2_fns_{g}," in line]
        assert len(actual)==1 and actual[0].endswith(f",ptr %results,ptr @lf_cost_desc_{g})")
    return shapes
def gate(front,kit,cc):
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/"app.lf"; exe=Path(tmp)/("app.exe" if os.name=="nt" else "app")
        def emit(text,mode):
            src.write_bytes(text.encode());return ok([front,src,mode]).decode().replace("\r\n","\n")
        multi=BASE.replace("fn measure","pipeline second {feed -> relay\n relay -> tally}\nfn measure").replace("fold(raw,n,k,n,k,n,k,total,hits)","fold(raw,n,k,n,k,n,k,total,hits)\n second(raw,n,k,n,k,n,k,total,hits)")
        unknown=program(INIT+LOOP.replace("0..k","0..(k-1)")+RET)
        overflow=program(INIT+LOOP.replace("0..k","0..2147483647")+LOOP.replace("0..k","0..2147483647").replace("for j","for h")+RET)
        for name,text in (("exact",EXACT),("multi",multi),("unknown",unknown),("overflow",overflow)):
            ir=emit(text,"--emit-adaptive-pipeline-plan")
            assert ir==emit(text,"--probe-adaptive-pipeline-plan")
            shapes=inspect(ir)
            assert len(shapes)==(2 if name=="multi" else 1)
            for schedule in ("--emit-pipeline-plan","--emit-parallel-pipeline-plan"):
                alt=emit(text,schedule)
                assert "@lf_cost_desc_" not in alt and "lf_plan_run_v2_adaptive" not in alt and read_tables(ir)==read_tables(alt)
            ordinary=emit(text,"--emit-llvm")
            assert "@lf_cost_desc_" not in ordinary and "lf_plan_run_v2_adaptive" not in ordinary
            g=next(iter(shapes))
            bound=evaluate(ir,[4,3],g)["stages"][0]["per_item"]["operators"]
            assert name not in ("unknown","overflow") or bound[1] is None
            assert name!="exact" or bound==[4,4]
            assert evaluate(ir,[-3,2147483647],g)["stages"][0]["whole_stage"]["operators"]==[0,0]
            print(name,"live pointer tables/row counts agree with source metadata",flush=True)
        for bad,rc in [((HERE/"experimental_plan.lf").read_text(encoding="utf8"),3),(program("return 1/(i-1)"),3),("fn main()->Int32{return missing}",1)]:
            src.write_bytes(bad.encode());r=run([front,src,"--probe-adaptive-pipeline-plan"]);assert r.returncode==rc and (r.stdout==b"" if rc==3 else b"err " in r.stdout)
        if not kit:return
        driver=kit/("lanflow-native.exe" if os.name=="nt" else "lanflow-native")
        for name,text in (("exact",EXACT),("unknown",unknown)):
            src.write_bytes(text.encode())
            for opts in (["--opt","0"],["--opt","3"],["--opt","3","--lto"]):
                for mode in ([],["--pipeline-plan","--pipeline-schedule","adaptive"]):
                    ok([driver,src,"build","--clang",cc,*opts,*mode,"-o",exe])
                    assert run([exe]).returncode==2
                    for value in ("","a","ABC","p"*33):
                        got=list(map(int,ok([exe,value]).splitlines()));raw=value.encode()
                        def calc(n,b):
                            vs=[((raw[i] if i<len(raw) else -1)+max(0,b-(name=="unknown"))+b)*3-b for i in range(max(n,0))]
                            return [sum(w>=b for w in vs),sum(vs)]
                        want=calc(len(raw)+2,7)+calc(-len(raw)-1,31)+calc(len(raw)+1,2)
                        assert got==want,(name,opts,mode,value,got,want)
                print(name,opts,"native/adaptive agree with independent two-output oracle",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--front",type=Path,required=True);p.add_argument("--kit",type=Path);p.add_argument("--clang");a=p.parse_args();gate(a.front.resolve(),a.kit.resolve() if a.kit else None,a.clang)

