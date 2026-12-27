"""Smooth the broad tissue between facial supports before expression and grooming."""
import numpy as np
from anatomy import ease
from landmarks import PAIR

def fair(b,d,v):
    if not hasattr(b,'patch7'):
        # One cropped mesh adjacency for both sides. Use material coordinates
        # to keep the region coherent when the jaw or head turns.
        x,y,z=b.p.T;a=abs(x-.25)
        band=ease(20.,40.,a)*ease(-84.,-51.,z)*ease(-114.,-91.,y)*ease(51.,13.,y)
        band*=1.-ease(66.,76.,a)*ease(-43.,-61.,z)
        eye=ease(56.,45.,a)*ease(23.,9.,abs(y))*ease(-23.,5.,z)
        lip=ease(42.,26.,a)*ease(-39.,-64.,y)*ease(-106.,-83.,y)
        band*=1.-np.maximum(eye,lip)
        src=b.faces.ravel();dst=np.roll(b.faces,-1,1).ravel()
        t=(band[src]>.0001)
        idx,ii=np.unique(src[t],return_inverse=True);jj=dst[t]
        # Diffuse on the mesh rather than averaging across nearby structures.
        delta=b.p[jj]-b.p[idx[ii]]
        wt=1./np.maximum(1.1,np.linalg.norm(delta,axis=1))
        wt/=np.bincount(ii,weights=wt)[ii]
        b.patch7=(idx,ii,jj,wt,band[idx],a[idx],y[idx],z[idx],np.sign(x[idx]-.25))
    idx,ii,jj,wt,band,a,y,z,s=b.patch7
    female=d['sex']=='F'
    elder=ease(24.,74.,d['age'])
    start={k:v[list(PAIR[k]),0].copy() for k in ('zy','go')}
    # Wide gradients over the masseter and buccal fat pad. Use a shorter
    # smoothing length along the lower border of a mature mandible.
    rate=(.72 if female else .60)*band*(1.-(.22*elder+.15*(not female))*ease(-45.,-83.,y))
    for _ in range(19):
        q=np.stack([np.bincount(ii,weights=wt*t) for t in v[jj].T],axis=1)
        v[idx]+=(q-v[idx])*rate[:,None]
    # Restore bone breadth through broad, overlapping fields.
    for k,centre,width in [('zy',-18.,35.),('go',-86.,31.)]:
        dx=start[k]-v[list(PAIR[k]),0]
        w=np.exp(-((y-centre)/width)**2)*ease(26.,57.,a)*ease(-82.,-52.,z)
        w*=1.-ease(66.,76.,a)*ease(-43.,-61.,z)
        v[idx,0]+=w*np.where(s>0.,dx[1],dx[0])
    fat=(.63 if female else .40)+.21*d['build']-.13*elder
    belly=np.exp(-((y+32.)/23.)**2-((z+8.)/28.)**2)*ease(27.,48.,a)
    v[idx,0]+=s*belly*fat*4.7
    v[idx,2]+=belly*fat*1.85
    # The lower belly recedes into the mandibular border.
    taper=np.exp(-((y+62.)/19.)**2-((z+21.)/26.)**2)*ease(33.,51.,a)
    v[idx,0]-=s*taper*(1.03 if female else .44)
    if female:
        # The transition over the ramus needs extra length. Ease the bulge
        # back into the lateral plane while keeping both ends supported.
        outer=ease(29.,52.,a)*ease(-83.,-61.,z)*ease(23.,1.,z)
        outer*=1.-ease(66.,76.,a)*ease(-43.,-61.,z)
        g=lambda mid,r: np.exp(-((y-mid)/r)**2)
        ramus=ease(-19.,-42.,z)
        lateral=.54*g(-44.,11.)-2.24*g(-68.,13.)+.56*g(-88.,9.)
        anterior=.32*g(-43.,16.)-(1.84+.42*elder)*g(-76.-elder*3.,18.)
        bridge=anterior+(lateral-anterior)*ramus
        v[idx,0]+=s*outer*bridge*(1.-.23*elder)
    if float(d.get('frame_hold') or 0.):
        # Correct the residual at both supports together so neither correction
        # undoes the other. Move a neighbourhood, not just the measuring point.
        for side in (0,1):
            ids=[PAIR[k][side] for k in ('zy','go')]
            xx=b.p[ids]
            residual=np.array([start[k][side] for k in ('zy','go')])-v[ids,0]
            def fields(p):
                r=(p[:,None,:]-xx)/np.array([[23.,26.,29.],[23.,21.,26.]])
                return np.exp(-.5*(r*r).sum(2))*ease(25.,50.,abs(p[:,0]))[:,None]
            w=fields(b.p[idx])*ease(-114.,-96.,y)[:,None]*ease(54.,21.,y)[:,None]
            w*=ease(-87.,-60.,z)[:,None]
            v[idx,0]+=w@np.linalg.solve(w[np.searchsorted(idx,ids)],residual)
    return v
