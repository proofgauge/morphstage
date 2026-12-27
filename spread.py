"""Compare two neutral casts to the same published reference columns."""
import sys,csv,argparse,math
from pathlib import Path
from statistics import mean,stdev,pstdev
sys.path.insert(0,str(Path(__file__).resolve().parent))
from landmarks import REFS,stats

def load(path):
    with path.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    data={(r['sex'],r['id']):r for r in rows}
    if len(rows)!=36 or len(data)!=36 or sum(k[0]=='F' for k in data)!=14 or sum(k[0]=='M' for k in data)!=22:
        raise ValueError('Expected 14 female and 22 male distinct rows')
    return data

def compare(old,new,dest):
    a,b=load(old),load(new)
    if a.keys()!=b.keys():raise ValueError('Cast differs')
    report=[]
    for sex in 'FM':
        group=[i for i in b if i[0]==sex]
        for key,ref in REFS.items():
            mu,sd=stats(sex,key)
            left,right=([float(table[i][key]) for i in group] for table in (a,b))
            if not all(math.isfinite(x) for x in left+right):raise ValueError(key)
            spread=stdev(right)/sd
            pop=pstdev(right)/sd
            extreme=max(abs((x-mu)/sd) for x in right)
            over=sum(abs(x-mu)>2*sd for x in right)
            ok=.7<=spread<=1 and .7<=pop<=1 and over==0
            report.append([sex,len(group),key,ref['unit'],ref[sex+'_source'],
                *[round(x,5) for x in (mean(left),mean(right),mu,stdev(left),stdev(right),sd,spread,pop,extreme)],over,'OK' if ok else 'CHECK'])
    with dest.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f)
        w.writerow('sex n metric unit source v7_mean v8_mean reference_mean v7_sd v8_sd reference_sd sd_ratio population_ratio max_abs_z outside_2sd result'.split())
        w.writerows(report)
    print('Number of groups, sample ratio range, outside',len(report),min(r[11] for r in report),max(r[11] for r in report),sum(r[-2] for r in report))
    if any(r[-1]!='OK' for r in report):raise ValueError([r[:3] for r in report if r[-1]!='OK'])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('v7','v8','out'):ap.add_argument(k,type=Path)
    args=ap.parse_args()
    compare(args.v7,args.v8,args.out)
