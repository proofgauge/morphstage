"""Ten independent local GNM study bodies. Only numeric presets are distributed."""
from pathlib import Path
import sys,csv,math,argparse
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors as ac
from actors import rx,ry,rz,soft,unit,SIDES
from poses import swivel,neutral,blend_arm
from actions import limb,hand,leg,pose

def actor(row):
    female=row['gender']>.5
    w=ac.make_actor('turn' if female else 'worker')
    vals={k:row[k] for k in ('weight','muscle','gender','ribcage_width','hip','age','shoulder')}
    if female:vals.update(chest_volume=.60,bust_size=.78,waist_hip_ratio=.28)
    edit=ac.apply_morphs(w.a,vals)
    mask=(w.labels<=9)|((w.labels>=32)&(w.labels<=33))|np.isin(w.labels,(56,57,60,61))
    w.rest[mask]=edit[mask]
    origin=w.rest[w.labels==5].mean(0)
    size=np.array([row['head_w'],row['head_h'],row['head_d']])
    w.rest+=(w.rest-origin)*(size-1)*soft(1.422,1.54,w.rest[:,1,None])
    return w

def motion(row,kind):
    if kind=='lead':
        from startup import lead_in
        b,s=motion(row,'raised')
        return lead_in(ac.Playback(),b,s,.9),s
    w=actor(row)
    base,rot=neutral(w)
    for side,j,arm in SIDES:
        swivel(base,rot,arm+1,arm+24,rz(side*.106))
        if row['gender']>.5:
            swivel(base,rot,arm+2,arm+24,rz(-side*.139)@rx(-.118))
    tilt=row['stoop']
    if tilt:
        swivel(base,rot,1,56,rx(-.21*tilt))
        swivel(base,rot,2,56,rx(.39*tilt))
        swivel(base,rot,3,56,rx(.82*tilt))
        for _,_,arm in SIDES:
            swivel(base,rot,arm+1,arm+24,rx(-tilt))
        swivel(base,rot,4,8,rx(row['forward']))
        swivel(base,rot,5,8,rx(-.71*tilt-row['forward']))
    skin=w.skin(base,rot)
    if row['gender']>.5:
        a,g=base.copy(),rot.copy()
        swivel(a,g,4,8,ry(row['yaw'])@rx(row['bow']))
        skin=w.skin(a,g)
    scale=row['height']/np.ptp(skin[:,1])
    frames=[]
    for i in range({'stand':1,'clasp':49,'breeze':72,'raised':1}[kind]):
        p,r=base.copy(),rot.copy()
        yaw,bow=row['yaw'],row['bow']
        if kind=='breeze':
            # Shift the pelvis and counterbalance the upper body. Feet remain anchored.
            t=i/71
            load=math.sin(2*math.pi*t)
            delta=np.array([.034*load,-.005*load**2,.003*load])
            p[:56]+=delta
            for side,j,arm in SIDES:
                p[j]+=delta
                leg(w,p,r,j,base[j+2],0.)
            swivel(p,r,1,56,rz(.043*load))
            yaw+=.142*math.sin(2*math.pi*t-.45)
            bow+=.052*(1.-math.cos(math.tau*t))
        if kind=='clasp':
            h=soft(.025,.43,min(i,48-i)/48)
            for side,j,arm in SIDES:
                shoulder=p[arm+1]
                tip=p[1]+np.array([side*.094,.125+side*.00936,.322-side*.007])
                blend_arm(p,r,arm+1,(side*.47,-1.,.585),soft(0.,.76,h))
                blend_arm(p,r,arm+2,(-side*.12,.18,1.),soft(0.,.72,h))
                current=p[arm+3]
                meet=soft(.42,1.,h)
                limb(w,p,r,arm+1,current*(1.-meet)+tip*meet,unit(p[arm+2]-shoulder-.5*(current-shoulder))*(1-meet)+meet*np.array([side*1.40,-.82,.18]))
                r[arm+3]=rz(-side*1.44*meet)@rx(-1.31*soft(.0,.63,h)*(1.-meet)-.12*h)@rot[arm+3]
                r[arm+3]=rx((.84 if side<0 else -2.3031853)*meet)@r[arm+3]
                hand(w,p,r,arm,.81-.52*h)
        elif kind=='raised':
            p,r=pose(w,base,rot,skin,'lift',.493)
        else:ac.curve_fingers(w,p,r)
        swivel(p,r,4,8,ry(yaw)@rx(bow))
        b=w.skin(p,r)
        b[:,1]-=b[:,1].min()-.0009
        frames.append(b*scale)
    return np.array(frames,dtype=np.float32),float(scale)

def preset(k):
    with Path(__file__).with_name('cast.csv').open('r',encoding='utf-8-sig') as f:
        return {a:float(b) for a,b in next(r for r in csv.DictReader(f) if int(r['id'])==k).items()}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('subject',type=int)
    p.add_argument('motion',choices=['stand','clasp','breeze','raised','lead'])
    p.add_argument('dest',type=Path)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    opts=p.parse_args()
    ac.GNM_DIR=opts.gnm
    b,scale=motion(preset(opts.subject),opts.motion)
    with opts.dest.open('xb') as f:np.savez_compressed(f,body=b,fps=24,scale=scale)
    print('scale',scale,'frames',len(b))
