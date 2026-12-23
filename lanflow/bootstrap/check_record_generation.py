"""Check adjacent record-generation reuse against frozen LLVM at O0/O3."""
import argparse
import json
from pathlib import Path
import tempfile
from check_map_scratch import EXE, HERE, STATS, run
HEADER='record R { a:Int32, b:Int32, c:Int32, text:Text }\n'
INIT='R{a:1,b:2,c:3,text:"original"}'
# Each entry also checks the actual number of in-place writes in the IR.
CASES=[
("chain",2,"""extern "C" fn arena_bytes()->Int32
fn edit(v:R,k:Int32)->R{ var t=v t.a=k t.b=t.a+1 t.c=t.b+1 return t }
fn main()->Int32{var s=INIT let original=s let before=arena_bytes() for i in 0..1000 {s=edit(s,i)}
 let delta=arena_bytes()-before print(s.c) print(original.a) print(delta) return 0}""",[1001,1]),
("intervening-alias",0,"""fn main()->Int32{var t=INIT t.a=11 let snap=t t.a=17 print(snap.a) print(t.a) return 0}""",[11,17]),
("passed-whole-record",0,"""fn preserve(x:R,dict:Map<Int32,R>)->Int32{var d=dict d[0]=x return 7}
fn main()->Int32{ var t=INIT var d:Map<Int32,R> =Map{}
 t.a=42 t.a=preserve(t,d)+2 print(d[0].a) print(t.a) return 0}""",[42,9]),
("member-snapshot",0,"""fn id(x:Text)->Text{return x}
fn main()->Int32{var t=INIT t.text="saved" let snap=id(t.text) t.text="new" print(snap=="saved") print(t.text=="new") return 0}""",[1,1]),
("alias-through-closure",0,"""fn pin(x:R)->Fn<Int32>{return fn()->Int32{return x.a}}
fn main()->Int32{var t=INIT t.a=30 let cached=pin(t) t.a=40 print(cached()) print(t.a) return 0}""",[30,40]),
("addressed-owner",0,"""fn sample(v:&R)->Int32{return v.a}
fn main()->Int32{var t=INIT t.a=12 t.b=13 print(sample(&t)) print(t.b) return 0}""",[12,13]),
("join",0,"""fn main()->Int32{var t=INIT if len(program_args())==0{t.a=21} t.b=22 print(t.a+t.b) return 0}""",[43]),
("outer-copy",1,"""fn main()->Int32{var t=INIT let old=t t.text="s" t.a=19 print(old.text=="original") print(old.a) print(t.a) return 0}""",[1,1,19]),
("field-pointer-in-rhs",0,"""fn choose(x:Text)->Int32{if x=="changed" {return 19} return 0}
fn main()->Int32{var t=INIT t.text="changed" t.a=choose(t.text) print(t.a) return 0}""",[19]),
("error",1,"""fn main()->Int32{var t=INIT let m=Map{1:2} t.a=5 t.b=m[7] print(t.b) return 0}""",[]),
]
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--kit",required=True,type=Path);ap.add_argument("--reference",required=True,type=Path)
    a=ap.parse_args();kits=[a.kit.resolve(),a.reference.resolve()];cc=(kits[0]/"clang-path.txt").read_text().strip()
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);probe=d/"arena.c";probe.write_text(STATS);rt=d/"rt.o"
        run(cc,"-O2","-std=c11","-pthread","-I",HERE,"-c",probe,"-o",rt)
        for base,kit in enumerate(kits):
            for name,marks,src,expected in CASES:
                f=d/"main.lf";f.write_text(HEADER+src.replace("INIT",INIT));ir=d/"app.ll"
                run(kit/("lanflow-native"+EXE),f,"emit-llvm","--locations","-o",ir)
                run(kit/("verify-ssa"+EXE),ir)
                text=ir.read_text(); hits=text.count("; private generation")
                assert hits==(0 if base else marks),(name,hits,marks)
                for opt in ["-O0","-O3"]:
                    exe=d/("test"+EXE);run(cc,opt,"-Wno-override-module","-pthread",ir,rt,"-o",exe)
                    p=run(exe,ok=False)
                    got=[int(x) if x not in (b"true",b"false") else int(x==b"true") for x in p.stdout.splitlines()]
                    if name=="chain":
                        delta=got.pop(); assert delta==(240000 if base else 80000),(name,base,opt,delta)
                        results.append(dict(compiler="baseline" if base else "candidate",opt=opt,arena_bytes=delta))
                    assert got==expected and p.returncode==(70 if name=="error" else 0),(name,opt,got,expected,p)
                    assert (b"missing key" in p.stderr) if name=="error" else not p.stderr
            print("passed",len(CASES),"cases x O0/O3", "baseline" if base else "candidate",flush=True)
    print(json.dumps(results,indent=2))
if __name__=="__main__":main()
