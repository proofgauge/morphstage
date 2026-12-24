"""Opt-in continuous optical boundary, derived from verified local GNM only."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import numpy as np

SPEC = json.loads((Path(__file__).resolve().parents[2] / "schema/eye-optical-boundary.json").read_text())
DIRS = "eyeOpticalDirs"
ANGLES = "eyeOpticalAngles"


def optical_cos_edges(angles):
    """Two pairs, low then high cosine, in the shader's f32 domain."""
    a = np.asarray(angles)
    w = SPEC["transitionDegrees"]
    if a.shape != (2,) or not np.isfinite(a).all() or not (w < a[0] and a[0]+2*w < a[1] < 180.-w):
        raise ValueError("Invalid optical boundary angles")
    edges = np.array([[math.cos(math.radians(float(x)+w)), math.cos(math.radians(float(x)-w))]
                      for x in a], dtype=np.float32)
    if np.any(edges[:,0] >= edges[:,1]):
        raise ValueError("Collapsed optical transition")
    return edges


def optical_weights(vectors, angles):
    """Linear-light region weights for interpolated local vectors; no lighting."""
    v = np.asarray(vectors, dtype=np.float64)
    norm = np.linalg.norm(v, axis=-1)
    if v.ndim < 1 or v.shape[-1] != 3 or not np.isfinite(v).all() or np.any(norm <= 1e-8):
        raise ValueError("Invalid optical interpolation vector")
    z = (v[...,2]/norm)[...,None]
    edges = optical_cos_edges(angles).astype(np.float64)
    t = np.clip((z-edges[:,0])/(edges[:,1]-edges[:,0]),0.,1.)
    t = t*t*t*(t*(6*t-15)+10)
    p,i = t[...,0],t[...,1]
    return np.stack(((1-p)*(1-i),(1-p)*i,p),axis=-1)


def _official_masks(masks, source_hash):
    if source_hash != SPEC["sourceWeightsSha256"]:
        raise ValueError("Optical extension requires the pinned official Body 4.0 source")
    out={}
    for name in SPEC["maskOrder"]:
        raw=np.asarray(masks[name])
        if (raw.shape!=(SPEC["vertexCount"],) or raw.dtype not in (np.dtype("uint8"),np.dtype("bool"))
                or np.any((raw!=0)&(raw!=1))):
            raise ValueError("Invalid optical source mask")
        out[name]=raw.astype(np.uint8,copy=False)
    digest=hashlib.sha256(b"".join(out[k].tobytes() for k in SPEC["maskOrder"])).hexdigest()
    if digest!=SPEC["maskSha256"]:
        raise ValueError("Optical source mask digest does not match official groups")
    return {k:v.astype(bool) for k,v in out.items()}


def validate_eye_optics(directions, angles, masks, parts, source_hash):
    """Optional exact-layout contract; sparse row order is ascending eye vertex ID."""
    m=_official_masks(masks,source_hash)
    eye=np.flatnonzero(m["eye"])
    d,a=np.asarray(directions),np.asarray(angles)
    if (len(eye)!=SPEC["eyeCount"] or d.dtype!=np.dtype("float32") or d.shape!=(len(eye),3)
            or a.dtype!=np.dtype("float32") or a.shape!=(2,)
            or not np.isfinite(d).all() or np.any(np.abs(d)>1)
            or not np.allclose(np.linalg.norm(d.astype(np.float64),axis=1),1,rtol=0,atol=SPEC["unitTolerance"])):
        raise ValueError("Invalid optical direction layout or unit vectors")
    weights=optical_weights(d,a)
    expected=np.zeros((len(eye),3));expected[:,0]=~m["iris"][eye]
    expected[:,1]=m["iris"][eye]&~m["pupil"][eye]
    expected[:,2]=m["pupil"][eye]
    if not np.array_equal(weights,expected):
        raise ValueError("Optical transition does not preserve every source vertex label")
    normal=d.astype(np.float64)
    angle=np.degrees(np.arccos(np.clip(normal[:,2]/np.linalg.norm(normal,axis=1),-1,1)))
    p=m["pupil"][eye];ring=m["iris"][eye]&~p;sclera=~m["iris"][eye]
    midpoint=np.array([(angle[p].max()+angle[ring].min())*.5,
                       (angle[ring].max()+angle[sclera].min())*.5])
    if not np.allclose(a,midpoint,rtol=0,atol=SPEC["midpointToleranceDegrees"]):
        raise ValueError("Optical angles do not match source angular midpoint")

    ocular=m["eye"]|m["cornea"]
    for name in ("eye","cornea","skin","teeth","tongue"):
        idx=np.asarray(parts[name])
        if (idx.ndim!=1 or idx.size%3 or not np.issubdtype(idx.dtype,np.integer)
                or np.any(idx<0) or np.any(idx>=len(ocular))):
            raise ValueError("Invalid optical rendered part indices")
        if name in ("eye","cornea"):
            visible=np.zeros(len(ocular),bool);visible[idx]=True
            if not np.array_equal(visible,m[name]):
                raise ValueError("Optical masks and actual part geometry disagree")
        elif np.any(ocular[idx]):
            raise ValueError("Optical geometry overlaps nonocular rendered parts")
    # Each triangle lies in one open direction hemisphere; an interpolated
    # convex combination cannot be zero, including all three vertices.
    lookup=np.full(len(ocular),-1,np.int32);lookup[eye]=np.arange(len(eye))
    tri=d[lookup[np.asarray(parts["eye"]).reshape(-1,3)]].astype(np.float64)
    if any(np.any(np.sum(tri[:,i]*tri[:,j],axis=1)<=0) for i,j in ((0,1),(0,2),(1,2))):
        raise ValueError("Unsafe optical interpolation triangle")
    return {"directions":d,"angles":a}


def expanded_eye_directions(optics,masks):
    full=np.zeros((len(masks["eye"]),3),np.float32)
    full[np.asarray(masks["eye"],bool)]=optics["directions"]
    return full


def calibrate_eye_optics(positions,masks,parts,source_hash):
    """Centered fit from root research; actual labels remain calibration authority."""
    m=_official_masks(masks,source_hash)
    p=np.asarray(positions,dtype=np.float64)
    if p.shape!=(SPEC["vertexCount"],3) or not np.isfinite(p).all():
        raise ValueError("Optical calibration needs finite source positions")
    local=np.zeros_like(p,dtype=np.float32)
    bands=[]
    for sign in (-1,1):
        side=p[:,0]*sign>0
        eye=side&m["eye"];cornea=side&m["cornea"]
        pupil=eye&m["pupil"];ring=eye&m["iris"]&~pupil;sclera=eye&~m["iris"]
        if min(pupil.sum(),ring.sum(),sclera.sum(),cornea.sum())<4:
            raise ValueError("Missing bilateral optical source groups")
        pts=p[cornea];origin=pts.mean(axis=0);x=pts-origin
        coeff,_,rank,_=np.linalg.lstsq(np.column_stack((2*x,np.ones(len(x)))),np.sum(x*x,axis=1),rcond=None)
        if rank!=4 or not np.isfinite(coeff).all():
            raise ValueError("Degenerate source corneal fit")
        center=origin+coeff[:3]
        axis=np.median(p[pupil],axis=0)-center
        norm=np.linalg.norm(axis)
        if not norm>1e-8:raise ValueError("Degenerate source optical axis")
        axis/=norm
        x=np.array([1.,0.,0.]);x-=np.dot(x,axis)*axis
        norm=np.linalg.norm(x)
        if not norm>1e-8:raise ValueError("Degenerate source optical tangent")
        x/=norm;y=np.cross(axis,x)
        q=p[eye]-center;lengths=np.linalg.norm(q,axis=1,keepdims=True)
        if np.any(lengths<=1e-8):raise ValueError("Optical vertex at center")
        local[eye]=(q/lengths)@np.column_stack((x,y,axis))
        angles=np.rad2deg(np.arccos(np.clip(local[:,2],-1,1)))
        bands.append((angles[pupil].max(),angles[ring].min(),angles[ring].max(),angles[sclera].min()))
    pmax,rmin=max(x[0] for x in bands),min(x[1] for x in bands)
    rmax,smin=max(x[2] for x in bands),min(x[3] for x in bands)
    if not 0<pmax<rmin<=rmax<smin<180:
        raise ValueError("Official groups not angularly separable")
    a=np.asarray(((pmax+rmin)/2,(rmax+smin)/2),np.float32)
    return validate_eye_optics(local[m["eye"]],a,masks,parts,source_hash)
