"""Optional leg rig for a downstream renderer. One chain per supporting leg."""
from crowd import Cast
from src import bases as B
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import sys

def chains(c):
    ids=[i for i,a in enumerate(c.actors) if a['carrier'] is None]
    result=np.empty((len(c.motion),len(ids),2,3,3),'f')
    for at,i in enumerate(ids):
        a=c.actors[i]
        height=a['height']
        yaw=a['bearing']
        # Axis order in the crowd buffer is right, forward, up.
        co,si=np.cos(yaw),np.sin(yaw)
        world=np.array([[co,si,0],[-si,co,0],[0,0,1]])
        w=SimpleNamespace(b=np.array([[0.,0,0],[0,0,-.275],[0,0,-.553]])*height)
        for frame,k in enumerate(c.motion[:,i]):
            hip=a['seat']+.107*height/1.72 if c.mode==0 else .533*height-.027*k[17]**2
            root=np.array([a['x'],a['y'],0])+k[0]*world[:,1]
            for side,j in enumerate((10,13)):
                foot=k[j:j+3]+np.array([0.,0.,.067])
                p=np.array([[(2*side-1)*.096,0.,hip],[0,0,0],[0,0,0]])
                B.solve(w,p,{},0,foot,np.array([0.,1.,0.]),np.eye(3))
                if np.linalg.norm(p[2]-foot)>.005:
                    raise ValueError(f'Leg reach exceeded at actor {i}, frame {frame}')
                result[frame,at,side]=root+p@world.T
    return np.asarray(ids),result

if __name__=='__main__':
    folder=Path(sys.argv[1])
    cast=Cast.restore(folder)
    actors,joints=chains(cast)
    np.savez_compressed(folder/'legs.npz',actors=actors,hip_knee_ankle=joints)
