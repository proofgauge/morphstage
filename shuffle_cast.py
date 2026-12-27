"""Prepare a blind viewing locally. The image reader never gets the key."""
import argparse,csv,secrets,shutil
from pathlib import Path
def jobs(a):
    a.study.mkdir(parents=True,exist_ok=True)
    for name,keys,root in [('training',[f'M{i:02}' for i in range(1,17)]+[f'W{i:02}' for i in range(1,9)],a.old_crowd),
                           ('cast',list("ABCDEFGLJNHK"),a.kit)]:
        with (a.study/(name+'.job')).open('x',encoding='utf8',newline='') as f:
            w=csv.writer(f)
            for k in keys:
                bare=a.old_bare if name=='training' else a.bare
                w.writerow([k,root/k/'near.npz',bare/k,0,a.light,.239,244,304,11,'centred',2])
def mix(a):
    ids=list("ABCDEFGLJNHK");secrets.SystemRandom().shuffle(ids)
    a.output.mkdir(parents=True,exist_ok=False)
    with a.key.open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['number','id','role'])
        for i,k in enumerate(ids,1):
            shutil.copyfile(a.input/(k+'.png'),a.output/('%02d.png'%i))
            w.writerow([i,k,'F' if k in 'GLJNHK' else 'M'])
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(required=True)
    p=sub.add_parser('jobs');p.set_defaults(run=jobs)
    for n in ('kit','bare','old_crowd','old_bare','study'):p.add_argument(n,type=Path)
    p.add_argument('--light',choices=['morning','sky'],default='morning')
    p=sub.add_parser('mix');p.set_defaults(run=mix)
    for n in ('input','output','key'):p.add_argument(n,type=Path)
    args=parser.parse_args()
    args.run(args)
