"""Verify fresh descriptor copies and bounded literal-prefix expansion (no timing)."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

SUFFIX = ".exe" if os.name == "nt" else ""
HERE = Path(__file__).resolve().parent

def invoke(*args):
    return subprocess.run([str(a) for a in args], capture_output=True, timeout=90)

def good(*args):
    p = invoke(*args)
    assert p.returncode == 0, (args, p.returncode, p.stdout[-500:], p.stderr[-500:])
    return p

def make_period():
    values = [23, 17, 4] * 15  # 3,6,12,24,45: last copy is shorter.
    return ("fn main()->Int32{ let rows=[" + ",".join(map(str, values))
            + "] var hash=0 for i in 0..len(rows) { hash=hash*7+rows[i] } print(hash) return 0 }")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kit", type=Path, required=True)
    ns = ap.parse_args()
    kit = ns.kit.resolve()
    driver = kit / ("lanflow-native" + SUFFIX)
    verify = kit / ("verify-ssa" + SUFFIX)
    cc = (kit/"clang-path.txt").read_text().strip()
    h = 0
    for x in [23,17,4]*15:
        h = (h*7 + x) & 0xffffffff
    signed_hash = h if h < 2**31 else h - 2**32
    record = """record Boxed { label: Text, v: Int32 }
fn main()->Int32 { let one=Boxed{label:"x",v:17} let two=Boxed{label:"y",v:25}
var rows=[VALUES]
let saved=rows[0]
rows[0].label="new"
if rows[0].label!="new" || saved.label!="x" || rows[44].label!="x" { return 5 }
if rows[45].label!="y" {return 6}
print(saved.v+rows[45].v) return 0 }""".replace("VALUES", ",".join(["one","two"]*23))
    effects = """fn inc(p:&mut Int32)->Int32 { *p=*p+1 return *p }
fn main()->Int32 { var n=0 let rows=[VALUES]
if n!=34 || rows[0]!=1 || rows[33]!=34 { return 3 } print(42) return 0 }""".replace("VALUES", ",".join(["inc(&mut n)"]*34))
    oob = """fn at(a:Array<Text>,i:Int32)->Text { return a[i] }
fn main()->Int32 { let a=["x","y"] print(at(a,4)) return 0 }"""
    badmap = """fn main()->Int32 { let a=Map{1:"x"} let v=[a[0],a[1]] print(v[0]) return 0 }"""
    cases = [
        ("scalar-period",make_period(),True,False,0,str(signed_hash),None),
        ("descriptor-period",record,True,True,0,"42",None),
        ("effects",effects,False,False,0,"42",None),
        ("constructor-order",(HERE/"direct_constructor_slots.lf").read_text(),False,True,0,"42",None),
        ("dynamic-oob",oob,False,True,70,"","index out of range"),
        ("missing-key-before-init",badmap,False,True,70,"","missing key"),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for name,src,period,copy,rc,out,error in cases:
            f=d/(name+".lf")
            ll=d/(name+".ll")
            f.write_text(src,encoding="utf8")
            good(driver,f,"emit-llvm","--locations","-o",ll)
            good(verify,ll)
            ir=ll.read_text()
            user=ir.split("define private ")[0]
            assert ("call void @lf_repeat_items(" in user) == period, name
            assert ("call void @lf_fresh_copy(" in user) == copy, name
            if period:
                repeat=re.search(r"define private void @lf_repeat_items\([^}]+}",ir)[0]
                assert "call void @llvm.memcpy" in repeat and "@lf_field" not in repeat and "@lf_init" not in repeat
            if copy:
                helper=re.search(r"define private void @lf_fresh_copy\([^}]+}",ir)[0]
                assert "load %BV" in helper and "store %BV" in helper and "@lf_field" not in helper
            assert "icmp ult i32 %i, %len" in ir and "bad: call void @llvm.trap()" in ir
            for opt in ["-O0","-O3"]:
                exe=d/(name+SUFFIX)
                good(cc,opt,"-Wno-override-module","-pthread",ll,kit/"llvm_runtime.o","-o",exe)
                p=invoke(exe)
                assert p.returncode == rc and p.stdout.decode().strip() == out,(name,opt,p)
                assert (error in p.stderr.decode()) if error else (not p.stderr),(name,opt,p.stderr)
            print(name,"passed",flush=True)

if __name__ == "__main__":
    main()
