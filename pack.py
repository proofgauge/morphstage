"""Build selected GNM heads, renderer-neutral materials and optional tests."""
import json, sys, argparse, time, csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import HOME, Base, actor, EMOTIONS
from head import make, PIECES
from maps import bake,atlas
from fibres import LABELS
from people import keys
import numpy as np

def build(root,output,cast='ABCDEFGLJNHK',res=1536,tests=None,table=HOME/'cast.csv',classic=False):
    base=Base(root)
    cache=atlas(base,res)
    stages=[]
    for key in (cast.split(',') if ',' in cast else ([cast] if cast in keys(table) else cast)):
        if not key or not key.replace('-','').replace('_','').isalnum():raise ValueError('unsafe actor name')
        start=time.perf_counter()
        d=actor(key,table,classic=classic)
        folder=Path(output)/key;folder.mkdir(exist_ok=True,parents=True)
        bake(base,d,folder,res,cache)
        parameters=dict(units='m',up='+Y',forward='+Z',actor=d,source='GNM Body 4.0 shared head, modified',
            surface=dict(baseColor='skin_color.png',space='sRGB',roughness='skin_roughness.png',
                height='skin_height.png',dataSpace='linear',heightMidlevel=.5,heightScale=.00072,
                bumpStrength=.83,specularLevel=.219,subsurfaceWeight=.082,subsurfaceScale=.001,radius=[1.,.46,.27]),
            strands=dict(curveRadius='strand_radii',stripHalfWidth='radii',kind=LABELS,color='linear RGB',roughness=.665,specularLevel=.10,anisotropy=.35,rootShade=.65,tipShade=1.19),
            eye=dict(roughness=.109,coat=.022,coatRoughness=.065,specularLevel=.086,lidFollow=float(d.get("lid_follow",.84)),scleraSRGB=[.532,.505,.469]) if not classic else dict(roughness=.09,coat=.26,coatRoughness=.06,specularLevel=.31),parts={})
        for lod in ('near','far'):
            obj=make(base,d,far=lod=='far')
            np.savez_compressed(folder/(lod+'.npz'),**obj)
            parameters['parts'][lod]=dict(triangles=int(obj['triangles']),strands=len(obj['strands']),parts=[k for k in PIECES if k in obj])
        from tiny import reduce
        small=reduce(base,obj,d)
        np.savez_compressed(folder/'tiny.npz',**small)
        parameters['parts']['tiny']=dict(triangles=int(small['triangles']),parts=['skin','eye','hair','teeth'],vertexColor=True)
        (folder/'materials.json').write_text(json.dumps(parameters,indent=2,default=lambda x:x.tolist())+'\n',encoding='utf8')
        stages.append([key,round(time.perf_counter()-start,4),sum((folder/k).stat().st_size for k in ('near.npz','far.npz','tiny.npz','materials.json','skin_color.png','skin_height.png','skin_roughness.png'))])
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
    with (Path(output)/'build.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['id','build_with_maps_and_write_s','bytes']);w.writerows(stages)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--table',type=Path,default=HOME/'cast.csv')
    ap.add_argument('--cast',default='ABCDEFGLJNHK')
    ap.add_argument('--res',type=int,default=1536)
    ap.add_argument('--tests',type=Path)
    ap.add_argument('--classic',action='store_true')
    a=ap.parse_args()
    build(a.gnm,a.out,a.cast,a.res,a.tests,a.table,a.classic)
