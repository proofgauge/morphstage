"""Matched CPU proofs. Render forms without colour or hair as a silhouette check."""
import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,numpy as np
import portrait as P

def draw(folder,out,task,cast,samples,level='near',size=None):
    dims={'women':(345,388),'form':(258,302),'cast':(320,370),'match':(400,462),'front':(278,336),'profile':(300,350)}
    w,h=size or dims[task]
    P.scene(w,h,samples)
    P.shawl()
    if task=='form':
        P.G.render.image_settings.color_mode='BW'
    for k in cast:
        with np.load(folder/k/(level+'.npz'),allow_pickle=False) as src:obj=dict(src)
        if task=='form':
            items=P.install(obj,bare=True)
            for item in items:
                node=item.data.materials[0].node_tree.nodes.get('Principled BSDF')
                for name in ('Base Color','Roughness'):
                    for link in list(node.inputs[name].links):item.data.materials[0].node_tree.links.remove(link)
                node.inputs[0].default_value=(.345,.345,.345,1)
                node.inputs['Roughness'].default_value=.77
                node.inputs['Coat Weight'].default_value=0.
        else:items=P.install(obj,maps=folder/k if level!='tiny' and (folder/k/'skin_color.png').exists() else None)
        for mode in (('morning','day','lamp') if task=='cast' else ('morning',)):
            angles={'women':[37,90,142],'match':[24],'cast':[0,37,90],'form':[0,37,90],'front':[0],'profile':[90]}[task]
            for angle in angles:
                lights=P.setup(angle,mode,.363 if task!='form' else .33)
                P.shot(out/(k+'_'+mode+'_'+str(angle)+'.png'))
                P.clear(lights)
        P.clear(items)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('task',choices=['women','form','cast','match','front','profile'])
    ap.add_argument('--cast',default='ABCDEFGH')
    ap.add_argument('--level',default='near',choices=['near','far','tiny'])
    ap.add_argument('--samples',type=int,default=8)
    ap.add_argument('--size',type=int,nargs=2)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(exist_ok=True,parents=True)
    draw(a.folder,a.out,a.task,a.cast.split(",") if "," in a.cast else ([a.cast] if (a.folder/a.cast).is_dir() else a.cast),a.samples,a.level,a.size)
