"""Exercise R6 nested private columns and ABI value snapshots via the native CLI."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PRE="""record Inner<T>{x:T, flag:Bool}
record Outer<T>{x:T, part:Inner<T>}
fn echo<T>(v:T)->T{return v}
fn old(a:Outer<Int32>)->Int32{return a.x+a.part.x}
"""
INIT="var a=[Outer{x:2,part:Inner{x:40,flag:true}},Outer{part:Inner{flag:false,x:3},x:7}] "
def mainfn(body):
    return PRE+"fn main()->Int32{"+INIT+body+" return 0}"
CASES={
"snapshot-return":mainfn("let r=echo(a[0]) a[0]=a[1] if a[0].part.x!=3 || !r.part.flag {return 1} print(old(r))"),
"subrecord-value":mainfn("let before=echo(a[0].part) a[0].part.x=2 if a[0].part.x!=2 || !before.flag {return 1} print(before.x+2)"),
"crossrow":mainfn("let stash=[a[0],a[1]] a[0]=a[1] a[1].part.x=100 if a[0].part.x!=3 || stash[1].part.x!=3 {return 1} print(old(stash[0]))"),
"order":PRE+"""fn tick(n:&mut Int32)->Int32{*n=*n+1 return *n}
fn main()->Int32{var n=0 var a=[Outer{part:Inner{flag:true,x:tick(&mut n)},x:tick(&mut n)},Outer{x:tick(&mut n),part:Inner{x:tick(&mut n),flag:false}}]
 if n!=4 || a[0].part.x!=1 || a[0].x!=2 || a[1].x!=3 || a[1].part.x!=4 {return 1}
 print(42) return 0}""",
"nested-widths":"""record Small { f:Float64,h:UInt16 } record Wide { f:UInt64, child:Small }
fn main()->Int32{let h:UInt16=65535 let hi:UInt64=0xFEDCBA9876543210
 var a=[Wide{child:Small{h:h,f:-1.25},f:hi},Wide{f:hi,child:Small{f:2.5,h:h}}]
 let snap=echoWide(a[0]) a[0]=a[1] a[1].child.f=3.5
 if a[0].child.f!=2.5 || snap.child.f!= -1.25 || snap.f!=hi || snap.child.h!=h {return 1}
 print(42) return 0}
fn echoWide(w:Wide)->Wide{return w}""",
"depth3":"record L{x:Int32} record M{v:L} record H{v:M} fn main()->Int32{let a=[H{v:M{v:L{x:42}}}] print(a[0].v.v.x) return 0}",
"child-write-fallback":mainfn("a[0].part=Inner{x:42,flag:false} print(a[0].part.x)"),
"captured-array":mainfn("let f=fn()->Int32{return a[0].part.x} a[0].part.x=42 print(f())"),
"borrow-array": PRE+"fn use(a:&Array<Outer<Int32>>)->Int32{return (*a)[0].part.x+2} fn main()->Int32{"+INIT+"print(use(&a)) return 0}",
"nonliteral-init":PRE+"fn main()->Int32{let p=Inner{x:42,flag:true} var a=[Outer{x:2,part:p}] print(a[0].part.x) return 0}",
}
PACKED={"snapshot-return":18,"subrecord-value":18,"crossrow":18,"order":18,"nested-widths":36}
def main():
    driver,front,cc,rt,ver=sys.argv[1:6]
    inc=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp); p=d/"x.lf"; ll=d/"x.ll"; c=d/"x.c"; exe=d/("x.exe" if os.name=="nt" else "x")
        for name,source in CASES.items():
            p.write_bytes(source.encode())
            r=subprocess.run([driver,p,"emit-llvm","-o",ll],capture_output=True,timeout=60)
            assert r.returncode==0,(name,r.stdout,r.stderr)
            ir=ll.read_bytes()
            if name in PACKED:
                assert b"call void @lf_soa_init_" in ir and f"call ptr @lf_alloc(i64 {PACKED[name]})".encode() in ir,name
            else: assert b"call void @lf_soa_init_" not in ir,name
            subprocess.run([ver,ll],check=True,timeout=60)
            r=subprocess.run([front,p,"--emit-c","--locations"],capture_output=True,timeout=60)
            assert r.returncode==0,(name,r.stdout,r.stderr)
            c.write_bytes(r.stdout)
            for unit,extras in ((ll,[rt]),(c,["-I"+str(inc)])):
                for opt in ["-O0","-O3"]:
                    subprocess.run([cc,opt,"-w","-pthread",unit,*extras,"-o",exe],check=True,timeout=60)
                    assert subprocess.check_output([exe],timeout=30).splitlines()==[b"42"], name
            print("pass",name,flush=True)
if __name__=="__main__":main()
