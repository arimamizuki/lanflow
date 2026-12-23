"""Inspect closed-plan source work envelopes without running a program.

Integers are arbitrary precision; null upper means unknown, not zero.
Use the compiler's unoptimized IR, not an LLVM linked or stripped artifact.
"""
import argparse
import json
import re
from pathlib import Path

NAMES=("operators","byte_at_queries","byte_length_queries")
MAX=2**31-1
SHAPE=re.compile(r"^@lf_v2_workshape1_(\d+) = private constant \[3 x i32\] \[i32 (\d+),i32 (\d+),i32 (\d+)\]$")
TABLE=re.compile(r"^@lf_v2_work1_(\d+)_(\d+) = private constant \[(\d+) x \[4 x i32\]\] \[(.*)\]$")
TUPLE=re.compile(r"\[4 x i32\] \[i32 (\d+),i32 (-?\d+),i32 (\d+),i32 (-?\d+)\]")
def read_tables(ir):
    shapes={};tables={}
    for line in ir.splitlines():
        shape=SHAPE.fullmatch(line);tab=TABLE.fullmatch(line)
        if shape:
            graph,stages,captures,extent=map(int,shape.groups())
            if graph in shapes or not 2<=stages<=64 or not 1<=captures<=64 or extent!=0:raise ValueError("invalid shape")
            shapes[graph]=(stages,captures,extent)
        elif tab:
            graph,stage,num=map(int,tab.groups()[:3]);raw=tab[4]
            tuples=list(TUPLE.finditer(raw))
            if len(tuples)!=num or ", ".join(t[0] for t in tuples)!=raw or (graph,stage) in tables:raise ValueError("invalid coefficient table")
            tables[graph,stage]=[tuple(map(int,t.groups())) for t in tuples]
        elif line.startswith(("@lf_v2_work1_","@lf_v2_workshape1_")):raise ValueError("malformed work metadata")
    if not shapes or set(tables)!={(g,s) for g,(n,_,_) in shapes.items() for s in range(n)}:raise ValueError("missing graph or stage")
    for (g,_),rows in tables.items():
        nc=shapes[g][1];seen=set()
        for metric,col,lo,hi in rows:
            if not (0<=metric<len(NAMES) and -1<=col<nc and 0<=lo<=MAX and
                    (lo<=hi<=MAX or (hi==-1 and col==-1)) and (metric,col) not in seen):raise ValueError("bad range or duplicate row")
            seen.add((metric,col))
        if any((m,-1) not in seen for m in range(len(NAMES))):raise ValueError("missing constant row")
    return shapes,tables

def evaluate(ir,captures,graph=None):
    shapes,tables=read_tables(ir)
    if graph is None:
        if len(shapes)!=1:raise ValueError("select --graph for a multi-graph module")
        graph=next(iter(shapes))
    if graph not in shapes:raise ValueError("unknown graph")
    stages,nc,extent=shapes[graph]
    if len(captures)!=nc or any(type(v)!=int or not -MAX-1<=v<=MAX for v in captures):raise ValueError("expected signed Int32 captures in stage ABI order")
    items=max(0,captures[extent]);result=[]
    for ordinal in range(stages):
        bounds=[[0,0] for _ in NAMES]
        for m,j,lo,hi in tables[graph,ordinal]:
            weight=1 if j==-1 else max(0,captures[j])
            bounds[m][0]+=weight*lo
            if hi==-1:bounds[m][1]=None
            elif bounds[m][1] is not None:bounds[m][1]+=weight*hi
        total=[[lo*items,None if hi is None and items else (hi or 0)*items] for lo,hi in bounds]
        result.append({"ordinal":ordinal,"per_item":dict(zip(NAMES,bounds)),"whole_stage":dict(zip(NAMES,total))})
    return {"schema":1,"unit":"source evaluations, not machine cycles","graph":graph,"items":items,"stages":result}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("ir",type=Path);p.add_argument("--graph",type=int);p.add_argument("--scalars",nargs="+",type=int,required=True);a=p.parse_args()
    try:print(json.dumps(evaluate(a.ir.read_text(encoding="utf8"),a.scalars,a.graph),indent=2))
    except ValueError as e:p.error(str(e))

