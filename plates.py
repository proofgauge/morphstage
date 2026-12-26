"""Draw side-by-side takes using identical illumination, framing and dyes."""
import argparse,sys,math
from pathlib import Path
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cinema as c,actors,wardrobe
def panel(a):
    if a.dest.exists():raise FileExistsError(a.dest)
    actors.GNM_DIR=a.gnm
    faces=actors.Playback().faces
    b=wardrobe.read(a.body)[a.frame]
    d=wardrobe.style(a.sheet,a.look)
    views=a.views
    cols=len(a.cloth)*len(views)
    w=a.size
    px=max(1,int(np.ceil(w/cols)))
    mid=(float(b[:,1].max())+.012)*.5
    ht=mid*2+.139
    width=max(.87, max(np.ptp(c.xyz(b,v,0.)[:,0]) for v in views)+.13)
    if a.seat:width=max(1.24,width)
    if d['outer']:width=max(width,1.45 if a.seat else 1.18)
    if cols==2:width=max(width,.90*ht)
    if a.detail=='belt':
        mid=float(np.mean(b[actors.Playback().labels==1,1]))+.005
        ht=.50
        width=.663
    if a.detail=='neck':
        mid=float(b[:,1].max())-.279
        ht=.641
        width=.798
    h=int(px*ht/width)
    scene=c.studio(a,px,h,max(ht,width),mid)
    mat={'body':c.fabric('Body',(.33,.211,.153),False),'seat':c.fabric('Clay',(.235,.163,.108),False)}
    for k in ('robe','belt','tails','veil','mantle'):
        mat[k]=c.fabric(k,d[('outer' if k in ('veil','mantle') else 'belt' if k=='tails' else k)+'_rgb'])
    canv=np.ones((h,px*cols,4),np.float32)
    folders=a.dest.parent
    objects=[]
    j=0
    for path in a.cloth:
        with np.load(path) as z:
            g={k:z[k] for k in z.files if k.endswith(('_vertices','_faces','_uv','thickness_m'))}
        for angle in views:
            center=np.mean([c.xyz(b,angle,0.)[:,0].min(),c.xyz(b,angle,0.)[:,0].max()])
            if a.seat and abs(angle)==90:center=-.18*np.sign(angle)
            for obj in objects:obj.hide_render=True
            objects=[]
            actor=c.skin(c.xyz(b,angle,-center),faces)
            def add(k,p,q,t=None):
                fabric=k not in ('seat','body')
                m=c.shape(k,c.xyz(p,angle,-center),q,t,mat[k],float(g.get('outer_thickness_m' if k in ('veil','mantle') else 'thickness_m',.0024)) if fabric else 0,int(fabric))
                objects.append(next(o for o in scene.objects if o.data==m))
                if fabric and 'thickness_m' in g:
                    shell=c.Facing(m)
                    shell.apply(actor,a.frame)
                    objects.append(shell.obj)
            add('body',b,faces)
            if a.seat:
                v=np.array([[x,y,z] for y in (0.,a.seat) for x,z in ((-.245,-.69),(.245,-.69),(.245,-.300),(-.245,-.300))])
                q=np.array([(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)])
                add('seat',v,q)
            for k in ('robe','belt','tails','veil','mantle'):
                if k+'_vertices' in g:
                    v=g[k+'_vertices']
                    add(k,v[0 if len(v)==1 else a.frame],g[k+'_faces'],g[k+'_uv'])
            # Retain linear pixels until the whole contact sheet is assembled.
            scene.render.image_settings.file_format='OPEN_EXR'
            tmp=folders/(a.dest.stem+'-panel.exr')
            scene.render.filepath=str(tmp.resolve())
            bpy.ops.render.render(write_still=True)
            im=bpy.data.images.load(str(tmp.resolve()),check_existing=False)
            im.pixels.foreach_get(buf:=np.empty(px*h*4,np.float32))
            canv[:,px*j:px*(j+1)]=buf.reshape(h,px,4)
            bpy.data.images.remove(im)
            j+=1
    out=bpy.data.images.new('Contacts',width=w,height=h,float_buffer=True)
    out.pixels.foreach_set(canv[:,:w].ravel())
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_depth='8'
    scene.render.image_settings.color_mode='RGB'
    out.save_render(str(a.dest.resolve()),scene=scene)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('body','dest'):p.add_argument(k,type=Path)
    p.add_argument('cloth',type=Path,nargs='+')
    p.add_argument('--views',type=int,nargs='+',default=[0,90,180])
    p.add_argument('--frame',type=int,default=0)
    p.add_argument('--look',type=int,default=1)
    p.add_argument('--seat',type=float,default=0)
    p.add_argument('--size',type=int,default=1281)
    p.add_argument('--detail',choices=['belt','neck'])
    p.add_argument('--light',default='sun')
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--sheet',type=Path,default=Path('wardrobe.csv'))
    p.add_argument('--gnm',type=Path,default=Path('assets/gnm'))
    panel(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
