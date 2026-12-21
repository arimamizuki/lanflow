"""Replay the LanFlow project workloads in a new directory. No Rattle scores."""

import argparse, hashlib, json, os, platform, random, shutil, statistics, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lanflow.compiler import check_source, build_native_source
from lanflow.ssa_backend import emit_c11_from_ssa
from lanflow.audit import audit_source
from benchmarks.run_benchmarks import _large_soa_source, W7_PIPELINE_SOURCE
from benchmarks.bounded_run import bounded

PY = Path(sys.executable)
GCC = None
LOG = None
CLI = [PY, "-m", "lanflow.cli"]
BOOT = ROOT / "bootstrap/lanflow_front.lf"
EXE = ".exe" if os.name=="nt" else ""


def record(row):
    if LOG is not None:
        with LOG.open("a",encoding="utf8") as f:
            f.write(json.dumps(row,allow_nan=False)+"\n")


def run(*args, allowed=(0,), cwd=ROOT, timeout=300):
    row = dict(command=list(map(str,args)),cwd=str(cwd))
    start = time.perf_counter_ns()
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, encoding="utf8",
                           errors="replace", timeout=timeout)
        r.elapsed_ns = time.perf_counter_ns()-start
        row.update(status=r.returncode,stdout=r.stdout,stderr=r.stderr,elapsed_ns=r.elapsed_ns)
    except (OSError,subprocess.TimeoutExpired) as e:
        row.update(status="timeout" if isinstance(e,subprocess.TimeoutExpired) else "error",
                   reason=str(e),elapsed_ns=time.perf_counter_ns()-start)
        raise
    finally:
        record(row)
    if r.returncode not in allowed:
        raise RuntimeError(args, r.returncode, r.stdout[:800], r.stderr[:1200])
    return r


def write(path, s):
    path.write_text(s, encoding="utf8")
    return path


def require(cond, detail):
    if not cond:
        raise ValueError(detail)


def elapsed(fn):
    start = time.perf_counter_ns()
    value = fn()
    return getattr(value,"elapsed_ns",time.perf_counter_ns()-start) / 1e6, value


def stats(times):
    return dict(
        median_ms=statistics.median(times),
        min_ms=min(times),
        max_ms=max(times),
        samples_ms=times,
    )


HEAD = """#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
"""
SORT_PY = """def sort(a,l,h):
    if l>=h: return
    i,j=l,h
    p=a[(l+h)//2]
    while i<=j:
        while a[i]<p: i+=1
        while a[j]>p: j-=1
        if i<=j:
            a[i],a[j]=a[j],a[i]
            i+=1
            j-=1
    sort(a,l,j)
    sort(a,i,h)
a=[0]*200000
x=17
for i in range(len(a)):
    x=(x*1665+1013903)&1048575
    a[i]=x
sort(a,0,199999)
s=0
for i,v in enumerate(a):
    s=(s+v*(1+(i&255)))&1073741823
print(s)"""
SORT_C = (
    HEAD
    + """void sort(int32_t *a,int l,int h){
 if(l>=h)return;
 int i=l,j=h,p=a[(l+h)/2];
 while(i<=j){
   while(a[i]<p)i++;
   while(a[j]>p)j--;
   if(i<=j){int t=a[i];a[i]=a[j];a[j]=t;i++;j--;}
 }
 sort(a,l,j);sort(a,i,h);
}
int main(void){
 static int32_t a[200000];
 int x=17,s=0;
 for(int i=0;i<200000;i++)a[i]=x=(x*1665+1013903)&1048575;
 sort(a,0,199999);
 for(int i=0;i<200000;i++)s=(s+a[i]*(1+(i&255)))&1073741823;
 printf("%d\\n",s);
}"""
)
SORT_LF = """fn sort(a: &mut Array<Int32>, l: Int32, h: Int32) -> Unit {
 if l >= h { return }
 var i=l
 var j=h
 let p=a[(l+h)/2]
 while i<=j {
    while a[i]<p { i=i+1 }
    while a[j]>p { j=j-1 }
    if i<=j {
        let t=a[i]
        a[i]=a[j]
        a[j]=t
        i=i+1
        j=j-1
    }
 }
 sort(a,l,j)
 sort(a,i,h)
}
fn main() -> Int32 {
 var a: Array<Int32> = [ZEROS]
 var x=17
 for i in 0..200000 {
    x=(x*1665+1013903)&1048575
    a[i]=x
 }
 sort(&mut a,0,199999)
 var s=0
 for i in 0..200000 { s=(s+a[i]*(1+(i&255)))&1073741823 }
 print(s)
 return 0
}""".replace(
    "ZEROS", "0," * 199999 + "0"
)

SCAN_PY = """def scan():
    rows=[tuple([i%16+j for j in range(14)]+[i%16,i%8]) for i in range(100000)]
    total=0
    for r in range(128):
        mask=r&15
        for row in rows:
            total+=(row[14]^mask)+row[15]
    return total
print(scan())"""
SCAN_C = (
    HEAD
    + """typedef struct { int32_t FIELDS; } Row;
int main(void){
 Row *rows=malloc(100000*sizeof(Row));
 if(!rows)return 1;
 for(int i=0;i<100000;i++)rows[i]=(Row){VALUES};
 int total=0;
 for(int r=0;r<128;r++){
   int mask=r&15;
   for(int i=0;i<100000;i++)total+=(rows[i].f14^mask)+rows[i].f15;
 }
 printf("%d\\n",total);
 free(rows);
}""".replace(
        "FIELDS", ",".join(f"f{i}" for i in range(16))
    ).replace(
        "VALUES", ",".join(f"i%16+{j}" for j in range(14)) + ",i%16,i%8"
    )
)

# Generate the same eight offsets for all three kernels.
NEIGHBORS = " + ".join(
    f"a[{y}+{x}]"
    for y in ("u", "b", "d")
    for x in ("l", "x", "r")
    if (y, x) != ("b", "x")
)
LIFE_PY = """def step(a,out):
    for y in range(64):
        b=y*64
        u=(b+4032)&4095
        d=(b+64)&4095
        for x in range(64):
            l=(x+63)&63
            r=(x+1)&63
            n=SUM
            out[b+x]=1 if n==3 or (n==2 and a[b+x]) else 0
a=[0]*4096
z=[0]*4096
seed=17
for i in range(4096):
    seed=(seed*1665+1013903)&1048575
    a[i]=seed>>19
for _ in range(100):
    step(a,z)
    step(z,a)
print(sum(v*(i+1) for i,v in enumerate(a)))""".replace(
    "SUM", NEIGHBORS
)
LIFE_C = (
    HEAD
    + """void step(const int32_t *a,int32_t *out){
 for(int y=0;y<64;y++){
    int b=y*64,u=(b+4032)&4095,d=(b+64)&4095;
    for(int x=0;x<64;x++){
        int l=(x+63)&63,r=(x+1)&63,n=SUM;
        out[b+x]=n==3||(n==2&&a[b+x]);
    }
 }
}
int main(void){
 int32_t a[4096],z[4096];
 int seed=17,s=0;
 for(int i=0;i<4096;i++){
    seed=(seed*1665+1013903)&1048575;
    a[i]=seed>>19;
 }
 for(int i=0;i<100;i++){step(a,z);step(z,a);}
 for(int i=0;i<4096;i++)s+=a[i]*(i+1);
 printf("%d\\n",s);
}""".replace(
        "SUM", NEIGHBORS
    )
)
LIFE_LF = """fn step(a: &Array<Int32>, out: &mut Array<Int32>) -> Unit {
 for y in 0..64 {
    let b=y*64
    let u=(b+4032)&4095
    let d=(b+64)&4095
    for x in 0..64 {
        let l=(x+63)&63
        let r=(x+1)&63
        let n=SUM
        if n==3 || (n==2 && a[b+x]==1) { out[b+x]=1 } else { out[b+x]=0 }
    }
 }
}
fn main() -> Int32 {
 var a: Array<Int32> = [ZEROS]
 var z: Array<Int32> = [ZEROS]
 var seed=17
 for i in 0..4096 {
    seed=(seed*1665+1013903)&1048575
    a[i]=seed>>19
 }
 for i in 0..100 {
    step(&a,&mut z)
    step(&z,&mut a)
 }
 var s=0
 for i in 0..4096 { s=s+a[i]*(i+1) }
 print(s)
 return 0
}""".replace(
    "SUM", NEIGHBORS
).replace(
    "ZEROS", "0," * 4095 + "0"
)


def speed(tmp):
    results = {}
    for name, py, c, lf in [
        ("game_of_life_64x64x200", LIFE_PY, LIFE_C, LIFE_LF),
        ("soa_hot_scan_100k", SCAN_PY, SCAN_C, _large_soa_source()),
        ("quicksort_200k", SORT_PY, SORT_C, SORT_LF),
    ]:
        print(name, flush=True)
        base = tmp / name
        base.mkdir()
        cmds = {"python": [PY, write(base / "main.py", py)]}
        meta = {}
        if py == SCAN_PY:
            trial, r = elapsed(lambda: run(*cmds["python"]))
            require(int(r.stdout) == 140800000, r)
            passes = 128
            meta.update(python_trial_128_ms=trial, passes=passes, records=100000)
            for mode in (True, False):
                code = emit_c11_from_ssa(check_source(lf), optimize=3, auto_soa=mode)
                require(("_soa_block_" in code) == mode, "layout mismatch")
                key = "lanflow_ssa_" + ("soa" if mode else "aos")
                meta[key + "_soa_block"] = mode
                cmds[key] = [compile_c(base / key, code)]
        else:
            cmds["lanflow_ssa"] = [
                build_native_source(lf, base / "lf.exe", via_ssa=True, release=True)
            ]
        cmds["c11_o3"] = [compile_c(base / "c11", c)]
        times = {k: [] for k in cmds}
        checksum = None
        for turn in range(8):
            keys = list(cmds)
            for key in keys[turn % len(keys) :] + keys[: turn % len(keys)]:
                ms, r = elapsed(lambda: run(*cmds[key]))
                v = int(r.stdout)
                if checksum is None:
                    checksum = v
                require(v == checksum, (name, key, v, checksum))
                if turn:
                    times[key].append(ms)
        entries = {k: stats(v) for k, v in times.items()}
        for row in entries.values():
            row.update(
                checksum=checksum,
                vs_python=entries["python"]["median_ms"] / row["median_ms"],
                vs_c11=entries["c11_o3"]["median_ms"] / row["median_ms"],
            )
        results[name] = dict(**meta, checksum=checksum, implementations=entries)
    return results


def compile_c(base, source):
    exe = base.with_suffix(".exe")
    run(
        GCC,
        "-std=c11",
        "-O3",
        "-DNDEBUG",
        write(base.with_suffix(".c"), source),
        "-o",
        exe,
    )
    return exe


ENUM = "enum Status { Ok, Retry, Fatal }\nfn classify(s: Status) -> Int32 { match s { "
CE = "enum Status { Ok, Retry, Fatal }; int classify(enum Status s){"
PE = "from enum import Enum\nclass Status(Enum): Ok=0; Retry=1; Fatal=2\ndef classify(s):\n match s:\n"
PURE = "fn score(x: Int32) -> Int32 effects {cpu} { "
WRITE = 'let cap=file_cap() write_file(cap,"log.txt","score")'
CW = 'FILE *f=fopen("log.txt","w"); if(f){fputs("score",f);fclose(f);}'
THREAD = "#include <windows.h>\n"
MAIN = "fn main() -> Int32 effects {concurrency} { "
PIPE = """stage a(inp: Channel<Int32>, out: Channel<Int32>) capacity 2 effects {} { return }
stage b(inp: Channel<Int32>, out: Channel<Int32>) capacity 2 effects {} { return }
pipeline flow { a -> b %s }"""
CASES = [
    (
        "exhaustiveness",
        "missing_enum_arm",
        "Fatal omitted from status handling",
        PE + "  case Status.Ok: return 1\n  case Status.Retry: return 0\n return -1",
        CE + "switch(s){case Ok:return 1;case Retry:return 0;}return -1;}",
        ENUM + "Status.Ok => { return 1 } Status.Retry => { return 0 } } return -1 }",
    ),
    (
        "exhaustiveness",
        "duplicate_unreachable_arm",
        "Catch-all shadows Fatal",
        PE + "  case _: return 0\n  case Status.Fatal: return -1",
        CE + "if(1)return 0;else if(s==Fatal)return -1;return 0;}",
        ENUM + "_ => { return 0 } Status.Fatal => { return -1 } } return 0 }",
    ),
    (
        "hidden_effects",
        "sneaky_file_write",
        "Scorer writes a log",
        "def score(x):\n open('log.txt','w').write('score')\n return x",
        "int score(int x){" + CW + "return x;}",
        PURE + WRITE + " return x }",
    ),
    (
        "hidden_effects",
        "sneaky_ffi_exec",
        "Scorer queries OS state",
        "import os\ndef score(x): os.getcwd(); return x",
        'int score(int x){getenv("PATH");return x;}',
        "py_import os\n" + PURE + "os.getcwd() return x }",
    ),
    (
        "effect_escape",
        "async_effect_escape",
        "Background task writes a log",
        "from concurrent.futures import ThreadPoolExecutor\ndef score(x):\n ThreadPoolExecutor().submit(lambda: open('log.txt','w').write('score'))\n return x",
        THREAD
        + "DWORD WINAPI log_task(void *p){(void)p;"
        + CW
        + "return 0;} int score(int x){CreateThread(NULL,0,log_task,NULL,0,NULL);return x;}",
        PURE + "let task=async { " + WRITE + " } return x }",
    ),
    (
        "effect_escape",
        "transitive_effect_smuggle",
        "Unannotated helper prints the score",
        "def log_score(x): print(x)\ndef score(x): log_score(x); return x",
        'void log_score(int x){printf("%d",x);} int score(int x){log_score(x);return x;}',
        "fn log_score(x: Int32) -> Unit { print(x) }\n"
        + PURE
        + "log_score(x) return x }",
    ),
    (
        "memory_safety",
        "return_local_ref",
        "Escaping local pointer or released view",
        "def get():\n local=bytearray(1)\n with memoryview(local) as view: return view",
        "int *get(void){int local=1;return &local;}",
        "fn get() -> &Int32 { var local=1 return &local }",
    ),
    (
        "memory_safety",
        "mut_alias_conflict",
        "Write through second alias before reading first",
        "def update():\n x=[1]; a=b=x; a[0]=2; b[0]=3; return a[0]",
        "int update(void){int x=1,*a=&x,*b=&x;*a=2;*b=3;return *a;}",
        "fn update() -> Int32 { var x=1 let a=&mut x let b=&mut x if true { *a=2 } if true { *b=3 } return *a }",
    ),
    (
        "concurrency_ownership",
        "spawn_mut_capture",
        "Worker and parent mutate shared counter",
        "from threading import Thread\ndef work():\n x=[0]\n def inc(): x[0]+=1\n t=Thread(target=inc); t.start(); x[0]+=1; t.join()",
        THREAD
        + "DWORD WINAPI inc(void *p){++*(int*)p;return 0;} void work(void){int x=0;HANDLE t=CreateThread(NULL,0,inc,&x,0,NULL);x++;WaitForSingleObject(t,INFINITE);CloseHandle(t);}",
        MAIN + "var x=0 spawn { x=x+1 } x=x+1 return x }",
    ),
    (
        "concurrency_ownership",
        "use_after_send_move",
        "Sender reads transferred buffer",
        "from queue import Queue\ndef work():\n q=Queue(1); a=[1,2]; q.put(a); return a[0]",
        "typedef struct {int *slot;} Channel; void send(Channel *q,int *a){q->slot=a;} int work(Channel *q){int *a=malloc(2*sizeof(int));if(!a)return -1;a[0]=1;a[1]=2;send(q,a);return a[0];}",
        MAIN
        + "let q: Channel<Array<Int32>> = channel(1) let a: Array<Int32> = [1,2] send(q,a) return a[0] }",
    ),
    (
        "pipeline_topology",
        "pipeline_hidden_cycle",
        "Two stages form undeclared feedback loop",
        "capacity={'a':2,'b':2}\nedges=[('a','b'),('b','a')]",
        "int capacity[]={2,2};int edges[][2]={{0,1},{1,0}};",
        PIPE % "b -> a",
    ),
    (
        "pipeline_topology",
        "pipeline_zero_capacity",
        "First stage has zero capacity",
        "capacity={'a':0,'b':2}\nedges=[('a','b')]",
        "int capacity[]={0,2};int edges[][2]={{0,1}};",
        (PIPE % "").replace("capacity 2", "capacity 0", 1),
    ),
]


def source(lf):
    return lf if "fn main(" in lf else lf + "\nfn main() -> Int32 { return 0 }"


def defects(tmp):
    rows = []
    for cat, key, desc, py, c, lf in CASES:
        if os.name != "nt" and key == "async_effect_escape":
            c = ('#include <pthread.h>\nvoid *log_task(void *p){(void)p;' + CW
                 + 'return NULL;} int score(int x){pthread_t t;pthread_create(&t,NULL,log_task,NULL);return x;}')
        if os.name != "nt" and key == "spawn_mut_capture":
            c = ('#include <pthread.h>\nvoid *inc(void *p){++*(int*)p;return NULL;}'
                 ' void work(void){int x=0;pthread_t t;pthread_create(&t,NULL,inc,&x);x++;pthread_join(t,NULL);}')
        p = tmp / key
        pr = run(
            PY, "-m", "py_compile", write(p.with_suffix(".py"), py), allowed=(0, 1)
        )
        require(
            not pr.returncode
            or "wildcard makes remaining patterns unreachable" in pr.stderr,
            pr,
        )
        src = write(p.with_suffix(".c"), HEAD + c)
        obj = p.with_suffix(".o")
        run(GCC, "-std=c11", "-O2", "-c", src, "-o", obj)
        cr = run(
            GCC,
            "-std=c11",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Wswitch",
            "-Wreturn-local-addr",
            "-Werror",
            "-c",
            src,
            "-o",
            obj,
            allowed=(0, 1),
        )
        reason = next(
            (
                line.split("error: ", 1)[1]
                for line in cr.stderr.splitlines()
                if "error: " in line
            ),
            "",
        )
        require(not cr.returncode or "-Werror=" in reason or "[-Werror,-W" in reason, cr)
        args = [write(p.with_suffix(".lf"), source(lf)), "--strict-effects", "--json"]
        check = run(*CLI, "check", *args, allowed=(0, 1))
        audit = run(*CLI, "audit", *args, allowed=(0, 1))
        ds = json.loads(check.stdout)["diagnostics"]
        verdict = json.loads(audit.stdout)["verdict"]
        codes = list(dict.fromkeys(d["code"] for d in ds))
        caught = check.returncode == 1 and bool(ds)
        hints = bool(ds) and all(d["hint"] for d in ds)
        require(
            caught
            and hints
            and audit.returncode == 1
            and verdict == "FAIL"
            and not any(code.startswith("LF-E0") for code in codes),
            (key, ds),
        )
        rows.append(
            dict(
                id=key,
                category=cat,
                description=desc,
                python_caught=bool(pr.returncode),
                python_reason=(
                    pr.stderr.strip().splitlines()[-1] if pr.returncode else ""
                ),
                c11_caught=bool(cr.returncode),
                c11_reason=reason,
                lanflow_caught=caught,
                lanflow_codes=codes,
                lanflow_has_hint=hints,
                lanflow_exit=check.returncode,
                audit_verdict=verdict,
                diagnostics=[
                    {
                        k: d[k]
                        for k in (
                            "code",
                            "category",
                            "hint",
                            "message",
                            "line",
                            "column",
                        )
                    }
                    for d in ds
                ],
            )
        )
    totals = {}
    for lang in ("python", "c11", "lanflow"):
        n = sum(row[lang + "_caught"] for row in rows)
        totals[lang] = dict(caught=n, total=len(rows), percent=100 * n / len(rows))
    return dict(cases=rows, totals=totals)


SMALL = """record Point {
    x: Int32,
    y: Int32
}
enum Direction { East, North, West, South }

fn distance(p: Point) -> Int32 effects {cpu} {
    return p.x*p.x + p.y*p.y
}

fn price(d: Direction) -> Int32 effects {cpu} {
    match d {
        Direction.East => { return 1 }
        Direction.North => { return 2 }
        Direction.West => { return 3 }
        Direction.South => { return 4 }
    }
    return 0
}

fn travel(n: Int32) -> Int32 effects {cpu} {
    var p = Point { x: 3, y: 4 }
    let a = &mut p.x
    let b = &mut p.y
    for i in 0..n {
        if i % 2 == 0 {
            *a = *a + price(Direction.East)
        } else {
            *b = *b + price(Direction.North)
        }
    }
    return distance(p)
}

fn main() -> Int32 effects {cpu} {
    var best = 0
    for i in 0..12 {
        let cost = travel(i)
        if cost > best {
            best = cost
        }
    }
    return best % 127
}
"""


def medium():
    # Tabulate a family of polynomial hashes over the same route costs.
    funcs = []
    calls = []
    for i, m in enumerate((3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)):
        funcs.append(
            f"""fn hash{i}(n: Int32) -> Int32 effects {{cpu}} {{
    var costs = Map{{0: 0}}
    var h = {i}
    for j in 0..n {{
        costs[j] = travel(j)
    }}
    for k in 0..n {{
        h = (h * {m} + costs[k]) % 65521
    }}
    return h
}}
"""
        )
        calls.append(f"    total = total + hash{i}(16)")
    return (
        SMALL.split("fn main")[0]
        + "\n".join(funcs)
        + """
fn main() -> Int32 effects {cpu} {
    var total = 0
"""
        + "\n".join(calls)
        + "\n    return total % 127\n}\n"
    )


def concurrent():
    stages = []
    names = ["gen", "xform"]
    for j in range(8):
        names.append(f"filter{j}")
        stages.append(
            f"""stage filter{j}(input: Channel<Int32>, output: Channel<Int32>) capacity 32 effects {{concurrency}} {{
    for i in 0..10000 {{
        let v: Int32 = recv(input)
        if v % {j+2} == 0 {{
            send(output, v / {j+2})
        }} else {{
            send(output, v + {j+1})
        }}
    }}
    close(output)
    return
}}
"""
        )
    names.append("sink")
    edges = "\n    ".join(a + " -> " + b for a, b in zip(names, names[1:]))
    return (
        W7_PIPELINE_SOURCE.replace(
            "capacity 64 {", "capacity 64 effects {concurrency} {"
        )
        .replace("pipeline StreamPipe", "\n".join(stages) + "pipeline StreamPipe")
        .replace("gen -> xform\n    xform -> sink", edges)
        .replace(
            "Int32 {\n    let total",
            "Int32 effects {concurrency, io} {\n    let cap: FileCap = file_cap()\n    let total",
        )
        .replace(
            "print(atomic_load(total))",
            'write_file(cap, "total.txt", int_to_text(atomic_load(total)))',
        )
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cache_times(path, tmp):
    cold, warm = [], []
    for turn in range(10):
        cache = tmp / f"{path.stem}-{turn}"
        require(not cache.exists(), cache)
        args = [
            *CLI,
            path,
            "build",
            "--via-ssa",
            "--release",
            "--cache",
            "--cache-dir",
            cache,
            "-o",
        ]
        out = cache.with_suffix(".exe")
        restored = cache.with_suffix(".hit.exe")
        a, _ = elapsed(lambda: run(*args, out))
        (item,) = cache.glob("*.exe")
        stamp = item.stat().st_mtime_ns
        b, _ = elapsed(lambda: run(*args, restored))
        require(
            stamp == item.stat().st_mtime_ns == restored.stat().st_mtime_ns
            and digest(out) == digest(item) == digest(restored),
            cache,
        )
        if turn:
            cold.append(a)
            warm.append(b)
    return dict(
        cold=stats(cold),
        warm=stats(warm),
        verified_hits=9,
        speedup=statistics.median(cold) / statistics.median(warm),
    )


def latency(tmp):
    front = tmp / "front_ssa.exe"
    run(*CLI, BOOT, "build", "--via-ssa", "--release", "-o", front)
    results = {}
    for name, s in dict(
        small_sync=SMALL,
        medium_sync=medium(),
        medium_concurrent=concurrent(),
        bootstrap_front=BOOT.read_text(encoding="utf8"),
    ).items():
        print(name, flush=True)
        boot = name == "bootstrap_front"
        path = BOOT if boot else write(tmp / (name + ".lf"), s)
        row = dict(lines=len(s.splitlines()), sha256=digest(path))
        jobs = {"host": lambda: audit_source(s, strict_effects=True)}
        if name != "medium_concurrent":
            for flag in ("check", "borrow"):
                jobs["native_" + flag] = lambda flag=flag: run(
                    front, path, "--" + flag, allowed=(0, 1)
                )
        if name in ("small_sync", "medium_concurrent"):
            jobs["host_cli"] = lambda: run(
                *CLI, "audit", path, "--strict-effects", "--json"
            )
        for key, fn in jobs.items():
            times = []
            for turn in range(10):
                ms, r = elapsed(fn)
                if key == "host":
                    status = r.verdict
                    row["strict_diagnostics"] = [
                        {k: d[k] for k in ("code", "line", "message")}
                        for d in r.diagnostics
                    ]
                elif key == "host_cli":
                    status = json.loads(r.stdout)["verdict"]
                else:
                    status = r.stdout.strip()
                    require(
                        (r.returncode == 0 and status == "ok")
                        or (boot and r.returncode == 1 and status.startswith("err ")),
                        r,
                    )
                require(boot or status in ("PASS", "ok"), (name, key, status, row))
                if turn:
                    require(status == initial, status)
                    times.append(ms)
                else:
                    initial = status
                del r
            row[key] = dict(status=status, **stats(times))
        if "host_cli" in jobs:
            row["cache"] = cache_times(path, tmp)
        results[name] = row
    return results


def kernels():
    # Checksums are fixed before the replay, independent of execution order.
    return dict(life=(LIFE_PY, LIFE_C, LIFE_LF, 983886),
                scan=(SCAN_PY, SCAN_C, _large_soa_source(), 140800000),
                sort=(SORT_PY, SORT_C, SORT_LF, 310277158))


def direct_case(name, spec, base, args):
    py, c, lf, answer = spec
    base.mkdir()
    cpp = (c.replace("malloc(100000*sizeof(Row))","new Row[100000]")
           .replace("(Row){","Row{").replace("free(rows);","delete[] rows;"))
    sources = {"main.py":py, "main.c":c, "main.cpp":cpp, "main.lf":lf,
               "main.rs":(ROOT/"benchmarks"/"kernels"/(name+".rs")).read_text(encoding="utf8")}
    for path, text in sources.items():
        (base/path).write_bytes((text+"\n").encode())
    manifest = dict(workload=name, expected=answer, seed=args.seed,
                    sources={p:digest(base/p) for p in sources},
                    backend="selfhost SSA -> LLVM",results={})
    def save():
        write(base/"results.json",json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    save()
    programs={"python":[PY,base/"main.py"]}
    ir=base/"main.ll"
    system=[] if EXE else ["-pthread","-lm"]
    rustflags=["-C","link-self-contained=yes","-C","linker="+args.clang] if EXE else []
    output={k:base/(k+EXE) for k in ("c","cpp","rust","lanflow")}
    builds={
        "lanflow":[args.clang,"-O3","-Wno-override-module",ir,args.build/"llvm_runtime.o",
                   *system,"-o",output["lanflow"]],
        "c":[args.clang,"-std=c11","-O3",base/"main.c","-o",output["c"]],
        "cpp":[args.clangxx,"-std=c++17","-O3",base/"main.cpp","-o",output["cpp"]],
        "rust":[args.rustc,"--edition","2021","-C","opt-level=3",*rustflags,
                base/"main.rs","-o",output["rust"]],
    }
    for variant,cmd in builds.items():
        entry=manifest["results"][variant]={}
        try:
            if variant=="lanflow":
                emit=bounded([args.build/("lanflow-native"+EXE),base/"main.lf","emit-llvm",
                              "--verbose","-o",ir],base,args.mib,args.timeout)
                record(emit)
                entry.update(emit_status=emit["status"],emit_ns=emit["elapsed_ns"],
                             memory_limit=emit["limit_bytes"],accounting=emit["accounting"],
                             peak_job_bytes=emit.get("peak_job_bytes"))
                if emit["status"]!=0:
                    entry.update(status="timeout" if emit["status"]=="timeout" else "emit_failed",
                                 reason=emit["stderr"][-512:])
                    continue
                require("backend: selfhost SSA -> LLVM" in emit["stderr"],"unconfirmed backend")
                require(b"; LanFlow direct SSA" in ir.read_bytes(),"missing direct IR")
                entry["ir_sha256"]=digest(ir)
            compiled=run(*cmd,cwd=base,timeout=args.timeout)
            entry.update(status="compiled",compile_ns=compiled.elapsed_ns,sha256=digest(output[variant]))
            programs[variant]=[output[variant]]
        except (OSError,RuntimeError,ValueError,subprocess.TimeoutExpired) as e:
            entry.update(status="timeout" if isinstance(e,subprocess.TimeoutExpired) else "build_failed",
                         reason=str(e)[:1024])
        finally:
            save()
    manifest["results"]["python"]={"status":"ready"}
    rng=random.Random(args.seed)
    with (base/"samples.jsonl").open("x",encoding="utf8") as f:
        for turn in range(args.runs+1):
            order=list(programs)
            rng.shuffle(order)
            for key in order:
                row=dict(iteration=turn,warmup=turn==0,variant=key)
                entry=manifest["results"][key]
                try:
                    r=run(*programs[key],cwd=base,timeout=args.timeout)
                    row.update(elapsed_ns=r.elapsed_ns,stdout=r.stdout,stderr=r.stderr)
                    require(r.stdout.strip()==str(answer) and not r.stderr,"incorrect output")
                    row["status"]="pass"
                    entry["status"]="pass"
                    if turn:
                        entry.setdefault("samples_ms",[]).append(r.elapsed_ns/1e6)
                except (OSError,RuntimeError,ValueError,subprocess.TimeoutExpired) as e:
                    row.update(status="timeout" if isinstance(e,subprocess.TimeoutExpired)
                               else "wrong_output" if isinstance(e,ValueError) else "run_failed",
                               reason=str(e)[:1024])
                    entry.update(status=row["status"],reason=row["reason"])
                    del programs[key]
                f.write(json.dumps(row)+"\n")
                f.flush()
                save()
    for entry in manifest["results"].values():
        if entry["status"]=="pass" and args.runs:
            require(len(entry["samples_ms"])==args.runs,name)
            entry.update(stats(entry["samples_ms"]))
    save()
    return manifest


def tool(name):
    found=shutil.which(name)
    if not found:
        raise argparse.ArgumentTypeError("tool not found: "+name)
    # Preserve the clang++ argv[0] symlink.
    return os.path.abspath(found)


def main():
    global PY,GCC,CLI,LOG
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True,help="new result directory")
    parser.add_argument("--group",choices=["direct","defects","latency","speed"],default="direct")
    parser.add_argument("--build",type=Path,help="self-hosted tools and runtime for direct")
    parser.add_argument("--python",default=sys.executable)
    parser.add_argument("--gcc",default="gcc")
    parser.add_argument("--clang",default="clang")
    parser.add_argument("--clangxx",default="clang++")
    parser.add_argument("--rustc",default="rustc")
    parser.add_argument("--case",choices=["life","scan","sort"],action="append")
    parser.add_argument("--runs",type=int,default=7)
    parser.add_argument("--check-only",action="store_true",help="one correctness run per variant")
    parser.add_argument("--seed",type=int,default=5901)
    parser.add_argument("--timeout",type=int,default=90)
    parser.add_argument("--mib",type=int,default=3072,help="direct frontend memory limit in MiB")
    args=parser.parse_args()
    if args.output.exists():
        parser.error("output already exists, choose a fresh directory")
    if args.timeout<1 or args.mib<1 or (args.runs<5 and not args.check_only):
        parser.error("require positive limits and at least five timed runs")
    if args.group!="direct" and (args.case or args.check_only or args.runs!=7):
        parser.error("--case, --check-only and --runs are direct options")
    if args.check_only:
        args.runs=0
    try:
        PY=Path(tool(args.python))
        if os.path.normcase(str(PY))!=os.path.normcase(os.path.abspath(sys.executable)):
            return subprocess.call([PY,Path(__file__).resolve(),*sys.argv[1:],"--python",str(PY)])
        CLI=[PY,"-m","lanflow.cli"]
        if args.group=="direct":
            if not args.build:
                driver=tool("lanflow-native")
                args.build=Path(driver).parent
            args.build=args.build.resolve()
            for fname in ("lanflow-native"+EXE,"lanflow-front"+EXE,"verify-ssa"+EXE,"llvm_runtime.o"):
                if not (args.build/fname).is_file():
                    parser.error(f"missing self-hosted component {fname}")
            args.clang=tool(args.clang)
            args.clangxx=tool(args.clangxx)
            args.rustc=tool(args.rustc)
        else:
            GCC=Path(tool(args.gcc))
            os.environ["PATH"]=str(GCC.parent)+os.pathsep+os.environ["PATH"]
            if args.group in ("latency","speed") and not GCC.samefile(tool("gcc")):
                parser.error("the legacy C backend requires the selected compiler to resolve as gcc")
    except argparse.ArgumentTypeError as e:
        parser.error(str(e))
    os.environ.update(PYTHONHASHSEED="0",PYTHONUTF8="1",LC_ALL="C")
    tmp=args.output.resolve()
    tmp.mkdir(parents=True,exist_ok=False)
    LOG=tmp/"commands.jsonl"
    files = [
        Path(__file__).resolve(),
        ROOT / "benchmarks/run_benchmarks.py",
        BOOT,
        *sorted((ROOT / "lanflow").rglob("*.py")),
    ]
    report = dict(
        python=sys.version,
        python_path=str(PY),
        tools={str(t):run(t,"--version").stdout.splitlines()[0] for t in
               ([GCC] if GCC else [args.clang,args.clangxx,args.rustc])},
        group=args.group,
        argv=sys.argv,
        platform=platform.platform(),
        cpu=platform.processor(),
        sha256={p.relative_to(ROOT).as_posix(): digest(p) for p in files},
        protocol="Development replay. Full process wall time includes startup and captured output. Direct excludes compilation and discards one warmup. Historical host audit is in-process. No percentiles for short series.",
    )
    out=tmp/"report.json"
    report["status"]="started"
    write(out,json.dumps(report,indent=2)+"\n")
    ok=True
    try:
        if args.group=="direct":
            report["phase"]="correctness" if args.check_only else "development timings"
            report["build"]={p:digest(args.build/p) for p in
                             ("lanflow-native"+EXE,"lanflow-front"+EXE,"verify-ssa"+EXE,"llvm_runtime.o")}
            report["direct"]={}
            for name,spec in kernels().items():
                if args.case and name not in args.case:
                    continue
                result=direct_case(name,spec,tmp/name,args)
                report["direct"][name]=result
                statuses={k:v["status"] for k,v in result["results"].items()}
                print(name,statuses,flush=True)
                ok &= all(v=="pass" for v in statuses.values())
        else:
            group,fn={"defects":("experiment1",defects),"latency":("experiment2",latency),
                      "speed":("experiment3",speed)}[args.group]
            report[group]=fn(tmp)
        report["status"]="pass" if ok else "failed"
    except Exception as e:
        report.update(status="error",reason=str(e)[:1500])
        raise
    finally:
        write(out,json.dumps(report,indent=2,allow_nan=False)+"\n")
    require(json.loads(out.read_text(encoding="utf8")) == report, out)
    print(out)
    return int(not ok)


if __name__ == "__main__":
    raise SystemExit(main())
