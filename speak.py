"""Three-second, 24 fps silent speech study, driven by six mouth poses."""
from pathlib import Path
import argparse,sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from head import Base,actor,make,HOME,ease
from acting import line
from motion import check_roots
import numpy as np

def speak(i):
    def w(a,b):return float(ease(a,b,i))
    k,j,t=line(i)
    open_eye=w(17,20)-w(21,25)+w(46,49)-w(50,54)
    thought=w(2,18)-w(21,34)
    stress=w(28,39)-w(44,60)
    settle=w(49,61)-w(61,70)
    return dict(mood='speech',amount=1.,viseme=k,following=j,blend=t,talk=1.,
         blink=open_eye,pitch=3.3*thought-2.25*stress+2.4*settle,
         yaw=-6.*thought+5.2*stress-2.*settle,roll=-1.0*thought+.54*stress,
         target=(.096-.19*(w(2,7)-w(17,26))+.121*(w(30,34)-w(45,52)),1.607-.052*thought,1.424))

def run(gnm,out,key):
    d=actor(key);base=Base(gnm)
    path=out/key;path.mkdir(parents=True,exist_ok=True)
    with (out/'speech.csv').open('w',newline='',encoding='utf8') as fp:
        writer=csv.writer(fp);writer.writerow(['id','frame','time_s','from','to','blend','blink','mouth_gap_mm','max_anchor_error_mm'])
        for i in range(72):
            pose=speak(i)
            m=make(base,d,**pose)
            if not i:prev=m
            for a in ('root_faces','root_bary','teeth_faces','hair_faces','skin_faces'):
                if not np.array_equal(m[a],prev[a]):raise ValueError((i,a))
            err=check_roots(m)
            if err>.001:raise ValueError((i,'root',err))
            p=(m['skin'][np.searchsorted(m['source_index'],[24011,26026])]-m['origin'])@m['rotation'].T
            writer.writerow([key,i,round(i/24,5),pose['viseme'],pose['following'],round(pose['blend'],5),
                         round(pose['blink'],4),round(float((p[0,1]-p[1,1])*1000),4),round(float(err),7)])
            np.savez(path/('frame%03d.npz'%i),**m)
        assert all(np.array_equal(prev[k],m[k]) for k in ('skin','eye','teeth','strands'))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path);ap.add_argument('--actor',default='A')
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    args=ap.parse_args();run(args.gnm,args.out,args.actor)
