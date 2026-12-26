"""Reproducible shape-first casting, with a separate row for each identity."""
import sys,csv,argparse,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import Base,actor,HOME,shape,pose_values,rgb
import numpy as np
from head import make
from tiny import reduce

def keys(table):
    with Path(table).open(encoding='utf-8-sig') as fp:return [d['id'] for d in csv.DictReader(fp)]

def sample(rng,index,female,age,style,beard):
    def r(a,b):return round(float(rng.uniform(a,b)),4)
    def pick(colors):return str(rng.choice(colors.split()))
    def tint(c):
        values=np.clip(np.round(255*rgb(c))+rng.integers(-6,7,3),8,246)
        return bytes(values.astype('uint8')).hex().upper()
    hair=tint(pick('231917 35211A 472D1F 36211B 5D3928 201A16 271D1B'))
    from swatches import SWATCHES
    tone=SWATCHES[int(rng.choice([0,1,2,3,4,5,6,7,9,11,15,19,21,36,37,50,66,81]))]
    return dict(id=('W' if female else 'M')+str(index+1).zfill(2),sex=int(female),age=age,
        seed=int(rng.integers(10000,99999999)),skin=tone,hair=style,dark=hair,
        beard=beard,beard_color=tint(hair),iris=pick('39251D 704222 594022 593724 543425 473D2A 392A1A'),
        build=r(-.54,.49),bone=r(.18,.89),wave=r(.60,.98) if style==0 else r(.19,.63),
        wide=r(.914,1.058) if female else r(.911,1.093),bridge=r(.866,1.144),
        chin=r(.877,1.135),lip=r(.84,1.23),spacing=r(.903,1.108),tilt=r(-.077,.092),
        wing=r(-1.95,2.06),mouth=r(-2.2,2.95),height=r(-.041,.049),
        hairline=r(54,62) if female else r(47,65),temple=r(.5,4.5) if female else r(.72,7.),
        roundness=r(.15,.86),link=r(.29,.97),cheekline=r(-3.,4.),radix=r(1.,7.3),
        hump=r(-3.05,5.2),break_y=r(-22,-10),drop=r(-3.1,4.6),tip_z=r(-3.85,3.08),
        malar=r(-4.2,3.87),gonion=r(-4.4,2.6) if female else r(-6.4,5.2),slant=r(-9.,5.3),
        orbit=r(-.8,3.73),jut=r(-3.8,5.1),neck=r(.78,.918) if female else r(.9,1.056),
        brow=r(.62,.86) if female else r(.76,1.25),skew=r(-.93,.93),vault=r(-7.7,9.2),
        occiput=r(-8.5,10.),ear=r(.85,1.13),chin_pad=r(-1.1,2.),rest_lid=r(.28,1.2),
        wrinkles=r(.72,1.29),forehead_w=r(-4.4,4.4),chin_w=r(-3.3,3.8),
        ear_out=r(-3.,4.),vault_w=r(-3.,4.),nasion=r(-3.,3.),ramus=r(-4.,4.),
        face_depth=r(-4.7,4.7),rim_height=r(-3.8,3.4),temple_set=r(-3.,3.),ear_height=r(-4.,4.))

def numeric(row):
    d=row.copy()
    d['hair']=('curl','straight','thin','bald','coil','wreath','under','shoulder')[d['hair']]
    d['beard']=('none','short','regular','long','salt')[d['beard']]
    d['sex']=('M','F')[d['sex']]
    for k in ('skin','dark','iris','beard_color'):d[k]=rgb(d[k])
    return d

def signature(b,d,with_measures=False,with_bounds=False):
    # Actual deformed 3D landmarks, sampled across the face and head. No
    # distance bonus for clothing, a different name, hair, pigment or seed.
    if not hasattr(b,'feature_ids'):
        pts=[(0,62,10),(0,99,-76),(0,-6,-169),(0,6,26),(0,-21,38),(0,-39,46),
             (12,-40,29),(30,1,16),(40,16,19),(54,-20,6),(46,-46,12),
             (21,-68,23),(0,-75,35),(2,-103,31),(38,-88,9),(52,-70,-31),(77,-15,-60)]
        b.feature_ids=[b.ix[np.argmin(np.linalg.norm(b.canonical-[s*x,y,z],axis=1))] for x,y,z in pts for s in ((-1,1) if x else (1,))]
    v,c=shape(b,d,pose_values('quiet'))
    sig=np.concatenate([v[b.feature_ids],c])
    if not with_measures:return sig
    lengths=[float(np.linalg.norm(v[l]-v[r])) for l,r in
             ((27247,20596),(26478,19822),(20914,27565),(21993,22187))]
    from landmarks import sizes,points,stats,REFS
    measurements=sizes(points(b,v,d))
    worst=max(abs(measurements[key]-stats(d['sex'],key)[0])/stats(d['sex'],key)[1] for key in REFS)
    values=np.array([*lengths,float(np.linalg.norm(c[0]-c[1]))])
    return (sig,values,worst) if with_bounds else (sig,values)

def plausible(metrics,female):
    # See SOURCES.md. Approximate landmark proxies in GNM, never population labels.
    mean=np.array([31.83,32.40,45.86,58.84] if female else [33.16,35.46,48.73,61.65])
    sd=np.array([4.17,2.04,3.56,4.03] if female else [3.,2.48,3.91,3.85])
    return np.max(abs(metrics[:4]-mean)/sd)<=2.45 and 54.<=metrics[4]<=71.5

def front_separation(sig,others):
    # Front projection at eye level. Weight pairs equally, remove common translation.
    def project(points):
        pts=points[...,3:,:2]
        return pts-pts.mean(axis=-2,keepdims=True)
    return np.sqrt(np.mean(np.sum((project(others)-project(sig))**2,axis=-1),axis=1))


def generate(b,file,seed,avoid=(),men=16,women=8,minimum=3.6):
    rng=np.random.default_rng(seed)
    bank=[(k,signature(b,actor(k,tab))) for tab in [HOME/'cast.csv',*avoid] for k in keys(tab)]
    rows=[];stats=[]
    for female,count in ((False,men),(True,women)):
        for j in range(count):
            age=([20,35,50,70,26,43,58,64] if female else [20,35,50,70,24,41,55,64,28,37,49,74,25,44,58,67])[j%(8 if female else 16)]
            hair=int(rng.choice([4,5])) if female else int(rng.choice([0,1,1,0] if age<46 else [0,1,2,3]))
            if women==8 and female:hair=4+(j%2 if j<4 else 1-j%2)
            beard=0 if female else int(rng.choice([0,1,2] if age<26 else [1,2,3,4]))
            if men==16 and not female:
                hair=[0,1,3,2,1,0,1,0,0,1,0,2,1,3,2,1][j]
                beard=[0,2,4,3,1,3,1,2,2,0,4,1,0,2,3,4][j]
            best_set=None;eligible=0
            previous=np.stack([other for _,other in bank])
            for attempt in range(1,1001):
                row=sample(rng,j,female,age,hair,beard)
                if any(name==row['id'] for name,_ in bank):row['id']='P'+str(seed)+'_'+row['id']
                sig,dim,worst=signature(b,numeric(row),True,with_bounds=True)
                if worst>1.97 or not plausible(dim,female):continue
                diff=previous-sig
                distance=np.sqrt(np.mean(np.sum(diff**2,axis=2),axis=1))
                best=int(distance.argmin())
                front=float(front_separation(sig,previous).min())
                if distance[best]<minimum or front<2.41:continue
                eligible+=1
                score=front+.37*distance[best]
                if best_set is None or score>best_set[0]:
                    best_set=score,row,sig,best,distance,front,dim
                if eligible>=7:break
            if best_set is None:raise ValueError('No distinct face found. Try a different seed.')
            _,row,sig,best,distance,front,dim=best_set
            from swatches import SWATCHES
            if men==16 and women==8:
                # 18 outdoor roles, 6 lighter complexions. Only rotate whole measured samples.
                ring=[5,1,3,21,0,6,1,7,4,11,2,5,6,0,15,4,2,25,3,6,1,20,19,7]
                exposure=[0.85,0.72,0.94,0.35,0.82,0.94,0.89,0.93,0.86,0.33,0.69,0.82,0.85,0.93,0.31,0.7,0.67,0.25,0.78,0.7,0.94,0.32,0.36,0.74]
                jx=(len(rows)+int(seed)-5172)%len(ring)
                row['skin']=SWATCHES[ring[jx]]
                row['sun']=exposure[jx]
            else:row['sun']=round(.42+.53*((row['seed']%97)/96.),3)
            print(row['id'],attempt,round(front,2),flush=True)
            if any(name==row['id'] for name,_ in bank):raise ValueError('identifier collision')
            rows.append(row)
            stats.append([row['id'],attempt,bank[best][0],round(distance[best],4),round(front,4),*np.round(dim,3)])
            bank.append((row['id'],sig))
    with file.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with file.with_suffix('.distances.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['id','candidates','nearest_prior','rms_mm','min_front_mm','inner_eye','alar','lip_span','pinna','eye_centres']);w.writerows(stats)
    print(len(rows),'accepted,',sum(q[1]-1 for q in stats),'resampled, minimum mm',min(q[3] for q in stats),flush=True)

def export(b,table,root,cast,level):
    root.mkdir(parents=True,exist_ok=True)
    selected=cast.split(',') if cast else keys(table)
    if len(set(selected))!=len(selected):raise ValueError('duplicate ids')
    with (root/'cost.csv').open('w',encoding='utf8',newline='') as fp:
        wr=csv.writer(fp);wr.writerow(['id','level','triangles','build_s','write_s','bytes'])
        for k in selected:
            if not k.replace('_','').replace('-','').isalnum():raise ValueError('invalid id')
            dest=root/k;dest.mkdir(exist_ok=True)
            t=time.perf_counter()
            d=actor(k,table)
            obj=make(b,d,far=level!='near')
            if level=='tiny':obj=reduce(b,obj,d)
            save=time.perf_counter()
            f=dest/(level+'.npz')
            np.savez_compressed(f,**obj)
            end=time.perf_counter()
            wr.writerow([k,level,int(obj['triangles']),round(save-t,5),round(end-save,5),f.stat().st_size]);fp.flush()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('table',type=Path)
    p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    p.add_argument('--seed',type=int,help='draw a new table instead of reading one')
    p.add_argument('--avoid',action='append',default=[],type=Path)
    p.add_argument('--minimum',type=float,default=3.6)
    p.add_argument('--men',type=int,default=16);p.add_argument('--women',type=int,default=8)
    p.add_argument('--out',type=Path);p.add_argument('--cast')
    p.add_argument('--level',choices=['near','far','tiny'],default='far')
    args=p.parse_args()
    b=Base(args.gnm)
    if args.seed is not None:
        if args.table.exists():raise FileExistsError(args.table)
        generate(b,args.table,args.seed,args.avoid,args.men,args.women,args.minimum)
    if args.out:export(b,args.table,args.out,args.cast,args.level)
