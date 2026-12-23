"""Exercise source-based dynamic byte plans without timing them."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
HERE=Path(__file__).resolve().parent
BASE=(HERE/"experimental_byte_plan.lf").read_text(encoding="utf8")
def positives():
    yield "cli",BASE,lambda data:sum((x+1)*3 for x in data)
    yield "direct_bytes",BASE.replace("let sample: Int32 = bytes_at(buf,i)\n        send(q,sample+1)","send(q,bytes_at(buf,i))"),lambda data:sum(x*3 for x in data)
    yield "slice",BASE.replace("let data = bytes_from_text(args[0])","let full = bytes_from_text(args[0])\n    let data = bytes_slice(full,1,bytes_len(full))"),lambda data:sum((x+1)*3 for x in data[1:])
    yield "file",BASE.replace("let data = bytes_from_text(args[0])","let text = unwrap(read_file(file_cap(),args[0]))\n    let data = bytes_from_text(text)"),lambda data:sum((x+1)*3 for x in data)

def negatives():
    yield "source_index_plus",BASE.replace("bytes_at(buf,i)","bytes_at(buf,i+1)")
    yield "source_index_stride",BASE.replace("bytes_at(buf,i)","bytes_at(buf,i*2)")
    yield "source_narrow",BASE.replace("sample: Int32","sample: UInt8").replace("sample+1","42")
    yield "source_not_same_extent",BASE.replace("0..amount","0..(amount+1)",1)
    yield "source_second_observation",BASE.replace("send(q,sample+1)","send(q,sample+bytes_at(buf,i))")
    yield "relay_not_same_extent",BASE.replace("0..limit","0..10")
    yield "sink_close",BASE.replace("    atomic_store(destination,acc)","    close(q)\n    atomic_store(destination,acc)")
    yield "sink_early_store",BASE.replace("acc = acc+x","acc = acc+x atomic_store(destination,acc)")
    yield "alias_extent",BASE.replace("let count = bytes_len(data)","let another = data let count = bytes_len(another)")
    yield "result_alias",BASE.replace("    batch(data,count,count,count,answer)","    let alias = answer batch(data,count,count,count,alias)")
    yield "early_read",BASE.replace("    batch(data,count,count,count,answer)","    let early = atomic_load(answer) batch(data,count,count,count,answer)")
    yield "spawn",BASE.replace("    batch(data,count,count,count,answer)","    spawn { atomic_add(answer,1) } batch(data,count,count,count,answer)")
    yield "call_twice",BASE.replace("batch(data,count,count,count,answer)","batch(data,count,count,count,answer) batch(data,count,count,count,answer)")
    yield "compute_count",BASE.replace("let count = bytes_len(data)","let count = bytes_len(data)+1")

def run(args,where):
    return subprocess.run(args,cwd=where,capture_output=True,timeout=35)
def ok(args,where):
    p=run(args,where)
    if p.returncode:
        raise RuntimeError(f"{args}: {p.stdout[:300]!r} {p.stderr[:300]!r}")
    return p.stdout
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler",required=True,type=Path)
    p.add_argument("--host",type=Path,default=HERE/"experimental"/"plan_runtime.c")
    p.add_argument("--clang",default=shutil.which("clang-20") or shutil.which("clang"))
    p.add_argument("--opt",default=shutil.which("opt-20") or shutil.which("opt"))
    a=p.parse_args(); front=a.compiler.resolve(); host=a.host.resolve(strict=True); runtime=front.with_name("llvm_runtime.o")
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp);lf=w/"case.lf";ll=w/"case.ll";suffix=".exe" if os.name=="nt" else ""
        thread=[] if os.name=="nt" else ["-pthread"]
        def emit(src,flag):
            lf.write_bytes(src.encode())
            return ok([front,lf,flag],w)
        def link(ir,kind,lv):
            ll.write_bytes(ir);exe=w/(kind+suffix)
            libs=[runtime]+([host] if kind=="plan" else [])
            ok([a.clang,"-O"+lv,ll,*libs,*thread,"-o",exe],w)
            return exe
        for name,src,expected in positives():
            plan=emit(src,"--emit-pipeline-plan"); ordinary=emit(src,"--emit-llvm")
            assert b"call i32 @lf_plan_run_bytes(" in plan and b"lf_plan_run_bytes(" not in ordinary
            assert emit(src,"--probe-pipeline-plan")==plan
            ll.write_bytes(plan)
            if a.opt:ok([a.opt,"-passes=verify","-disable-output",ll],w)
            for lv in ("0","3"):
                planned=link(plan,"plan",lv);native=link(ordinary,"normal",lv)
                data=["","x","ABCDEFG","x"*4097]
                if name=="file" or os.name!="nt":data+=["München·猫"]
                for v in data:
                    encoded=v.encode()
                    if name=="file":
                        f=w/"input";f.write_bytes(encoded);arg=str(f)
                    else:arg=v
                    target=expected(encoded)
                    for exe in (planned,native):
                        out=ok([exe,arg],w)
                        assert int(out.strip())==target,(name,lv,v[:20],out[:50],target)
                errors=[[]]+([["not-present-file"]] if name=="file" else [])
                for argv in errors:
                    r1=run([planned,*argv],w);r2=run([native,*argv],w)
                    assert r1.returncode!=0 and (r1.returncode,r1.stdout,r1.stderr)==(r2.returncode,r2.stdout,r2.stderr),(name,argv,r1,r2)
            print(name,"matches regular LLVM at O0/O3")
        # Six R7 denials are now safe in the independent v2 contract. Check
        # their result against both native threads and a bytes_at(-1) oracle;
        # never drop an old negative without a stronger positive assertion.
        upgrades = {"source_index_plus","source_index_stride","source_second_observation",
                    "alias_extent","call_twice","compute_count"}
        for name,src in negatives():
            ordinary=emit(src,"--emit-llvm")
            if name in upgrades:
                planned=emit(src,"--emit-pipeline-plan")
                assert b"call i32 @lf_plan_run_v2(" in planned and emit(src,"--probe-pipeline-plan")==planned
                for lv in ("0","3"):
                    pexe=link(planned,"plan",lv); nexe=link(ordinary,"normal",lv)
                    for data in ("","A","abcde","0123456789"*17):
                        raw=data.encode()
                        def byte(i): return raw[i] if 0<=i<len(raw) else -1
                        amount=len(raw)+(name=="compute_count")
                        val=sum(6*byte(i) if name=="source_second_observation" else
                                3*(1+byte(i+1 if name=="source_index_plus" else i*2 if name=="source_index_stride" else i))
                                for i in range(amount))
                        assert int(ok([pexe,data],w).strip())==int(ok([nexe,data],w).strip())==val,(name,data,lv,val)
                print(name,"promoted to locally-proved v2 (checked oracle)")
                continue
            bad=run([front,lf,"--emit-pipeline-plan"],w)
            assert bad.returncode!=0 and b"unsupported experimental pipeline plan" in bad.stdout and b"define " not in bad.stdout,(name,bad.stdout[:260])
            probe=run([front,lf,"--probe-pipeline-plan"],w)
            assert (probe.returncode,probe.stdout)==(3,b""),(name,probe.returncode,probe.stdout[:256])
            print(name,"refused")
        lf.write_text("fn main() -> Int32 { return missing }")
        probe=run([front,lf,"--probe-pipeline-plan"],w)
        assert probe.returncode==1 and b"err " in probe.stdout
if __name__=="__main__":main()
