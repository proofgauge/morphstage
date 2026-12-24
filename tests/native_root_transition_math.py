"""Single root-to-shaft transition hypothesis. Offline, never moves the follicle."""
import numpy as np
import native_dense_contact_math as base

def _angle(v,n):
    return np.degrees(np.arcsin(np.clip(np.dot(v,n)/max(np.linalg.norm(v),1e-12),-1.,1.)))

def assess_shape(old,q,n,allow_first):
    delta=np.linalg.norm(q-old,axis=1)
    l=base.length(q)/base.length(old);t0,t1=base.turns(old),base.turns(q)
    growth=float(np.maximum(0.,t1-t0).max())
    a0=_angle(old[1]-old[0],n);a1=_angle(q[1]-q[0],n)
    # A separate hypothesis may shift just the first internal knot gently.
    # Root, remaining knots, all shaft radii and global hard bounds stay fixed.
    fixed=np.r_[0,np.arange(24,85,12)] if allow_first else np.arange(0,85,12)
    okay=(np.array_equal(q[fixed],old[fixed]) and delta[12]<=.00075 and
          np.linalg.norm(np.diff(q,axis=0),axis=1).min()>1.e-8 and .98<=l<=1.02 and
          delta.max()<=.008 and growth<=12. and t1.sum()<=1.25*t0.sum()+10. and
          a1<=60. and a1-a0<=30.)
    return bool(okay),float(l),float(delta.max()),growth,float(a1),float(delta[12])

def root_transition(surface,proxy,old,r,n,*,allow_first):
    """Leave midpoint faults untouched; assess the proximal part separately."""
    old=np.asarray(old,np.float32);p=old.astype(float)
    initial,_=base.inspect(surface,proxy,p[:25],r[:25],n,False)
    if not initial.any():
        return old.copy(),True,None
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    # Source follicle never shifts. A short smooth convex rise, unlike a
    # translated root, naturally departs the actual triangle then tapers out.
    ph=proxy.query(p[:1]);drive=n.copy()
    if ph.near[0] and np.dot(n,ph.normal[0])>0.:drive+=ph.normal[0]
    drive/=np.linalg.norm(drive)
    stop=min(s[24],.012) if allow_first else s[12]
    u=np.clip(s/stop,0.,1.);fade=(1.-u*u*(3.-2.*u))**2
    # Search source-relative short transition widths (metres), never alter
    # the contact threshold to fit an otherwise failing hair. Try the smallest
    # peak lift first; prefer the smoother, broader response at a given lift.
    for amplitude in (.00015,.0003,.00045,.00065,.0009,.0012):
        for width in (.002,.0011,.0006):
            lift=amplitude*(s/(s+width))*fade
            q=(p+drive[None,:]*lift[:,None]).astype(np.float32);q[0]=old[0]
            if not allow_first:q[12]=old[12]
            q[24:]=old[24:]
            if not assess_shape(p,q.astype(float),n,allow_first)[0]:continue
            h,_=base.inspect(surface,proxy,q[:25],r[:25],n,False)
            if not h.any():return q,True,(amplitude,width)
    return old.copy(),False,None
