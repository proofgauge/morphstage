"""Bilateral, mutual-nearest lip landmarks in the original GNM mesh."""
import numpy as np

def pairs(b):
    if hasattr(b,'lip_pairs'):return b.lip_pairs
    p=b.canonical; x,y,z=p.T
    sel=(abs(y+69)<24)&(z>7)&(abs(x)<40)
    left=b.ix[sel&(x<.25)]
    right=b.ix[sel&(x>.25)]
    l=b.p[left]*[-1.,1.,1.]+[.5,0,0]
    r=b.p[right]
    d=sum((l[:,None,k]-r[None,:,k])**2 for k in range(3))
    a=np.argmin(d,1);c=np.argmin(d,0)
    good=(c[a]==np.arange(len(l)))&(d[np.arange(len(l)),a]<.65**2)
    # Two central seam samples are closer to one another than to a lateral
    # partner. They belong to opposing lips and cannot share a displacement.
    good &= (abs(b.lower[left]-b.lower[right[a]])<.16)
    good &= abs(b.p[left,0]-.25)>.5
    b.lip_pairs=left[good],right[a[good]]
    return b.lip_pairs

def balance(b,rest,v,amount):
    left,right=pairs(b)
    mirror=np.array([-1.,1.,1.])
    mean=((v[left]-rest[left])*mirror+(v[right]-rest[right]))*.5
    v[left]=rest[left]+mean*mirror
    v[right]=rest[right]+mean
    # Retain mild resting asymmetry, trim the height difference during a smile.
    x,y,z=b.p.T
    offset=rest[20914,1]-rest[27565,1]
    gain=.208*np.clip(offset,-1.,1.)
    v[:,1]-=amount*gain*np.sign(x-.25)*np.exp(-((abs(x-.25)-22)/11)**2-((y+69)/10)**2)*np.clip(z/18.,0.,1.)
