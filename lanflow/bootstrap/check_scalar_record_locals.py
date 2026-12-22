"""Exercise actual local-record lowering and the required boxed fallback."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

P = "record Pair<T> { left:T, right:T }\n"
CASES = {
    # Field order differs from declaration. Calls and reads must stay ordered.
    "order": (P + """fn bump(n:&mut Int32)->Int32 { *n=*n+1 return *n }
fn main()->Int32 {
 var n=0
 let r=Pair{right:bump(&mut n),left:bump(&mut n)}
 if n!=2 || r.right!=1 || r.left!=2 {return 1}
 print(42) return 0
}""", 0),
    "widths": ("""record Wide { b:Bool,u:UInt8,h:UInt16,w:UInt32,q:UInt64,f:Float64 }
fn main()->Int32 {
 let b:UInt8=255 let h:UInt16=65535 let w:UInt32=4294967295 let q:UInt64=0xFEDCBA9876543210
 let v=Wide{q:q,f:-1.25,w:w,h:h,b:true,u:b}
 if !v.b || v.u!=b || v.h!=h || v.w!=w || v.q!=q || v.f!= -1.25 {return 1}
 print(42) return 0
}""",0),
    "loop": (P+"""fn main()->Int32 {
 var total=0
 for i in 0..6 { let row=Pair{left:i,right:i+2} if i%2==0 { total=total+row.left } else { total=total+row.right } }
 if total!=21 {return 1} print(42) return 0
}""",0),
    "unused": (P+"fn next(n:&mut Int32)->Int32{*n=*n+1 return *n} fn main()->Int32{var n=40 let p=Pair{left:next(&mut n),right:next(&mut n)} print(n) return 0}",0),
    "shadow": (P+"fn main()->Int32{let p=Pair{left:40,right:2} if true {let p=Pair{right:p.right,left:p.left+p.right} print(p.left)} return 0}",-1),
    "defer": (P+"fn main()->Int32{let p=Pair{left:42,right:0} defer {print(p.left)} return 0}",1),
    "escape": (P+"fn make()->Pair<Int32>{let p=Pair{left:42,right:1} return p}\nfn main()->Int32{print(make().left) return 0}",1),
    "capture": (P+"fn main()->Int32{let p=Pair{left:42,right:1} let f=fn()->Int32{return p.left} print(f()) return 0}",1),
    "borrow": (P+"fn main()->Int32{let p=Pair{left:42,right:1} let q=&p print((*q).left) return 0}",1),
    "mixed": ("record Mixed { x:Int32,s:Text } fn main()->Int32{let m=Mixed{x:42,s:\"z\"} print(m.x) return 0}",1),
    "mutable": (P+"fn main()->Int32{var p=Pair{left:40,right:2} p.left=p.left+p.right print(p.left) return 0}",1),
}

def main():
    front, cc, rt, verify = sys.argv[1:5]
    header = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp); exe=d/("app.exe" if os.name=="nt" else "app")
        for name,(source,boxed) in CASES.items():
            src=d/"input.lf"; src.write_bytes(source.encode())
            for mode,ext in [("--emit-llvm",".ll"),("--emit-c",".c")]:
                target=d/("out"+ext)
                r=subprocess.run([front,src,mode,"--locations"],capture_output=True,timeout=60)
                if name=="defer" and ext==".c":
                    assert r.returncode==1 and b"does not support DeferStmt" in r.stdout
                    continue
                if boxed == -1:
                    assert r.returncode==1 and b"line=" in r.stdout and b"duplicate binding p" in r.stdout, (name,r.stdout[:256])
                    continue
                assert r.returncode==0,(name,r.stdout[:256],r.stderr[:256])
                target.write_bytes(r.stdout)
                if ext==".ll" and len(sys.argv)>5:
                    target.unlink()
                    subprocess.run([sys.argv[5],src,"emit-llvm","-o",target],check=True,timeout=60)
                    assert target.read_bytes().splitlines()==r.stdout.splitlines(), name
                if ext==".ll":
                    # The private runtime itself calls lf_group, not lf_record.
                    # Closure capture environments can create additional records.
                    n=r.stdout.count(b"call ptr @lf_record(i32 2)")
                    assert (n>=boxed if boxed else n==0), (name,n)
                    if name=="widths": assert b"call ptr @lf_record(i32 6)" not in r.stdout
                    subprocess.run([verify,target],check=True,timeout=60)
                for opt in ["-O0","-O3"]:
                    args=[rt] if ext==".ll" else ["-I"+str(header)]
                    subprocess.run([cc,opt,"-w","-pthread",target,*args,"-o",exe],check=True,timeout=60)
                    assert subprocess.check_output([exe],timeout=30).splitlines()==[b"42"],name
            print("pass",name,flush=True)
if __name__=="__main__":
    main()
