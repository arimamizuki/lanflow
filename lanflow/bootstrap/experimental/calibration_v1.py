"""Fixed train/holdout by kernel family. Do not tune coefficients on holdout.
Usage: python calibration_v1.py <compiled calibration_v1> <output.csv> train|held
"""
import csv,random,subprocess as sp,sys
from pathlib import Path
def corpus(split):
    if split=="train":
        for n in (2,3,5):
            yield 0,n,17,0,[0]*n
            for cap in (1,5,17):yield 0,n,cap,2400,[0]*n
        for n in (2,3,4):
            for fam in (0,1):
                for k in (32,384,1536):
                    yield fam,n,17,1300,[k]*n
            yield 0,n,5,1900,[17]*(n-1)+[1800]
    else:
        for fam in (2,3):
            for n,cap,m,ks in [(2,3,400,[300]*2),(3,23,2400,[1700]*3),
                                (4,9,1900,[900]*4),(5,2,450,[60,1200,35,40,20]),
                                (3,1,800,[1400]*3),(4,11,72,[17,91,33,12])]:
                yield fam,n,cap,m,ks
def main():
    prog,out,split=sys.argv[1:]
    assert split in ("train","held")
    cases=list(corpus(split));random.Random(6379).shuffle(cases)
    with Path(out).open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["family","n","cap","m","work","rep","serial_ns","parallel_ns","sum"])
        for fam,n,cap,m,ks in cases:
            rows=sp.check_output([prog,*map(str,[fam,n,cap,m,*ks,*([0]*(5-n))])],timeout=40,text=True)
            for row in csv.reader(rows.splitlines()):w.writerow([fam,n,cap,m,"/".join(map(str,ks)),*row])
            f.flush()
if __name__=="__main__":main()
