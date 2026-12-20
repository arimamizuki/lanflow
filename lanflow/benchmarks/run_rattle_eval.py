r"""Run from the repo root with D:\anaconda\python.exe (Windows)."""

import hashlib, json, os, platform, shutil, statistics, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lanflow.compiler import check_source, build_native_source
from lanflow.ssa_backend import emit_c11_from_ssa
from lanflow.audit import audit_source
from benchmarks.run_benchmarks import _large_soa_source, W7_PIPELINE_SOURCE

PY = Path(r"D:\anaconda\python.exe")
GCC = Path(r"D:\c++\bin\gcc.exe")
CLI = [PY, "-m", "lanflow.cli"]
BOOT = ROOT / "bootstrap/lanflow_front.lf"
os.environ.update(
    PATH=str(GCC.parent) + os.pathsep + os.environ["PATH"],
    PYTHONHASHSEED="0",
    PYTHONUTF8="1",
    LC_ALL="C",
)


def run(*args, allowed=(0,)):
    r = subprocess.run(
        args,
        cwd=ROOT,
        capture_output=True,
        encoding="utf8",
        errors="replace",
        timeout=300,
    )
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
    return (time.perf_counter_ns() - start) / 1e6, value


def stats(times):
    # Nearest-rank p95 is the maximum for 7 or 9 samples.
    return dict(
        median_ms=statistics.median(times),
        min_ms=min(times),
        p95_ms=max(times),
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
            passes = 128 if trial < 15000 else 32
            meta.update(python_trial_128_ms=trial, passes=passes, records=100000)
            if passes != 128:
                py, c, lf = [s.replace("128", "32") for s in (py, c, lf)]
                write(base / "main.py", py)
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
        require(not cr.returncode or "-Werror=" in reason, cr)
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


def main():
    require(
        PY.samefile(sys.executable) and GCC.samefile(shutil.which("gcc")),
        sys.executable,
    )
    files = [
        Path(__file__).resolve(),
        ROOT / "benchmarks/run_benchmarks.py",
        BOOT,
        *sorted((ROOT / "lanflow").rglob("*.py")),
    ]
    report = dict(
        python=sys.version,
        python_path=str(PY),
        gcc=run(GCC, "--version").stdout.splitlines()[0],
        gcc_path=str(GCC),
        platform=platform.platform(),
        cpu=platform.processor(),
        sha256={p.relative_to(ROOT).as_posix(): digest(p) for p in files},
        protocol="perf_counter_ns wall time in ms. One discarded warmup per series. Nearest-rank p95. Full process time including startup and stdout capture except host audit_source. Cache pairs use fresh directories and identical source. Ratios are baseline median / implementation median. Hand-authored contract probes, not sampled AI incidence.",
    )
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        report["experiment1"] = defects(tmp)
        print(report["experiment1"]["totals"], flush=True)
        report["experiment2"] = latency(tmp)
        report["experiment3"] = speed(tmp)
    out = Path(__file__).with_name("rattle_eval_results.json")
    write(out, json.dumps(report, indent=2, allow_nan=False) + "\n")
    require(json.loads(out.read_text(encoding="utf8")) == report, out)
    print(out)


if __name__ == "__main__":
    main()
