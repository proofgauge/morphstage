"""Build eight GNM heads, renderer-neutral materials and optional tests."""
import json, sys, argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import HOME, Base, actor, EMOTIONS
from head import make, PIECES
from maps import bake,atlas
from fibres import LABELS
import numpy as np

def build(root,output,cast='ABCDEFGH',res=1536,tests=None,table=HOME/'cast.csv'):
    base=Base(root)
    cache=atlas(base,res)
    for key in cast:
        d=actor(key,table)
        folder=Path(output)/key;folder.mkdir(exist_ok=True,parents=True)
        bake(base,d,folder,res,cache)
        parameters=dict(units='m',up='+Y',forward='+Z',actor=d,source='GNM Body 4.0 shared head, modified',
            surface=dict(baseColor='skin_color.png',space='sRGB',roughness='skin_roughness.png',
                height='skin_height.png',dataSpace='linear',heightMidlevel=.5,heightScale=.00043,
                bumpStrength=.72,specularLevel=.26,subsurfaceWeight=.105,subsurfaceScale=.00125,radius=[1.,.46,.27]),
            strands=dict(curveRadius='strand_radii',stripHalfWidth='radii',kind=LABELS,color='linear RGB',roughness=.525,anisotropy=.57,rootShade=.65,tipShade=1.19),
            eye=dict(roughness=.09,coat=.26,coatRoughness=.06,specularLevel=.31),parts={})
        for lod in ('near','far'):
            obj=make(base,d,far=lod=='far')
            np.savez_compressed(folder/(lod+'.npz'),**obj)
            parameters['parts'][lod]=dict(triangles=int(obj['triangles']),strands=len(obj['strands']),parts=[k for k in PIECES if k in obj])
        (folder/'materials.json').write_text(json.dumps(parameters,indent=2,default=lambda x:x.tolist())+'\n',encoding='utf8')
        if tests:
            dest=Path(tests)/key;dest.mkdir(exist_ok=True,parents=True)
            np.savez(dest/'down.npz',**make(base,d,pitch=24,target=(.03,.73,1.13)))
            if key=='A':
                for mood in EMOTIONS:
                    np.savez(dest/(mood+'.npz'),**make(base,d,mood=mood,pitch=13 if mood=='prayer' else 0,talk=.77))
                for name,kwargs in [('left',dict(target=(-.636,1.61,1.31))),('right',dict(target=(.636,1.61,1.31))),
                        ('low',dict(target=(0,1.043,1.31))),('blink',dict(blink=1.)),('narrow',dict(squint=.86))]:
                    np.savez(dest/(name+'.npz'),**make(base,d,**kwargs))
        print(key,flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--table',type=Path,default=HOME/'cast.csv')
    ap.add_argument('--cast',default='ABCDEFGH')
    ap.add_argument('--res',type=int,default=1536)
    ap.add_argument('--tests',type=Path)
    a=ap.parse_args()
    build(a.gnm,a.out,a.cast,a.res,a.tests,a.table)
