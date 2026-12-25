"""Fixed-length child trajectory research, never scale hair through skin.

One frozen selection and per-ID target length from original actual Blender
spline length at t0, same static new scalp attachment. Rebuild each
selected path from its exact new root using the existing guide surface
transport/step-reorientation equations and exactly 21 equal-length steps.
Seven normalized arc segments take every third step. Existing child
radius+80um repair remains, and actual native arc/contact are remeasured;
no claim repair preserves exact length or finite radius.
"""
from dataclasses import replace
import numpy as np
from .hair_groom import _smooth,_unit
from .hair_strands import _random,StrandBundle,BATCH_SIZE,POINTS_PER_STRAND
from . import hair_rest_comb as hc

def norm(x):return np.linalg.norm(x,axis=-1)
def control_arc(p):
    p=np.asarray(p)
    if p.ndim!=3 or p.shape[1:]!=(8,3) or not np.isfinite(p).all():
        raise ValueError("Invalid native controls; HOLD")
    d=norm(np.diff(p.astype(float),axis=1))
    if np.any(d<=1e-8):raise ValueError("Collapsed control link; HOLD")
    return d.sum(1)
def select_fixed(old_native,new_native,old_control,new_control):
    o,n,p,q=(np.asarray(x,float) for x in (old_native,new_native,old_control,new_control))
    if not (o.shape==n.shape==p.shape==q.shape) or o.ndim!=1 or not all(np.isfinite(x).all() and np.all(x>0.) for x in (o,n,p,q)):
        raise ValueError("Invalid frozen length references; HOLD")
    r=n/o;c=q/p;return ((r<.98)|(r>1.02)|(c<.98)|(c>1.02))

def _integrate(root,direction,values,rand,field,wind):
    # Existing hc._rest_guides surface transport, gravity, wind and
    # correction constants, derived for child-level fixed arc steps.
    # Target is the old actual evaluated native arc, not a trimmable tip.
    steps=hc.INTERNAL_STEPS
    if steps!=21 or POINTS_PER_STRAND!=8:raise ValueError("Wrong original step contract; HOLD")
    lengths=np.asarray(values,float)
    if lengths.ndim!=1 or not np.isfinite(lengths).all() or np.any(lengths<.005) or np.any(lengths>.065):
        raise ValueError("Outside pinned short-hair length domain; HOLD")
    step=lengths/steps
    pos=root.astype(np.float64).copy();direction=np.asarray(direction,float).copy()
    if not np.isfinite(direction).all() or np.any(norm(direction)<1e-10):raise ValueError("Invalid initial child tangent; HOLD")
    direction=_unit(direction,np.array([0.,0.,-1.]))
    long=_smooth((lengths-.035)/.065)
    target=(.0018+.0022*long)*(.8+.4*rand)
    down=np.array([0.,-1.,0.]);w=hc._bounded_wind(wind)
    path=np.empty((len(root),steps+1,3),np.float64);path[:,0]=pos
    hit=field.query(pos)
    for j in range(1,steps+1):
        distance=step*j;q=j/steps
        fall=long*_smooth((distance-.012)/.045)
        wrap=hit.near&hit.scalp&(distance<.075+.015*long)
        n=hit.normal;signed=np.where(hit.near,hit.signed,target)
        transported=_unit(direction-n*(direction*n).sum(axis=1,keepdims=True),direction)
        grav=down-n*(down*n).sum(axis=1,keepdims=True)
        glen=norm(grav);grav=np.where((glen>.15)[:,None],_unit(grav,transported),transported)
        comb=_unit(transported*(1.-fall[:,None])+grav*fall[:,None],transported)
        clearance=np.minimum(target,distance*.40)
        adjust=np.clip((clearance-signed)/np.maximum(step,1e-8),-.57,.5)
        comb=_unit(comb+n*adjust[:,None],comb)
        free=_unit(direction*(1.-.38*fall[:,None])+down*(.38*fall[:,None])+w[None,:]*(.045*q*long[:,None]),direction)
        desired=np.where(wrap[:,None],comb,free)
        inward=(desired*n).sum(axis=1)
        prevent=hit.near&(hit.signed<np.maximum(clearance,.0025))&(inward<0.)
        projected=desired-n*inward[:,None]
        desired=np.where(prevent[:,None],_unit(projected+n*.10,transported),desired)
        trial=pos+desired*step[:,None]
        trial_hit=field.query(trial)
        for _ in range(2):
            bad=trial_hit.near&(trial_hit.signed<clearance)
            if not np.any(bad):break
            correction=trial_hit.normal[bad]*(clearance[bad]-trial_hit.signed[bad])[:,None]
            desired[bad]=_unit(trial[bad]+correction-pos[bad],desired[bad])
            trial[bad]=pos[bad]+desired[bad]*step[bad,None]
            corrected=field.query(trial[bad])
            for k in ("near","scalp","signed","distance","normal"):
                getattr(trial_hit,k)[bad]=getattr(corrected,k)
        direction=_unit(trial-pos,desired)
        pos=trial;hit=trial_hit;path[:,j]=pos
    d=norm(np.diff(path,axis=1));arc=d.sum(1)
    if np.any(d<=1e-9) or not np.isfinite(arc).all() or np.max(np.abs(arc/lengths-1.))>1e-9:
        raise ValueError("Equal-step mathematical arc constraint failed; HOLD")
    return path,arc/lengths

def constrained_child_bundle(asset,posed,bundle,target_all,selected,wind):
    """Only rebuild selected children with predetermined t0 targets.
    Unselected controls and all root/radius bits are preserved. No trim,
    no root-centered spatial scaling, no adaptive parameter tuning.
    """
    source=bundle.binding;old=np.asarray(bundle.positions);rad=np.asarray(bundle.radii)
    choose=np.asarray(selected)
    target=np.asarray(target_all,float)
    if (choose.dtype!=bool or choose.shape!=(len(old),) or target.shape!=choose.shape or
        old.dtype!=np.float32 or old.shape!=(len(choose),8,3) or rad.dtype!=np.float32 or rad.shape!=old.shape[:2]):
        raise ValueError("Invalid frozen selection/bundle; HOLD")
    if not np.isfinite(old).all() or not np.isfinite(rad).all() or np.any(rad<=0.) or not np.isfinite(target).all():
        raise ValueError("Invalid native data; HOLD")
    selected_rows=np.flatnonzero(choose)
    p=old.copy()
    field=hc.HeadSurface(asset,posed,source.cap)
    chunks=[];integral_min=[];integral_max=[];repair_count=0
    for start in range(0,len(selected_rows),BATCH_SIZE):
        ix=selected_rows[start:start+BATCH_SIZE]
        rows=old[ix];root=rows[:,0];t=target[ix]
        initial=rows[:,1].astype(float)-root.astype(float)
        # Interpolate existing guide clearance random field on the exact
        # fixed source triangle. No new per-hair random coefficient.
        W=source.barycentric[ix].astype(float);W/=W.sum(1)[:,None]
        v=source.cap[source.faces[source.root_faces[ix]]]
        rand=np.einsum("ni,ni->n",W,_random(v,0x6E624EB7).astype(float))
        path,ratio=_integrate(root,initial,t,rand,field,wind)
        integral_min.append(float(ratio.min()));integral_max.append(float(ratio.max()))
        # 21 equal steps; select every third point over the entire rebuilt
        # trajectory. This samples the full requested arc, not a trim.
        child=path[:,::3].astype(np.float32)
        if child.shape!=rows.shape or not np.array_equal(child[:,0].view(np.uint32),root.view(np.uint32)):
            raise ValueError("Root or output sampling mismatch; HOLD")
        # Existing exact child control repair from rest comb, applied only
        # to newly authored controls. Re-evaluate native length afterwards.
        y=child[:,1:].reshape(-1,3).copy();goal=(rad[ix,1:]+.00008).reshape(-1)
        hit=field.query(y);changed=np.zeros(len(y),bool)
        for _ in range(3):
            bad=hit.near&(hit.signed<goal)
            if not np.any(bad):break
            changed|=bad
            y[bad]+=hit.normal[bad]*(goal[bad]-hit.signed[bad])[:,None]
            q=field.query(y[bad])
            for k in ("near","scalp","signed","distance","normal"):
                getattr(hit,k)[bad]=getattr(q,k)
        child[:,1:]=y.reshape(len(ix),7,3)
        repair_count+=int(changed.sum())
        p[ix]=child
    if not np.array_equal(p[:,0].view(np.uint32),old[:,0].view(np.uint32)) or not np.array_equal(p[~choose].view(np.uint32),old[~choose].view(np.uint32)):
        raise ValueError("Unexpected root or non-target geometry edit; HOLD")
    # Exactly the original final control-point radius condition, on all
    # resulting children. No projection/repair of unaffected children.
    near=inside=fails=0;minimum=None
    for i in range(0,len(p),BATCH_SIZE):
        h=field.query(p[i:i+BATCH_SIZE,1:].reshape(-1,3));rr=rad[i:i+BATCH_SIZE,1:].reshape(-1)
        near+=int(h.near.sum());inside+=int((h.near&(h.signed< -hc.CONTACT_TOLERANCE)).sum())
        fails+=int((h.near&(h.signed<rr)).sum())
        if h.near.any():
            v0=float(h.signed[h.near].min());minimum=v0 if minimum is None else min(minimum,v0)
    control_arc(p) # finite/un-collapsed, same guard used for comparisons
    return StrandBundle(p,rad,source,bundle.guide_count),dict(selected=int(choose.sum()),root_bits=True,unselected_bits=True,radius_bits=True,
      internal_arc_ratio_min=min(integral_min,default=1.),internal_arc_ratio_max=max(integral_max,default=1.),
      child_projection_controls=repair_count,child_near=near,child_inside=inside,child_radius_gap_failures=fails,child_min_signed_m=minimum)
