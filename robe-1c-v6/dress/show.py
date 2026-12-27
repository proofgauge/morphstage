"""Studio renderer. Same axes, shutter, shader and lighting on both sides."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import subprocess
import argparse
import csv
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from . import ROOT
from .motions import actor,pose,CLIPS,HEIGHTS,FRAMES
from .wrap import garments
from .check import seat,Audit
from .art import Studio,draw
from .run import frame_parts,verify,save
from actors import rx,ry,soft


def furniture(m):
    if m.action not in ('sit','rise'):
        return []
    v,q,_=seat(m.chair)
    pieces=[(v,q,'86613c')]
    for side in (-1,1):
        for depth in (-.543,-.343):
            leg=(v+[0,0,.441])*[.116,1,.18]
            leg[:,1]=np.where(v[:,1]<m.chair-.02,0,m.chair-.04)
            pieces.append((leg+[side*.194,0,depth],q,'6a482c'))
    return pieces


def camera(m):
    t=m.f/(FRAMES-1)
    # angle, vertical centre, depth, span, tilt
    return dict(stand=(-32+91*soft(0,1,t),.86,0,1.905,.091),
                walk=(139-111*soft(.10,.98,t),.865,m.z,1.92,.081),
                sit=(18+25*t,.86-.18*m.sit,-.139*m.sit,1.942,.196),
                rise=(-52+24*t,.86-.18*m.sit,-.139*m.sit,1.942,.166),
                run=(122-55*t,.83,m.z+.035,1.90,.082),
                kneel=(54-24*t,.86-.21*m.kneel,-.067*m.kneel,1.932,.112),
                raise_arms=(-17+38*t,.94,.056,2.09,.079),
                adjust=(33-25*t,1.244,.134,1.22,.109))[m.action]


def frame_scene(m,studio=None):
    return (studio or Studio(m.w)).scene(m,garments(m),furniture(m))


def movie(job):
    out,action=job
    w=actor(CLIPS[action])
    studio=Studio(w)
    width,height=640,768
    path=out/(action+'.mp4')
    cmd=['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}',
         '-r','24','-i','pipe:0','-an','-c:v','libx264','-threads','1','-preset','fast',
         '-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','-n',str(path)]
    margin=1
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        try:
            for i in range(FRAMES):
                m=pose(w,action,i)
                scene=frame_scene(m,studio)
                angle,y,z,span,tilt=camera(m)
                center=(0,y,z)
                xy=((scene[0]-center)@(rx(tilt)@ry(np.deg2rad(-angle))).T)[:,:2]/span
                if action=='adjust':xy=xy[xy[:,1]>-.44]
                gap=min(width/height/2-abs(xy[:,0]).max(),.5-abs(xy[:,1]).max())
                margin=min(margin,gap)
                if gap<.008:
                    raise ValueError((action,i,gap))
                ff.stdin.write(draw(scene,angle,center,span,width,height,tilt,quality=1).tobytes())
        finally:
            ff.stdin.close()
    if ff.returncode:raise RuntimeError('encoder failed')
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams',
                                              '-of','json',str(path)]))['streams'][0]
    if (int(info['nb_read_frames']),float(info['duration']),info['avg_frame_rate'])!=(72,3.,'24/1'):
        raise ValueError('duration or frame count')
    print(path,round(margin*height,1),path.stat().st_size,flush=True)
    return dict(file=path.name,frames=72,seconds=3,fps=24,margin_px=round(margin*height,2),
                bytes=path.stat().st_size)


def strip(images,labels=None):
    width,height=images[0].size
    h=0 if labels is None else 55
    page=Image.new('RGB',(len(images)*(width+3)-3,height+h),(37,37,38))
    for i,im in enumerate(images):
        x=(width+3)*i
        page.paste(im,(x,h))
        if labels:
            ImageDraw.Draw(page).text((x+22,11),labels[i],fill='#e9ded1',
                                     font=ImageFont.truetype('DejaVuSans.ttf',23))
    return page


def views(job):
    out,role=job
    w=actor(role)
    m=pose(w,'stand',0)
    verify(frame_parts(m),Audit())
    scene=frame_scene(m)
    shots=[draw(scene,a,(0,.88,0),1.93,560,928,.047) for a in (0,90,180)]
    strip(shots).save(out/(role+'.jpg'),quality=95,subsampling=0)
    # Keep the edge shading. Only chroma is removed.
    gray=[im.convert('L').convert('RGB') for im in shots[1:]]
    strip(gray).convert('L').save(out/(role+'-grey.jpg'),quality=96)


def previous(job):
    out,work,action,frame,look,angle,y,z,span,tilt=job
    w=actor(CLIPS[action])
    m=pose(w,action,frame)
    verify(frame_parts(m),Audit())
    label='pair-'+action
    np.savez(work/(label+'-pose.npz'),body=m.body[None],chair=m.chair if action=='sit' else 0.)
    subprocess.run(['blender','-b','--factory-startup','--disable-autoexec','-t','1',
                    '--python-exit-code','1','-P',str(ROOT/'dress/previous.py'),'--',
                    str(work),label,str(look)],check=True)
    with np.load(work/(label+'-v5.npz'),allow_pickle=False) as data:
        cloth={name[:-9]:(data[name][0],data[name[:-9]+'_faces'],data[name[:-9]+'_uv'])
               for name in data.files if name.endswith('_vertices')}
    if 'robe' not in cloth:
        raise ValueError('missing previous robe')
    renders=[]
    for idx,parts in enumerate((cloth,garments(m))):
        scene=Studio(w).scene(m,parts,furniture(m))
        renders.append(draw(scene,angle,(0,y,z),span,730,960,tilt))
        if action=='sit':
            np.savez(work/f'knee{idx}.npz',robe_vertices=parts['robe'][0][None]*m.scale,
                     robe_faces=parts['robe'][1])
    strip(renders,['v5','v6']).save(out/(label+'.jpg'),quality=95,subsampling=0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--only',choices=['views','movie','pairs'])
    p.add_argument('--actions',nargs='+',choices=CLIPS)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(a.jobs) as pool:
        if a.only in (None,'views'):
            list(pool.map(views,[(a.out,k) for k in HEIGHTS]))
        if a.only in (None,'pairs'):
            work=a.out.parent/(a.out.name+'-compare')
            work.mkdir()
            jobs=[('stand',0,11,15,.875,0,1.907,.078),('sit',71,31,19,.604,-.041,1.03,.31),
                  ('walk',0,12,134,1.264,0,1.19,.083)]
            list(pool.map(previous,[(a.out,work,*x) for x in jobs]))
            from .lap import compare
            compare(work,a.out/'lap.csv')
        if a.only in (None,'movie'):
            result=list(pool.map(movie,[(a.out,k) for k in (a.actions or CLIPS)]))
            save(a.out/'movies.csv',result)


if __name__=='__main__':
    main()
