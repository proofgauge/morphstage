"""Draw saved 24 fps clothing, from the very same triangles checked by run.py."""
from pathlib import Path
import argparse
import concurrent.futures as futures
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import actors
from .players import actor, pose, JOBS, HEIGHTS, FRAMES, soft
from .art import Studio, draw
from .props import furniture


class Take:
    def __init__(self,root,role,action,height,lowered=False,legacy=None):
        self.w=actor(role,height)
        self.studio=Studio(self.w)
        self.action=action
        path=root/(f'{role}-{action}-{height}'+('-lowered' if lowered else '')+'.npz')
        with np.load(legacy or path,allow_pickle=False) as archive:
            self.parts={k[:-9]:tuple(archive[k[:-9]+'_'+key] for key in ('vertices','faces','uv'))
                        for k in archive.files if k.endswith('_vertices')}
            assert int(archive['fps'])==24
            assert all(len(p[0])==(1 if legacy else FRAMES) for p in self.parts.values())

    def frame(self,index,desk=True):
        m=pose(self.w,self.action,index)
        # Geometry, stage, and camera in the same reference frame.
        parts={k:(v[index]/m.scale,q,uv) for k,(v,q,uv) in self.parts.items()}
        return m,self.studio.scene(m,parts,list(furniture(m,desk=desk)))


def panels(views,gap=3):
    w=sum(im.width for im in views)+(len(views)-1)*gap
    out=Image.new('RGB',(w,views[0].height),'#22201e')
    x=0
    for im in views:
        out.paste(im,(x,0))
        x+=im.width+gap
    return out


def camera(m, j):
    """Shared camera for drawing and the screen margin check."""
    r,a,i=m.role,m.action,m.f
    angle=(-25,42)
    if a=='stand':
        angle=(-35+61*soft(0,1,i/(FRAMES-1)),145+68*soft(0,1,i/(FRAMES-1)))
    elif a=='walk':
        angle=(-29,77)
    elif a in ('lookup','write'):
        angle=(-26,-68)
    elif a=='sit':
        angle=(16,-62)
    elif a=='receive':
        angle=(24,-42)
    elif a=='rise':
        angle=(-29,-76)
    span=1.83 if a in ('write','lookup') else 2.10 if a=='sit' else 2.14
    mid=.419 if a in ("write","lookup") else .398 if a=='sit' else .456
    # Allow room behind the actor for the trailing chlamys.
    z=m.z-(.16 if a in ('sit','rise') else .048)*m.sit
    if a=='walk' and r in ('emperor','official','soldier'):
        z-=.153
    target=(0,span*mid/m.scale,z)
    tilt=.185 if a in ('write','lookup') else .105
    return angle[j],target,span/m.scale,tilt


def film(job):
    source,out,gnm,r,a=job
    actors.GNM_DIR=gnm
    takes=[Take(source,r,a,h) for h in HEIGHTS]
    path=out/(r+'-'+a+'.mp4')
    cmd=['ffmpeg','-loglevel','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24',
         '-s','1152x720','-r','24','-i','pipe:0','-an','-c:v','libx264','-threads','1',
         '-pix_fmt','yuv420p','-crf','18','-preset','medium','-movflags','+faststart',path]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        try:
            for i in range(FRAMES):
                views=[]
                for j,take in enumerate(takes):
                    m,scene=take.frame(i)
                    angle,target,span,tilt=camera(m,j)
                    views.append(draw(scene,angle,target,span,575,720,tilt=tilt,quality=0))
                proc.stdin.write(panels(views,2).tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError(path.name)
    print(path.name,path.stat().st_size,flush=True)


def stills(source,out,legacy):
    def save(img,name):
        img.save(out/(name+'.jpg'),quality=94,subsampling=0)
    backs=[]
    for r in JOBS:
        a='rise' if r=='bishop' else 'stand'
        take=Take(source,r,a,168)
        _,scene=take.frame(79 if a=='rise' else 0,desk=False)
        if r=='bishop':
            # Use an unobscured view of the final standing frame.
            m=pose(take.w,'rise',79)
            scene=take.studio.scene(m,{k:(v[-1]/m.scale,q,uv) for k,(v,q,uv) in take.parts.items()},[])
        images=[draw(scene,angle,span=1.98,width=660,height=1024) for angle in (0,36,-90,180)]
        save(panels(images),r+'-views')
        if r!='official':
            backs.append(images[-1])
    save(panels(backs),'backs')
    _,scene=Take(source,'monk','stand',168,True).frame(0)
    save(panels([draw(scene,a,(0,1.34,0),.96,893,960,tilt=.17) for a in (-48,158)]),'monk-hood-down')
    for role,a in [('monk','write'),('bishop','sit')]:
        m,scene=Take(source,role,a,168).frame(0,desk=False)
        save(panels([draw(scene,x,(0,.586,-.149),.95,1000,1080,tilt=t)
                     for x,t in [(-15,.51),(76,.18)]]),role+'-seat')
        if role=='monk':
            save(draw(scene,-18,(-.115,.52,.117),.089,1470,900,tilt=.25),'monk-weave')
            save(draw(scene,-21,(-.025,.54,.03),.458,1536,1024,tilt=.49),'monk-knees')
            if legacy:
                _,old=Take(source,role,a,168,legacy=legacy).frame(0,desk=False)
                pair=[]
                for mesh,label in [(old,'v5'),(scene,'7c   /   v1')]:
                    im=draw(mesh,-32,(0,.54,-.131),.84,1210,1140,tilt=.38)
                    pen=ImageDraw.Draw(im)
                    face=ImageFont.truetype('DejaVuSans.ttf',33)
                    pen.text((36,32),label,font=face,fill='#fff8e7',stroke_width=1,stroke_fill='#392b23')
                    pair.append(im)
                save(panels(pair),'v5-7c')
    m,scene=Take(source,'monk','write',168).frame(19)
    save(draw(scene,-38,(0,.722,-.05),1.58,1500,1440,.186),'monk-desk')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--gnm',default=actors.GNM_DIR,type=Path)
    p.add_argument('--stills',action='store_true')
    p.add_argument('--legacy',type=Path,help='One v5 frame for the seated comparison')
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--role',choices=JOBS)
    p.add_argument('--action')
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    actors.GNM_DIR=args.gnm
    if args.stills:
        stills(args.folder,args.output,args.legacy)
    else:
        jobs=[(args.folder,args.output,args.gnm,r,a) for r,actions in JOBS.items() for a in actions
              if (not args.role or args.role==r) and (not args.action or args.action==a)]
        if not jobs:
            p.error('No such shot')
        with futures.ProcessPoolExecutor(args.jobs) as pool:
            list(pool.map(film,jobs))


if __name__=='__main__':
    main()
