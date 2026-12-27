"""CPU proof camera. Each CSV row defines a portrait, crop and original material folder."""
from pathlib import Path
import csv,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import portrait as P

def render(job,out):
    last=None
    out.mkdir(parents=True,exist_ok=True)
    with job.open(encoding='utf-8-sig') as fp:
        for name,model,maps,angle,light,span,w,h,n,focus,hide in csv.reader(fp):
            config=(int(w),int(h),int(n))
            if config!=last:
                P.scene(*config);P.shawl();last=config
            lamps=P.setup(float(angle),light,float(span))
            if focus not in ('0','centred'):
                x,y,z=map(float,focus.split(':'))
                P.point(P.G.camera,(x,-z,y))
            with np.load(model,allow_pickle=False) as f:d=dict(f)
            if focus=='centred':
                # Frame without using cast metadata. Centre on the eye midpoint.
                mid=d['centres'].mean(0)
                P.point(P.G.camera,(0.,.032,float(mid[1])-1.604-.021))
            if hide=='1' and 'hair' in d:del d['hair']
            if maps=='clay':
                d['skin_rgb'][:]=(.33,.33,.33)
                maps='-'
            if hide in ('2','3') and 'hair' in d:
                # Compare exactly the same mesh. Keep eyebrows and lashes.
                n=d['strands'].shape[1]-1
                d['hair_faces']=d['hair_faces'].reshape(len(d['kind']),n,4)[d['kind']>=(4 if hide=='3' else 3)].reshape(-1,4)
            obj=P.install(d,maps=None if maps=='-' else Path(maps))
            P.shot(out/(name+'.png'))
            P.clear(obj);P.clear(lamps)
if __name__=='__main__':
    render(*map(Path,sys.argv[sys.argv.index('--')+1:]))
