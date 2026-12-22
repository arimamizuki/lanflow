"""Check both the lifetime proof and fallback through real direct/C11 emitters.

python bootstrap/check_forwarded_snapshot.py FRONT CLANG MATCHING_RUNTIME [VERIFY_SSA]
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PRE = """record Item { x: Int32 }
fn first<T>(v: T, after: Int32) -> T { return v }
fn last(before: Int32, v: Item) -> Item { return v }
fn next(p: &mut Int32) -> Int32 { *p = *p+1 return *p }
fn change(a: Array<Item>) -> Int32 { var alias=a alias[0] = Item{x:99} return 2 }
"""
# Use the same operation on a private literal and on an unknown array parameter.
# The first argument changes the index of the forwarded second argument; replacing
# that element after the call must not change the already-returned value.
SECOND = ("var n=0 let v=last(next(&mut n),a[n]) a[n]=Item{x:99} "
          "if n!=1 || a[n].x!=99 {return 1} print(v.x)")
CASES = {
    # A later argument writes the same slot. A pointer to its mutable header
    # would observe 99, not 42. Both calls and their arguments must still run.
    "generic": ("let a=[Item{x:42}] let v=first(a[0],change(a)) if a[0].x != 99 {return 1} print(v.x)", 1, ""),
    "second": ("var a=[Item{x:0},Item{x:42}] "+SECOND, 0, ""),
    "second_boxed": ("return boxed([Item{x:0},Item{x:42}])", 1,
                     "fn boxed(items:Array<Item>)->Int32 {var a=items "+SECOND+" return 0}"),
    "borrow": ("let a=[Item{x:42}] let v=first(a[0],0) let ref=&v print((*ref).x)", 0, ""),
    "capture": ("let a=[Item{x:42}] let v=first(a[0],0) let f=fn()->Int32{return v.x} print(f())", 0, ""),
    "return": ("let a=[Item{x:42}] print(esc(a).x)", 0, "fn esc(a:Array<Item>)->Item {let v=first(a[0],0) return v}"),
    "container": ("let a=[Item{x:42}] let v=first(a[0],0) let other=[v] print(other[0].x)", 0, ""),
    "effectful": ("let a=[Item{x:42}] var n=0 let v=touch(a[0],&mut n) if n != 1 {return 1} print(v.x)", 0,
                  "fn touch(v:Item,p:&mut Int32)->Item { *p=*p+1 return v }"),
}
def main():
    front, cc, obj = sys.argv[1:4]
    header = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        exe = d / ("out.exe" if os.name == "nt" else "out")
        src = d / "input.lf"
        for name,(body,expected,extra) in CASES.items():
            src.write_bytes((PRE+extra+"\nfn main()->Int32{"+body+" return 0}\n").encode())
            for mode, suffix in [("--emit-llvm",".ll"), ("--emit-c",".c")]:
                code = subprocess.check_output([front,src,mode],timeout=60)
                f=d/("output"+suffix); f.write_bytes(code)
                if suffix == ".ll":
                    assert code.count(b" = alloca %BV") == expected, name
                    if name in ("second", "second_boxed"):
                        # Two checked column reads (forwarded row + postwrite field)
                        # and one checked replacement; the boxed path has no lanes.
                        checks = (code.count(b"call void @lf_soa_bounds("),
                                  code.count(b"call void @lf_soa_write_bounds("))
                        assert checks == ((2, 1) if name == "second" else (0, 0)), (name, checks)
                    if len(sys.argv)>4: subprocess.run([sys.argv[4],f],check=True,timeout=60)
                for opt in ["-O0","-O3"]:
                    args = [str(obj)] if suffix == ".ll" else ["-I"+str(header)]
                    subprocess.run([cc,"-w",opt,"-pthread",f,*args,"-o",exe],check=True,timeout=60)
                    assert subprocess.check_output([exe],timeout=20).splitlines()==[b"42"], (name,opt)
            print("pass", name,flush=True)
if __name__ == "__main__":
    main()
