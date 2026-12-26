"""Matched in-memory CPU render comparison. Excludes startup, baking and NPZ reads."""
from pathlib import Path
import argparse,time,csv,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,numpy as np
import portrait as P

def trial(obj,folder,variant):
    start=time.perf_counter()
    parts=P.install(obj,bare=variant=='plain',maps=folder)
    built=time.perf_counter()
    bpy.ops.render.render(write_still=False)
    end=time.perf_counter()
    P.clear(parts)
    return [built-start,end-built,end-start]

def measure(folder,output,cast,reps,samples):
    P.scene(1280,720,samples);P.shawl(bust=True)
    with output.open('w',newline='',encoding='utf8') as fp:
        w=csv.writer(fp)
        w.writerow(['id','level','width','height','samples','repeats','plain_build_s','plain_render_s','plain_total_s','full_build_s','full_render_s','full_total_s','delta_s'])
        warm=False
        for key in cast:
            for level,span in [('near',.66),('far',2.20)]:
                lights=P.setup(13.,'morning',span)
                with np.load(folder/key/(level+'.npz'),allow_pickle=False) as a:obj=dict(a)
                if not warm:
                    trial(obj,folder/key,'full');warm=True
                t={'plain':[],'full':[]}
                for i in range(reps):
                    for variant in (['plain','full'] if not i%2 else ['full','plain']):
                        t[variant].append(trial(obj,folder/key,variant))
                lo,hi=[np.median(t[k],axis=0) for k in ['plain','full']]
                w.writerow([key,level,1280,720,samples,reps,*np.round([*lo,*hi,hi[2]-lo[2]],4)])
                fp.flush()
                P.clear(lights)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--cast',default='ADGH')
    ap.add_argument('--reps',type=int,default=3)
    ap.add_argument('--samples',type=int,default=4)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    measure(a.folder,a.output,a.cast,a.reps,a.samples)
