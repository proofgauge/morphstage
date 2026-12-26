"""Hold pose and material constant while changing one physical light setup at a time."""
import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import portrait as P

def proofs(a):
    a.out.mkdir(parents=True,exist_ok=True)
    def load(k,path):
        with np.load(path) as m:return P.install(dict(m),maps=a.kit/k)
    P.scene(406,154,a.samples)
    P.shawl()
    for light in ('sky','day','lamp'):
        lamps=P.setup(0,light,.0545)
        P.point(P.G.camera,(0,-.107,-.0007))
        for k in 'EAF':
            head=load(k,a.kit/k/'near.npz')
            P.shot(a.out/(k+'_'+light+'.png'));P.clear(head)
        P.clear(lamps)
    if not a.creases:return
    P.scene(444,260,a.samples)
    P.shawl()
    for side in [-1,1]:
        lamps=P.setup(0,'crease',.102)
        lamps[0].location=(side*.405,-.235,.18*side+.024)
        P.point(lamps[0],(0.,-.094,.022))
        P.point(P.G.camera,(0.,-.102,.017))
        for pose in ['quiet','lift','smile']:
            head=load('D',a.creases/(pose+'.npz'))
            P.shot(a.out/('D_'+str(side)+'_'+pose+'.png'));P.clear(head)
        P.clear(lamps)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('kit','out'):p.add_argument(name,type=Path)
    p.add_argument('--creases',type=Path)
    p.add_argument('--samples',type=int,default=18)
    proofs(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
