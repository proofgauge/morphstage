import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from head import *
from acting import VISEMES
def options(name,weight=1.):
    x=dict(amount=weight,mood=name)
    if name=='soft':x.update(mood='joy',soft=True)
    if name=='prayer':x.update(pitch=11.*weight)
    if name=='strain':x.update(mood='prayer',strain=True,pitch=16.*weight)
    if name=='speech':x.update(viseme='open',following='wide',blend=.22,talk=.97)
    if name.startswith('lip_'):x.update(mood='speech',viseme=name[4:],talk=1.)
    return x
def save(base,folder,role,names,weights):
    folder=Path(folder)/role
    folder.mkdir(parents=True,exist_ok=True)
    for amount in weights:
        for name in names:np.savez(folder/('%s_%02d.npz'%(name,round(10*amount))),**make(base,actor(role),**options(name,amount)))
if __name__=='__main__':
    base=Base(sys.argv[1])
    for k in sys.argv[3]:
        save(base,sys.argv[2],k,EMOTIONS+('soft','strain'),[1.,.4])
        if k=='A':save(base,sys.argv[2],k,['lip_'+i for i in VISEMES],[1.])
    if '--blind' in sys.argv[4:]:
        for k,m in [('C','joy'),('F','surprise'),('H','speech')]:
            save(base,sys.argv[2],k,[m],[1.])
