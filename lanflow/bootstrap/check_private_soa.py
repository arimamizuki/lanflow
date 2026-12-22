"""Run the complete private SoA representation through the normal native driver.

Usage: python bootstrap/check_private_soa.py NATIVE_DRIVER MATCHING_FRONT CLANG RUNTIME VERIFY_SSA
"""
from pathlib import Path
import os
import re
import sys
import subprocess
import tempfile

P="record R { x:Int32, y:Int32 }\n"
SIMPLE="var a=[R{x:40,y:1},R{x:0,y:2}] "
def prog(ops):
    return P+"fn main()->Int32{"+SIMPLE+ops+" return 0}"
CASES={
"widths": ("""record R { b:Bool, z:UInt8, h:UInt16, x:Int32, w:UInt32, q:UInt64, f:Float64 }
fn main()->Int32 {
 let z:UInt8=253 let h:UInt16=65533 let w:UInt32=4294967295 let q:UInt64=0xFEDCBA9876543210
 var a=[R{z:z,b:true,h:h,x:-2,w:w,q:q,f:-1.25}, R{x:7,h:h,q:q,w:w,b:false,z:z,f:2.5}]
 let i=1
 a[i].x=a[0].x+44
 if a[i].q!=q || a[i].w!=w || a[i].z!=z || a[0].h!=h || !a[0].b || a[1].b || a[0].f!= -1.25 { return 1 }
 print(a[1].x) return 0
}""",56),
"order": (P+"""fn next(p:&mut Int32)->Int32 { *p=*p+1 return *p }
fn main()->Int32 {var n=0 var a=[R{y:next(&mut n),x:next(&mut n)},R{x:next(&mut n),y:next(&mut n)}]
 var j=0 a[next(&mut j)].y=next(&mut n)
 if j!=1 || n!=5 || a[1].y!=5 || a[0].y!=1 || a[0].x!=2 || a[1].x!=3 {return 1}
 print(42) return 0 }""",16),
"generic": ("""record Row<T>{value:T}
fn add()->Int32{ let a=[Row{value:20},Row{value:22}] return a[0].value+a[1].value }
fn main()->Int32{print(add()) return 0}""",8),
"shadow": (prog("let a=[R{x:42,y:1}] print(a[0].x)"),-1),
"alias": (prog("var b=a b[0].x=42 print(a[0].x)"),0),
"rowsnapshot": (prog("let old=a[0] a[0].x=2 print(old.x+2)"),16),
"rebind": (prog("a=[R{x:42,y:1}] print(a[0].x)"),0),
"captured": (prog("let f=fn()->Int32{return a[0].x+2} print(f())"),0),
"borrow": (P+"fn read(a:&Array<R>)->Int32 {return (*a)[0].x+2} fn main()->Int32{"+SIMPLE+" print(read(&a)) return 0}",0),
"mixed": ('record R {x:Int32,v:Text} fn main()->Int32{let a=[R{x:42,v:"ok"}] print(a[0].x) return 0}',0),
"pass": (P+"fn take(a:Array<R>)->Int32{return a[0].x+2} fn main()->Int32{"+SIMPLE+"print(take(a)) return 0}",0),
}
def main():
    driver, front, clang, rt, verify=sys.argv[1:6]
    inc=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp); exe=d/("case.exe" if os.name=="nt" else "case")
        src=d/"input.lf"; ir=d/"program.ll"; c=d/"program.c"
        for name,(source,size) in CASES.items():
            src.write_bytes(source.encode())
            r=subprocess.run([driver,src,"emit-llvm","-o",ir],capture_output=True,timeout=60)
            if size==-1:
                assert r.returncode and b"duplicate binding" in r.stdout+r.stderr,(name,r.stdout,r.stderr)
                continue
            assert not r.returncode,(name,r.stdout,r.stderr)
            text=ir.read_bytes()
            marker=b"call void @lf_soa_init_"
            assert (marker in text)==bool(size),name
            if size:
                assert f"call ptr @lf_alloc(i64 {size})".encode() in text,name
                group = rb"array" if name=="rowsnapshot" else rb"(?:array|record)"
                assert not re.search(rb"call ptr @lf_"+group+rb"\(i32 [0-9]+\)",text.split(b"define private")[0]),name
            subprocess.run([verify,ir],check=True,timeout=60)
            r=subprocess.run([front,src,"--emit-c","--locations"],capture_output=True,timeout=60)
            assert not r.returncode,(name,r.stdout[:256]); c.write_bytes(r.stdout)
            for unit,opts in [(ir,[rt]),(c,["-I"+str(inc)])]:
                for opt in ["-O0","-O3"]:
                    subprocess.run([clang,opt,"-w","-pthread",unit,*opts,"-o",exe],check=True,timeout=60)
                    assert subprocess.check_output([exe],timeout=30).splitlines()==[b"42"], name
            print("pass",name,flush=True)
if __name__=="__main__":main()
