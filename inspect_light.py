"""Measure upper rim displacement, brow coverage and neutral identity locks."""
import sys,csv,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from head import actor,Base,make,HOME
from inspect_heads import visible
from pigment import regions

def run(b,folder,path,examples):
    rows=[]
    for k in 'ABCDEFGJHK':
        d=actor(k)
        with np.load(folder/k/'near.npz',allow_pickle=False) as src:neutral=dict(src)
        classic=make(b,actor(k,classic=True))
        for field in ['skin','skin_faces','root_bary','root_faces','kind','neck_index','eye']:
            if not np.array_equal(neutral[field][:len(classic[field])],classic[field]):raise ValueError((k,'rest change',field))
        p=neutral['strands']
        delta=np.ones(len(p))
        count=len(classic['strands'])
        delta[:count]=np.linalg.norm(p[:count]-classic['strands'],axis=-1).max(1)
        moved=delta>1e-6
        if np.any(moved&(neutral['kind']!=0)):raise ValueError('changed beard')
        roots=np.einsum('nij,ni->nj',b.canonical[b.f[neutral['root_faces']]],neutral['root_bary'])
        hair=neutral['kind']==0
        temporal=hair&(np.abs(roots[:,0])>34)&(roots[:,1]>-13)&(roots[:,1]<61)&(roots[:,2]>-51)
        def light(o):
            brow=o['fibre_color'][o['kind']==3]
            return float(np.mean(np.mean(brow,axis=1)>.086))
        def width(o):return np.median(o['radii'][temporal[:len(o['kind'])],0])*1000 if temporal.any() else 0.
        rgb=neutral['eye_rgb'].reshape(2,-1,88,3)
        sclera=rgb[:,13:15].mean(3)
        upper=float(sclera[:,:,17:27].mean());lower=float(sclera[:,:,61:71].mean())
        if upper>=lower:raise ValueError('upper sclera')
        left=np.flatnonzero(b.ix==20506)[0]
        right=np.argmin(np.linalg.norm(b.canonical-b.canonical[left]*[-1,1,1]-[.5,0,0],axis=1))
        def y(m):return (m['skin'][[right,left]]-m['origin'])@m['rotation'][1]*1000.
        samples={}
        for tag,h in [('level',1.604),('up',1.976),('down',1.07),('down0',1.07),('free',1.07)]:
            params=actor(k,classic=tag=='down0')
            opts={'lid_follow':0.} if tag=='free' else {}
            obj=make(b,params,target=(0,h,1.30),far=not (examples and k in 'AC'),**opts)
            samples[tag]=y(obj)
            if tag=='down':down_open=min(visible(obj))
            if examples and k in 'AC' and tag!='free':
                (examples/k).mkdir(exist_ok=True,parents=True)
                np.savez(examples/k/(tag+'.npz'),**obj)
        u=samples['up']-samples['level'];down=samples['down']-samples['level']
        if np.any(u<=0) or np.any(down>=0) or down_open<100:raise ValueError(('aperture',k,u,down,down_open))
        row=[k,len(p)-count,int(moved[:count].sum()),round(float(width(classic)),4),round(float(width(neutral)),4),round(light(classic),4),round(light(neutral),4),round(upper,4),round(lower,4)]
        row.extend(round(float(v),4) for v in (*u,*down,*(samples['down0']-samples['level']),*(samples['free']-samples['level'])))
        rows.append(row+[down_open])
        print(k,round(float(down.mean()),3),round(float(u.mean()),3),down_open,flush=True)
    with path.open('w',newline='',encoding='utf8') as fp:
        w=csv.writer(fp)
        w.writerow(['id','extra_fine_guides','adjusted_scalp_guides','previous_temple_radius_mm','temple_radius_mm','previous_light_brow_fraction','light_brow_fraction','upper_sclera_linear','lower_sclera_linear','up_right_mm','up_left_mm','down_right_mm','down_left_mm','old_down_right_mm','old_down_left_mm','uncoupled_right_mm','uncoupled_left_mm','down_min_visible_samples'])
        w.writerows(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('kit',type=Path)
    p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    p.add_argument('--out',type=Path,default=Path('lighting.csv'))
    p.add_argument('--examples',type=Path)
    a=p.parse_args()
    run(Base(a.gnm),a.kit,a.out,a.examples)
