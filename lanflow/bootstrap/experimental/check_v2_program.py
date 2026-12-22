"""Functional check for a compatible file-input two-result LF test program.
CLI: app path n rounds reps; prints sum,count[,extra]. No timings collected.
Supply the actual source; do not substitute or rewrite a failed proof.
"""
import argparse,re,subprocess as sp,os
from pathlib import Path
here=Path(__file__).resolve().parent

def run(*args,**kwargs):
    return sp.run(list(map(str,args)),check=True,timeout=45,**kwargs)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("front","runtime","clang","fixture","out"):p.add_argument("--"+field,type=Path,required=True)
    p.add_argument("--parallel",action="store_true",help="also verify the explicitly parallel emitter against serial and ordinary")
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    out=a.out.resolve();exe=".exe" if os.name=="nt" else "";threads=[] if exe else ["-pthread"]
    def link(name,level,*inputs):
        path=out/(name+level+exe)
        include=["-I"+str(out)] if name=="probe" else []
        run(a.clang,level,"-Wno-override-module",*threads,*include,*inputs,"-o",path)
        return path
    modes=[("serial","--emit-pipeline-plan"),("native","--emit-llvm")]
    if a.parallel:modes.append(("parallel","--emit-parallel-pipeline-plan"))
    for name,flag in modes:
        with (out/(name+".ll")).open("wb") as f:run(a.front,a.fixture,flag,stdout=f)
    chosen="parallel" if a.parallel else "serial"
    (out/"plan.ll").write_bytes((out/(chosen+".ll")).read_bytes())
    ir=(out/"plan.ll").read_text()
    symbol="lf_plan_run_v2_parallel" if a.parallel else "lf_plan_run_v2"
    assert "call i32 @lf_plan_run_v2(" in (out/"serial.ll").read_text()
    if a.parallel:assert "call i32 @lf_plan_run_v2(" not in ir
    # Capture the real graph's table names and arities; no stage C rewrites.
    pat=r"call i32 @"+symbol+r"\(i32 (\d+),\s*ptr (@[\w.]+),\s*ptr (@[\w.]+),\s*i32 1,\s*ptr %[^,]+,\s*i32 (\d+),\s*ptr %[^,]+,\s*i32 2,\s*ptr %[^)]+\)"
    found=set(re.findall(pat,ir))
    if len(found)!=1:raise ValueError("expected exactly one one-span/two-result graph descriptor; no eligible artifact")
    n,fns,caps,nk=found.pop()
    assert 2<=int(nk)<=64 and ir.count("define i32 @main(")==1
    bridge=ir.replace("define i32 @main(","define i32 @probe_unused_main(")
    bridge+=f"""
define i32 @probe_actual_plan(ptr %bytes,i32 %len,ptr %k,ptr %out) {{
  %s=alloca {{ptr,i32}}
  store ptr %bytes,ptr %s
  %l=getelementptr {{ptr,i32}},ptr %s,i32 0,i32 1
  store i32 %len,ptr %l
  %rc=call i32 @{symbol}(i32 {n},ptr {fns},ptr {caps},i32 1,ptr %s,i32 {nk},ptr %k,i32 2,ptr %out)
  ret i32 %rc
}}
"""
    (out/"probe.ll").write_text(bridge)
    inputs=[(b"",0,0),(b"",3,1),(b"0",1,0),(b"0x",4,2),
            (b"1234567890\n",1,3),(b"A123\n\r",17,1),
            (b"3141592653\n"*20,20,2),(b"9"*33,73,0)]
    if a.parallel:inputs.extend([(b"8642097531\n"*11,11,250),(b"3141592653\n"*7,7,1000)])
    for level in ("-O0","-O3"):
        native=link("ordinary",level,out/"native.ll",a.runtime)
        plan=link("closed",level,out/(chosen+".ll"),a.runtime,here/"plan_runtime.c")
        serial=link("serial",level,out/"serial.ll",a.runtime,here/"plan_runtime.c") if a.parallel else None
        raw=[];rows=[]
        for i,(payload,nitem,k) in enumerate(inputs):
            infile=out/"tiny-input.txt";infile.write_bytes(payload)
            def observe(app):
                line=run(app,infile,nitem,k,2,stdout=sp.PIPE).stdout.strip()
                x,y,*_=line.split(b",")
                return int(x),int(y)
            expected=observe(native);assert observe(plan)==expected
            if serial:assert observe(serial)==expected
            raw.append("static const uint8_t d%d[]={%s};"%(i,",".join(map(str,payload)) or "0"))
            rows.append("{d%d,%d,%d,%d,%d,%d}"%(i,len(payload),nitem,k,*expected))
            if nitem==0:
                # This fixture parser accepts unsigned decimal only. Exercise
                # signed negative range directly, using 0-iteration oracle.
                rows.append("{d%d,%d,-3,%d,%d,%d}"%(i,len(payload),k,*expected))
        (out/"oracle.h").write_text("\n".join(raw)+
            "\nstruct OracleCase{const uint8_t *p;int32_t len,n,k,x,y;};\n"+
            "static const struct OracleCase cases[]={"+",".join(rows)+"};\n"+
            "#define SCALAR_COUNT "+nk+"\n#define CASE_COUNT (sizeof(cases)/sizeof(cases[0]))\n")
        probe=link("probe",level,out/"probe.ll",a.runtime,here/"plan_runtime.c",here/"probe_plan_v2.c")
        run(probe);print(level,len(inputs),"paired native/compiled-program answers; reps=2")
if __name__=="__main__":main()
