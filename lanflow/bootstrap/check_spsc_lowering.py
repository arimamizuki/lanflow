"""Verify which graph edges obtain an SPSC channel, using the real IR emitter."""
import argparse
import pathlib
import subprocess
import tempfile

PIPE = """stage source(q: Channel<TYPE>) capacity 2 effects {concurrency} {
    SEND
}
stage sink(q: Channel<TYPE>) capacity CAP effects {concurrency} {
    RECV
}
pipeline relay { source -> sink }
fn main() -> Int32 effects {concurrency} { relay() return 0 }
"""
def cases():
    def ex(send="send(q,1) close(q)", recv="let got = recv(q)", ty="Int32", cap="2"):
        return PIPE.replace("SEND",send).replace("RECV",recv).replace("TYPE",ty).replace("CAP",cap)
    yield "basic",ex(),1,0
    yield "zero",ex(cap="0"),-1,0
    yield "text",ex(send='send(q,"a")',ty="Text"),0,1
    yield "alias",ex(send="let alias = q send(alias,1)"),0,1
    yield "helper","fn put(x: Channel<Int32>) -> Unit effects {concurrency} { send(x,1) }\n"+ex(send="put(q)"),0,1
    yield "spawn",ex(send="spawn { send(q,1) }"),0,1
    yield "async",ex(send="let task = async { send(q,1) return 0 } let unused = await task"),0,1
    yield "defer",ex(send="defer { send(q,1) }"),0,1
    yield "loop",ex(send="for i in 0..8 { if i > 0 { send(q,i) } } close(q)"),1,0
    yield "opposite",ex(send="let other = recv(q)"),0,1
    yield "consumer_close",ex(recv="close(q)"),0,1
    yield "select",ex(recv="select { case x = recv(q) => { return } default => { return } }"),0,1
    yield "cancel",ex(recv="let t = cancel_token() let v = recv_cancel(q,t)"),0,1
    # Unrelated effects do not gain access to this particular port.
    yield "unrelated_spawn",ex(send="spawn { let t = 1 } send(q,1)"),1,0
    yield "unrelated_async",ex(send="let job = async { return 7 } let n = await job send(q,n)"),1,0
    yield "unrelated_defer",ex(send="defer { let x = 7 } send(q,1)"),1,0
    yield "unrelated_select",ex(send="let other: Channel<Int32> = channel(1) select { case x = recv(other) => { return } default => {} } send(q,1)"),1,1
    yield "try_sync",ex(send="try { send(q,1) } catch e { return }"),1,0
    # Name-based proof is deliberately conservative across shadowing and
    # storage; even an alias created outside a spawned subtree fails.
    yield "shadow_in_task",ex(send="spawn { let q = 5 } send(q,1)"),-2,0
    yield "captured_alias",ex(send="let alias = q spawn { send(alias,1) }"),0,1
    yield "closure_capture",ex(send="let f = fn() -> Int32 { send(q,1) return 1 } let n = f()"),0,1
    yield "hidden_record","record Box { port: Channel<Int32> }\n"+ex(send="let b = Box { port: q } spawn { send(b.port,1) }"),0,1
    yield "select_alias",ex(recv="let a = q select { case x = recv(a) => { return } default => { return } }"),0,1
    yield "fanout", """stage source(safe: Channel<Int32>, other: Channel<Int32>) capacity 1 effects {concurrency} {
        send(safe,1) let a = other send(a,2)
    }
    stage a(q: Channel<Int32>) capacity 1 effects {concurrency} { let x = recv(q) }
    stage b(q: Channel<Int32>) capacity 2 effects {concurrency} { let x = recv(q) }
    pipeline tee { source -> a
                   source -> b }
    fn main() -> Int32 effects {concurrency} { tee() return 0 }""",1,1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler",required=True,type=pathlib.Path)
    front=p.parse_args().compiler.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        for name,src,special,ordinary in cases():
            lf=pathlib.Path(tmp)/"fixture.lf"
            lf.write_bytes(src.encode())
            run=subprocess.run([front,lf,"--emit-llvm"],capture_output=True,timeout=30)
            ir=run.stdout.decode()
            diagnostic = {-1:'capacity must be positive', -2:'duplicate binding q'}.get(special)
            if diagnostic and run.returncode and diagnostic in ir:
                print(name,'rejected before lowering')
                continue
            if run.returncode:
                raise RuntimeError(f"{name}: {ir[:300]} {run.stderr[:300]}")
            found=tuple(ir.count("call ptr @"+sym+"(") for sym in ("lf_channel_spsc_i32","lf_channel"))
            if found!=(special,ordinary):
                raise AssertionError(f"{name}: {found} != {(special,ordinary)}")
            print(name,found)
if __name__=="__main__":
    main()
