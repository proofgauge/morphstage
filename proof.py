"""Blender CPU proof sheets. Separate tiles make it easy to inspect any condition."""
import argparse, sys, time, csv, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import portrait as P
import bpy, numpy as np
from anatomy import EMOTIONS
LIGHTS=['morning','shade','lamp','rim']
ANGLES=[0.,37.,90.,138.,0.]
def render(data,tiles,out,task,cast,samples):
    dims={'line':(300,360),'turntable':(224,270),'mood':(326,384),'eye':(326,384),'scale':(640,720),'movie':(512,576)}
    width,height=dims[task]
    P.scene(width,height,samples)
    P.shawl(bust=task=='scale')
    def shot(d,maps,views):
        with np.load(d,allow_pickle=False) as a: objects=P.install(dict(a),maps=maps)
        for tag,light,angle,span in views:
            lamps=P.setup(angle,light,span)
            P.shot(out/(tag+'.png'))
            P.clear(lamps)
        P.clear(objects)
    for key in cast:
        m=data/key
        near=m/'near.npz'
        if task=='line':
            shot(near,m,[('line_'+key,'morning',9.,.366)])
        if task=='turntable':
            views=[(key+'_'+str(j)+str(i),l,a,.376) for j,l in enumerate(LIGHTS) for i,a in enumerate(ANGLES)]
            shot(near,m,[q for j,q in enumerate(views) if j%5!=4])
            shot(tiles/key/'down.npz',m,views[4::5])
        if task in ('eye','mood'):
            names=EMOTIONS if task=='mood' else ['left','right','low','blink','narrow']
            for name in names:shot(tiles/key/(name+'.npz'),m,[(task+'_'+name,'morning',.0,.35)])
        if task=='scale':
            for i,level in enumerate(('near','far')):
                shot(m/(level+'.npz'),m,[('scale_'+level,'morning',13.,[.66,2.20][i])])
        if task=='movie':
            for path in sorted((tiles/key).glob('frame*.npz')):
                shot(path,m,[(path.stem,'morning',0,.358)])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('data',type=Path)
    ap.add_argument('tiles',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('task',choices=['line','turntable','mood','eye','scale','movie'])
    ap.add_argument('--cast',default='A')
    ap.add_argument('--samples',type=int,default=6)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=True)
    render(a.data,a.tiles,a.out,a.task,a.cast,a.samples)
