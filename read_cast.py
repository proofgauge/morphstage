"""Score a shuffled contact sheet from individual pixels only. Fictional models."""
from pathlib import Path
import numpy as np, subprocess,sys
def feat(p):
    out=subprocess.check_output(['ffmpeg','-nostdin','-loglevel','error','-i',str(p),'-vf','scale=60:76:flags=area,format=gray','-frames:v','1','-f','rawvideo','-'])
    im=np.frombuffer(out,dtype='u1').reshape(76,60).astype(float)[9:69,4:56]
    im=(im+im[:,::-1])/2
    feat=[]
    for channel in (im,*np.gradient(im)):
        a=channel.reshape(30,2,26,2).mean((1,3))
        feat.extend(((a-a.mean())/(a.std()+1e-6)).ravel())
    return feat
def read(p):
    return np.asarray([feat(x) for x in p])
def predict(T,Y,x):
    a,b=T[Y==0].mean(0),T[Y==1].mean(0)
    return 'MF'[int(((b-a)@(x-(a+b)/2.))>0)]
root=Path(sys.argv[1])
paths=sorted(Path(sys.argv[3] if len(sys.argv)>3 else 'gallery/training').glob('*.png'))
assert len(paths)==24
T=read(paths);Y=np.array([int(p.stem[0]=='W') for p in paths])
assert sum(Y)==8
good=0
for i in range(len(Y)):
    keep=np.arange(len(Y))!=i
    good+=predict(T[keep],Y[keep],T[i])=='MF'[Y[i]]
A=read([root/('%02d.png'%i) for i in range(1,13)])
P=''.join(predict(T,Y,a) for a in A)
with Path(sys.argv[2]).open('x') as f:f.write(P)
print('LOO',good,'/24',P)
