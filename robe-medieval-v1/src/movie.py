"""Rebuild each cloth pose, test it, and render an uninterrupted 72-frame clip."""
from studio import *
from fit import Audit
from clips import CASES
import subprocess,csv,sys

def layout(act,f):
    beat=f/71
    return {
     'write':(-63+35*beat,[0,-.303,.719],1.687),
     'kneel':(-31-31*beat,[0,.046,.872-.205*soft(.16,2.29,f/24)],1.949-.411*soft(.16,2.29,f/24)),
     'raise':(11-25*beat,[0,0,.973],2.149),
     'bow':(-31-64*beat,[0,-.151,.861],1.914),
     'walk':(28+52*beat,[0,0,.871],1.95),
     'companion':(43+12*beat,[.483,.251,.826],2.221),
    }[act]

def picture(m,f,w,h,other=None):
    angle,aim,span=layout(m.action,f)
    if m.role=='king':angle,aim,span=-28-79*f/71,[0,0,.917],2.115
    if m.role=='monk' and m.action=='walk':angle=122+51*f/71
    data=packed()
    if other:
        v,fac=other.evaluate(f/24.)
        q=np.float32(np.c_[-v[:,1],-v[:,0],v[:,2],-v[:,4],-v[:,3],v[:,5],
                          np.tile([1,0,0,1,0,0],(len(v),1)),v[:,6:9]])
        data[0]['Companion']={'Wood':(q,fac)}
    g=Stage(data)
    return g.render(angle,w,h,3,4,aim,span,.088)

def capture(num,test=False):
    name,act,shape=CASES[num-1]
    target=ROOT/'out'
    target.mkdir(exist_ok=True)
    w,h=(896,600) if act=='companion' else (640,640)
    other=None
    if act=='companion':
        from pack_animal import Companion
        other=Companion()
    dest=target/(f'{num:02}_{act}.mp4')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}',
        '-r','24','-i','-','-an','-map_metadata','-1','-c:v','libx264','-pix_fmt','yuv420p',
        '-threads','2','-preset','fast','-crf','18','-movflags','+faststart',str(dest)]
    proc=None if test else subprocess.Popen(cmd,stdin=subprocess.PIPE)
    tester=Audit()
    rows=[]
    xyz0=v0=None
    try:
        for f in range(72):
            m=build(name,act,f,shape)
            n=tester.contact(True)
            if n:print('CONTACT',num,f,n,flush=True)
            cloth=tester.cached[1].v
            xyz=np.vstack([cloth,m.collar,*m.armpit])
            # Maximum unexplained single-frame excursion from the midpoint of neighbours.
            if xyz0 is not None:
                v=xyz-xyz0
                acc=np.linalg.norm(v-v0,axis=1)*500 if v0 is not None else np.zeros(len(xyz))
                speed=np.linalg.norm(v,axis=1).max()
                v0=v
            else:
                acc=np.zeros(len(xyz))
                speed=0
            xyz0=xyz
            top=acc[len(cloth):].max()
            hem=m.hem[0,1] if m.role=='bishop' else None
            rows.append([f,n,round(m.gap*1000,3),round(speed*1000,3),round(acc.max(),3),round(top,3),
                         round(min(cloth[:,1])*1000,3),'' if hem is None else round(hem*1000,3)])
            if proc:
                proc.stdin.write(picture(m,f,w,h,other).tobytes())
            if f%18==17:print(num,f+1,flush=True)
    finally:
        if proc:
            proc.stdin.close()
            if proc.wait():raise RuntimeError('video encoder')
    with (ROOT/('audit%02d.csv'%num)).open('w') as file:
        doc=csv.writer(file,lineterminator='\n')
        doc.writerow(['frame','intersections','gap_mm','max_step_mm','midpoint_mm','neck_pit_midpoint_mm','lowest_mm','front_hem_mm'])
        doc.writerows(rows)
    q=np.float64(V(rows)[:,:7])
    print('DONE',num,q.max(0),q[:,6].min(),flush=True)
    return not np.any(q[:,1]) and q[:,2].max()<36 and q[:,3].max()<100 and q[:,4].max()<16 and q[:,5].max()<3 and q[:,6].min()>-.1
if __name__=='__main__':
    nums=[int(t) for t in sys.argv[1:] if t.isdigit()] or list(range(1,9))
    if not all([capture(n,'--check' in sys.argv) for n in nums]):sys.exit(1)
