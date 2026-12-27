"""Draw the same standing shot in two checkouts. Save only RGB plates for v1."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import actors
from seventh.art import Studio, draw
from seventh.players import actor, pose, JOBS, HEIGHTS
from seventh.studio import Take, panels
from seventh.vestments import garments


def standing(role, source=None):
    action, index = ('rise',79) if role == 'bishop' else ('stand',0)
    if source is None:
        # Standing poses never use temporal damping. Only the last pose of
        # the bishop's rising motion needs a full v1 simulation.
        if action == 'rise':
            from seventh.run import simulations
            playback, layers = simulations(role,action,168)
            m = playback[index]
            parts = {k:(v[index]/m.scale,q,t) for k,(v,q,t) in layers.items()}
        else:
            m = pose(actor(role,168),action,index)
            parts = garments(m)
    else:
        take = Take(source,role,action,168)
        m = pose(take.w,action,index)
        parts = {k:(v[index]/m.scale,q,t) for k,(v,q,t) in take.parts.items()}
    # No chair in either standing illustration. Match physical scale.
    scene = Studio(m.w).scene(m,parts,[])
    scene[0][:] *= m.scale
    return scene


def view(scene, angle):
    return draw(scene,angle,(0,.872,0),1.98,958,1440,tilt=.068)


def caption(im,label):
    face=ImageFont.truetype('DejaVuSans.ttf',36)
    ImageDraw.Draw(im).text((36,32),label,font=face,fill='#fff6e4')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path)
    p.add_argument('--gnm',type=Path,required=True)
    p.add_argument('--source',type=Path,help='Saved v2 takes. Omit to build v1 plates.')
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    actors.GNM_DIR=args.gnm
    args.baseline.mkdir(parents=True,exist_ok=True)
    if args.source:
        if not args.output:
            p.error('v2 needs --output')
        args.output.mkdir(parents=True,exist_ok=True)
    grey=[]
    for role in JOBS:
        scene=standing(role,args.source)
        for angle,label in [(0,'front'),(180,'back')]:
            stem=role+'-'+label
            old=args.baseline/(stem+'.png')
            frame=view(scene,angle)
            if args.source:
                with Image.open(old) as v1:
                    caption(v1,'v1')
                    caption(frame,'v2')
                    panels([v1,frame],4).save(args.output/(stem+'.jpg'),quality=93,subsampling=0)
            else:
                frame.save(old)
        if args.source:
            scene[1][:]=.265
            grey.append(draw(scene,180,(0,.872,0),1.98,634,1200,tilt=.068))
        print(role,flush=True)
    if args.source:
        panels(grey).save(args.output/'grey.jpg',quality=94,subsampling=0)
        for h in HEIGHTS:
            m,scene=Take(args.source,'bishop','sit',h).frame(0)
            scene[0][:]*=m.scale
            views=[draw(scene,a,(0,.738,-.25),1.83,814,1250,tilt=.12) for a in (0,90,180)]
            panels(views).save(args.output/f'chair-{h}.jpg',quality=94,subsampling=0)


if __name__=='__main__':
    main()
