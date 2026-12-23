"""Fit on training only. Report leave-family-out decision regret and admission.
No product fixture is accepted by this script. Units: nanoseconds.
"""
import csv,json,sys,statistics,collections,math
from calibration_v1 import corpus
med=statistics.median
def read(path, split):
    expected={(f,n,c,m,tuple(ks)) for f,n,c,m,ks in corpus(split)}
    groups=collections.defaultdict(dict); checksums={}
    with open(path,newline="") as fh:
        for r in csv.DictReader(fh):
            key=tuple(int(r[k]) for k in ("family","n","cap","m"))+(tuple(map(int,r["work"].split("/"))),)
            rep,s,p,checksum=map(int,(r["rep"],r["serial_ns"],r["parallel_ns"],r["sum"]))
            if key not in expected or rep not in range(1,5) or rep in groups[key] or min(s,p)<=0:
                raise ValueError(f"unexpected {split} timing: {key} rep {rep}")
            if checksums.setdefault(key,checksum)!=checksum:raise ValueError("nonrepeatable checksum")
            groups[key][rep]=(s,p)
    if set(groups)!=expected or any(len(rows)!=4 for rows in groups.values()):
        raise ValueError(f"incomplete {split} corpus")
    return [(key,med(x[0] for x in a.values()),med(x[1] for x in a.values())) for key,a in groups.items()]
def fit(train):
    launch=med(p/n for (f,n,c,m,k),s,p in train if not m)
    cost=[med(max(0,p/nedges-launch*n/nedges)/m for (f,n,cap,m,k),s,p in train
              for nedges in [n-1] if m and not any(k) and cap==c) for c in [1,5,17]]
    al=med(s/(m*sum(k)*4) for (f,n,c,m,k),s,p in train if f==0 and m and min(k)>=384)
    by=max(0,med(s/(m*sum(k))-5*al for (f,n,c,m,k),s,p in train if f==1 and m and min(k)>=384))
    return dict(start=launch,edge=cost,alu=al,byte=by)
def predict(t,key):
    f,n,cap,m,ks=key
    aa=[4,5,5,3][f]
    b=[k*(aa*t['alu']+(t['byte'] if f==1 else 0)) for k in ks]
    lo=sum(b)*m
    hi=max(b)*m+sum(b)+n*t['start']+(n-1)*m*t['edge'][0 if cap==1 else 1 if cap<=8 else 2]
    return lo>1.35*hi
if __name__=="__main__":
    t=fit(read(sys.argv[1],'train')); print(json.dumps(t))
    if len(sys.argv)>2:
        wins=0;bad=0;regs=[];serial_regs=[]
        for shape,s,p in sorted(read(sys.argv[2],'held')):
            parallel=predict(t,shape); chosen=p if parallel else s
            wins+=parallel and p*1.25<s;bad+=parallel and p>1.25*s
            regs.append(chosen/min(s,p));serial_regs.append(s/min(s,p))
            print(shape,"%.3f %.3f"%(s/1e6,p/1e6),"P" if parallel else "S","regret %.3f"%regs[-1])
        geo=lambda v:math.exp(sum(map(math.log,v))/len(v))
        print("threshold BEFORE deployment:",wins,"clear beneficial parallel choices,",bad,"harmful ones; candidate geomean regret",geo(regs),"always-serial",geo(serial_regs))
        print("admit",bool(wins and not bad and geo(regs)<=1.2*geo(serial_regs)))
