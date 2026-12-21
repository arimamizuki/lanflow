"""Independent scalar binary64 implementation. Output is an exact PGM oracle."""
from math import sqrt
from pathlib import Path
import json
import os
import time


def peak_bytes():
    if os.name == "nt":
        import ctypes as c
        class Counters(c.Structure):
            _fields_ = [("cb",c.c_uint32),("faults",c.c_uint32),("peak",c.c_size_t),
                        ("rest",c.c_size_t*7)]
        counters = Counters()
        counters.cb = c.sizeof(counters)
        if not c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(-1),c.byref(counters),counters.cb):
            raise c.WinError()
        return counters.peak
    import sys
    if sys.platform.startswith("linux"):
        # Ignore a pre-exec parent high water mark inherited by getrusage.
        with open("/proc/self/status", encoding="utf8") as f:
            for line in f:
                if line.startswith("VmHWM:"):
                    return int(line.split()[1])*1024
        raise RuntimeError("Linux VmHWM unavailable")
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024


def process_stripe(nodes,start,stop):
    buf = stripe(nodes,start,stop)
    return os.getpid(),peak_bytes(),buf


def leaf(x,y,z):
    return (x-.625,y-.625,z-.625,x+.625,y+.625,z+.625,x,y,z)


def pair(a,b):
    return (min(a[0],b[0]),min(a[1],b[1]),min(a[2],b[2]),
            max(a[3],b[3]),max(a[4],b[4]),max(a[5],b[5]),0.,0.,0.)


def scene():
    a,b = leaf(-2.25,-.75,4.5),leaf(-2.25,.75,4.)
    c,d = leaf(-.75,-.75,3.75),leaf(-.75,.75,4.25)
    e,f = leaf(.75,-.75,4.25),leaf(.75,.75,3.75)
    g,h = leaf(2.25,-.75,4.),leaf(2.25,.75,4.5)
    p,q,r,s = pair(a,b),pair(c,d),pair(e,f),pair(g,h)
    left,right = pair(p,q),pair(r,s)
    return (pair(left,right),left,right,p,q,r,s,a,b,c,d,e,f,g,h)


def nearest(nodes,k,dx,dy,limit):
    x0,y0,z0,x1,y1,z1,x,y,z = nodes[k]
    ax,bx,ay,by = x0/dx,x1/dx,y0/dy,y1/dy
    enter = max(z0,max(min(ax,bx),min(ay,by)))
    leave = min(z1,min(max(ax,bx),max(ay,by)))
    if enter > leave or enter > limit:
        return limit
    if k<7:
        hit = nearest(nodes,2*k+1,dx,dy,limit)
        return nearest(nodes,2*k+2,dx,dy,hit)
    a = dx*dx+dy*dy+1.
    b = x*dx+y*dy+z
    c = x*x+y*y+z*z-.390625
    disc = b*b-a*c
    return limit if disc<0. else min(limit,(b-sqrt(disc))/a)


def advance(x):
    x ^= (x<<13)&0xffffffff
    x ^= x>>17
    return x ^ ((x<<5)&0xffffffff)


def stripe(nodes,start,stop):
    pixels = bytearray()
    for y in range(start,stop):
        for x in range(160):
            state = y*160+x+271829
            shade = 0.
            for _ in range(4):
                state = advance(state)
                u = ((state&65535)+.5)/65536.
                state = advance(state)
                v = ((state&65535)+.5)/65536.
                dx,dy = (x+u-80.)*.0105,(50.-y-v)*.0105
                t = nearest(nodes,0,dx,dy,16.)
                shade += 250.-(t-3.)*95. if t<16. else 20.+12.*dy
            pixels.append(int(shade*.25))
    return pixels


def main():
    import sys
    mode = sys.argv[1] if len(sys.argv)>1 else "0"
    if mode != "0":
        from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
        workers = int(mode[1:])
        executor = {"p":ProcessPoolExecutor,"t":ThreadPoolExecutor}[mode[0]]
    start = time.perf_counter_ns()
    nodes = scene()
    ready = time.perf_counter_ns()
    children = {}
    if mode == "0":
        buf = stripe(nodes,0,100)
    else:
        with executor(max_workers=workers) as pool:
            fn = process_stripe if mode.startswith("p") else stripe
            jobs = [pool.submit(fn,nodes,100*i//workers,100*(i+1)//workers) for i in range(workers)]
            if mode.startswith("p"):
                results = [f.result() for f in jobs]
                for pid,peak,_ in results:
                    children[pid] = max(children.get(pid,0),peak)
                buf = b"".join(chunk for _,_,chunk in results)
            else:
                buf = b"".join(f.result() for f in jobs)
    rendered = time.perf_counter_ns()
    if len(buf)!=16000 or 0 in buf:
        raise ValueError("unwritten pixel")
    writing = time.perf_counter_ns()
    Path("frame.pgm").write_bytes(b"P5\n160 100\n255\n"+buf)
    done = time.perf_counter_ns()
    print(json.dumps(dict(start_ns=start,build_ns=ready-start,render_ns=rendered-ready,
                          check_ns=writing-rendered,write_ns=done-writing,end_ns=done,
                          peak_bytes=peak_bytes(),worker_peaks=children)))


if __name__ == "__main__":
    main()
