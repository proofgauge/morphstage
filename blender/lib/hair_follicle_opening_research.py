"""Explicit polygonal idealized scalp follicular opening, research only.

No radius/length exclusions are defined here. This constructs a new piecewise
planar local skin geometry: triangle minus an inscribed circular opening, a
tapered wall, and a bottom cap. All other skin remains exactly unchanged.
"""
from dataclasses import dataclass
import numpy as np

# Vogt et al. (2007), histological terminal scalp hair mean longitudinal
# opening widths: surface 172um, 350um depth 68um. Circle and axis-normal
# frustum are OUR idealization, not the actual individual's pore shape.
TOP_RADIUS=86.e-6
LOW_RADIUS=34.e-6
DEPTH=350.e-6
SEGMENTS=64

@dataclass(frozen=True)
class Opening:
    center:np.ndarray
    normal:np.ndarray
    basis:np.ndarray
    surface:np.ndarray
    wall:np.ndarray
    bottom:np.ndarray
    planar_margin:float
    planar_area:float
    mouth_area:float
    annulus_area:float
    minimum_triangle_twice_area:float

def cross2(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def polygon_area(p):
    return float(.5*np.sum(cross2(p,np.roll(p,-1,axis=0)))) if len(p)>2 else 0.

def _clean(p):
    # Exact duplicate removal only. No geometric area dropped by tolerance.
    out=[]
    for x in p:
        if not out or not np.array_equal(out[-1],x):
            out.append(x)
    if len(out)>1 and np.array_equal(out[0],out[-1]):
        out.pop()
    return np.asarray(out,dtype=np.float64).reshape(-1,2)

def _split(poly,a,b):
    """Convex polygon split into disjoint closed pieces, sharing one cut."""
    if len(poly)==0:
        return poly,poly
    g=cross2(b-a,poly-a)
    inside=[];outside=[]
    for i,p in enumerate(poly):
        j=(i+1)%len(poly);q=poly[j]
        gp=float(g[i]);gq=float(g[j])
        if gp>=0.:inside.append(p)
        if gp<=0.:outside.append(p)
        if (gp<0.<gq) or (gq<0.<gp):
            t=gp/(gp-gq)
            if not 0.<t<1.:raise ValueError("Ambiguous polygon split parameter; HOLD")
            x=p+t*(q-p)
            inside.append(x);outside.append(x)
    return _clean(inside),_clean(outside)

def _triangulate(p):
    if len(p)<3:return []
    area=polygon_area(p)
    if area<=0.:
        raise ValueError("Nonpositive partition area; HOLD")
    out=[]
    for i in range(1,len(p)-1):
        tri=p[[0,i,i+1]]
        twice=float(cross2(tri[1]-tri[0],tri[2]-tri[0]))
        # Exactly collinear vertices contribute zero area. Negative or poorly
        # conditioned nonzero pieces must not be silently removed.
        if twice==0.:continue
        if twice<1.e-20:raise ValueError("Degenerate/sliver partition; HOLD")
        out.append(tri)
    return out

def make_opening(source,material_root,*,guard=1.e-7):
    source=np.asarray(source,dtype=np.float64)
    root=np.asarray(material_root,dtype=np.float64)
    if source.shape!=(3,3) or root.shape!=(3,) or not np.isfinite(source).all() or not np.isfinite(root).all() or not np.isfinite(guard) or guard<1.e-7:
        raise ValueError("Invalid exact source triangle or root; HOLD")
    e=source[1]-source[0]
    n=np.cross(e,source[2]-source[0]);el=np.linalg.norm(e);nl=np.linalg.norm(n)
    if el<=1.e-8 or nl<=1.e-14:
        raise ValueError("Source face degenerate; HOLD")
    n/=nl;u=e/el;v=np.cross(n,u);basis=np.stack((u,v))
    # Project the declared material address to the source plane for the
    # aperture center; DO NOT move the stored/rendered strand root.
    c=root-n*np.dot(root-source[0],n)
    tri=(source-c)@basis.T
    edges=np.roll(tri,-1,axis=0)-tri
    distances=cross2(edges,-tri)/np.linalg.norm(edges,axis=1)
    margin=float(np.min(distances))
    if margin<=TOP_RADIUS+guard:
        raise ValueError("Fixed opening crosses source face boundary; HOLD")
    theta=np.arange(SEGMENTS)*2.*np.pi/SEGMENTS
    unit=np.column_stack((np.cos(theta),np.sin(theta)))
    mouth=TOP_RADIUS*unit
    rem=tri.copy();parts=[]
    for a,b in zip(mouth,np.roll(mouth,-1,axis=0)):
        rem,outside=_split(rem,a,b)
        parts.extend(_triangulate(outside))
    area=polygon_area(tri);hole=polygon_area(mouth);remaining=polygon_area(rem)
    planar=np.asarray(parts)
    if planar.ndim!=3 or planar.shape[1:]!=(3,2):
        raise ValueError("Empty annulus partition; HOLD")
    ann=float(sum(polygon_area(t) for t in planar))
    scale=max(area,1.e-14)
    if abs(remaining-hole)>1.e-11*scale or abs(ann+hole-area)>1.e-11*scale:
        raise ValueError("Opening area partition fails; HOLD")
    # All retained planar triangle pieces in original plane. Subdivide the
    # original source triangle; all other input triangles stay byte-identical.
    surface=c+planar@basis
    top=c+mouth@basis
    lower=c+LOW_RADIUS*unit@basis-DEPTH*n
    base=c-DEPTH*n
    wall=[];bottom=[]
    for i in range(SEGMENTS):
        j=(i+1)%SEGMENTS
        wall.extend(([top[i],top[j],lower[j]],[top[i],lower[j],lower[i]]))
        bottom.append([base,lower[i],lower[j]])
    wall=np.asarray(wall);bottom=np.asarray(bottom)
    alltri=np.concatenate((surface,wall,bottom))
    cross=np.cross(alltri[:,1]-alltri[:,0],alltri[:,2]-alltri[:,0])
    minarea=float(np.linalg.norm(cross,axis=1).min())
    if minarea<=1.e-14 or not np.isfinite(alltri).all():
        raise ValueError("Degenerate physical aperture skin triangle; HOLD")
    return Opening(c,n,basis,surface,wall,bottom,margin,area,hole,ann,minarea)


def first_span_disk_witness(source,opening,points,radii,*,guard=1.e-7):
    """Independent oriented circular shaft-disk/retained plane witness.

    Evaluated first span is linear with linear radius; the disk is normal to
    that span. This tests one analytic point in a finite, non-removed source
    triangle, not the spherical clearance envelope or an arbitrary 2r rule.
    None means no certified witness by this construction, NOT safe.
    """
    source=np.asarray(source,np.float64);p=np.asarray(points,np.float64);r=np.asarray(radii,np.float64)
    if (source.shape!=(3,3) or p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or r.shape!=(len(p),)
        or not np.isfinite(source).all() or not np.isfinite(p).all() or not np.isfinite(r).all()
        or np.any(r<=0.) or not np.isfinite(guard) or guard<1.e-7):
        raise ValueError("Invalid finite disk witness data; HOLD")
    n=opening.normal;c=opening.center
    d=p[1]-p[0];L=float(np.linalg.norm(d));t=d/L
    k=float(np.dot(t,n));h=t-k*n;H=float(np.linalg.norm(h))
    if L<=1.e-8 or k<=0. or H<=1.e-8:return None
    # The intersection of the disk plane with the original skin plane is a
    # line. Its midpoint moves forward along h/H at speed 1/H.
    hhat=h/H;w=n-k*t;z0=float(np.dot(p[0]-c,n));d0=float(np.dot(p[0]-c,hhat))
    slope=float((r[1]-r[0])/L)
    denom_hi=k-slope*H;denom_lo=k+slope*H
    if denom_hi<=0. or denom_lo<=0.:return None
    a=(TOP_RADIUS+2.*guard-d0-z0*k/H)*H
    b=(-r[0]*H-z0)/denom_lo
    limit=(r[0]*H-z0)/denom_hi
    low=max(0.,a,b);high=min(L,limit)
    if not high>low:return None
    s=.5*(low+high)
    center=p[0]+s*t;rs=float(r[0]+s*slope)
    z=float(np.dot(center-c,n))
    delta=-z*w/(H*H);x=center+delta
    plane_err=abs(float(np.dot(x-c,n)));disk_err=abs(float(np.dot(delta,t)))
    disk_margin=rs-float(np.linalg.norm(delta))
    aperture_margin=float(np.linalg.norm(x-c))-TOP_RADIUS
    tri=(source-c)@opening.basis.T;xp=(x-c)@opening.basis.T
    ed=np.roll(tri,-1,axis=0)-tri
    tri_margin=float(np.min(cross2(ed,xp-tri)/np.linalg.norm(ed,axis=1)))
    if (min(disk_margin,aperture_margin,tri_margin)<=guard
        or max(plane_err,disk_err)>1.e-11 or not 0.<s<L):return None
    return dict(arc_um=s*1e6,disk_inside_margin_um=disk_margin*1e6,
        aperture_outside_circle_margin_um=aperture_margin*1e6,
        original_finite_triangle_edge_margin_um=tri_margin*1e6,
        plane_residual_nm=plane_err*1e9,disk_perp_residual_nm=disk_err*1e9,
        disk_radius_um=rs*1e6,axis_angle_deg=float(np.degrees(np.arcsin(np.clip(k,-1.,1.)))))
