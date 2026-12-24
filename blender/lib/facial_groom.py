"""Independent, verified GNM facial-groom experiment; no default runtime wiring.

All roots are barycentric on semantic facial skin triangles, never selected by
the changing world-space face position. Brow, jaw and moustache are independent
regions with their own density and continuous nominal length. Existing native
Hair Curves object/update helpers accept the returned strand bundle.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
import math
import numpy as np

from .gnm_io import neutral_joint_bind

from .hair_groom import _smooth, _unit
from .facial_controls import SPEC as FACIAL_SPEC
from .hair_strands import POINTS_PER_STRAND, BATCH_SIZE, _random, _surface_frame

BODY_SHA256 = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
GROUPS = (
    "left_brow_region", "right_brow_region", "middle_brow_region",
    "left_orbital_region", "right_orbital_region", "left_infraorbital_region", "right_infraorbital_region",
    "chin_region", "left_parotid_region", "right_parotid_region",
    "left_cheek_region", "right_cheek_region", "upper_lip_region", "lower_lip_region",
    "mouth_sock", "upper_lip", "lower_lip", "nose_region", "eyes", "eye_sockets", "ears",
)
# Art-direction values informed by published regional measurements; not a
# biological estimate of any person. Lengths and radius in metres.
PROFILES = {
    region: {"density_cm2": profile["densityCm2"], "length": (profile["minimum"], profile["maximum"]),
             "default_length": profile["length"], "radius": tuple(profile["radius"])}
    for region, profile in FACIAL_SPEC["regions"].items()
}


def read_verified_facial_groups(weights: str | Path, asset) -> dict[str, np.ndarray]:
    """Local-only official archive read. No fetch, pickle or model execution."""
    if asset["manifest"].get("sourceWeightsSha256") != BODY_SHA256:
        raise ValueError("Facial groom requires the exact verified Body 4.0 asset")
    try:
        with Path(weights).expanduser().open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
            if digest != BODY_SHA256:
                raise ValueError("Official facial group archive hash mismatch")
            handle.seek(0)
            with np.load(handle, allow_pickle=False) as archive:
                names = archive["vertex_group_names"]
                groups = archive["vertex_groups"]
                if names.ndim != 1 or groups.shape != (len(names), 37105) or len(set(map(str, names))) != len(names) or not np.isfinite(groups).all():
                    raise ValueError("Invalid official facial group data")
                lookup = {str(name): i for i, name in enumerate(names)}
                # Same nonzero threshold as the official GNM vertex_group_mask.
                result = {name: groups[lookup[name]] > 1e-4 for name in GROUPS}
    except (OSError, KeyError) as exc:
        raise ValueError("Verified local facial group archive is unavailable or incomplete") from exc
    for mask in result.values():
        mask.setflags(write=False)
    return result


def _group(groups, *names):
    return np.logical_or.reduce([groups[name] for name in names])


def facial_region_masks(asset, groups):
    p = np.asarray(asset["positions"])
    normals = np.asarray(asset["normals"])
    names = asset["manifest"]["jointNames"]
    hd = names.index("head")
    joints = np.asarray(neutral_joint_bind(asset))
    eye = (joints[names.index("left_eye")] + joints[names.index("right_eye")])*.5
    weight = (asset["skin_weight"]*(asset["skin_index"] == hd)).sum(axis=1)
    base = np.asarray(asset["masks"]["skin"], bool)&np.asarray(asset["masks"]["head"], bool)&(weight >= .75)
    if any(np.asarray(groups[name]).shape != (len(p),) or np.asarray(groups[name]).dtype != np.bool_ for name in GROUPS):
        raise ValueError("Facial groups do not match asset")
    span = float(p[base, 1].max() - eye[1])
    if not math.isfinite(span) or span <= 0.:
        raise ValueError("Invalid neutral face landmarks")
    x,y,z = p.T
    # Fractions were measured on the verified neutral topology: eyebrow
    # lower edge sits above the eye; orbital and middle-brow groups excluded.
    eye_excluded = _group(groups, "left_orbital_region", "right_orbital_region",
                          "middle_brow_region", "eyes", "eye_sockets")
    brow = np.zeros(len(p), bool)
    for side in ("left", "right"):
        ex = joints[names.index(side+"_eye"),0]
        brow |= (base & groups[side+"_brow_region"] & ~eye_excluded
                 & (y > eye[1]+.1347*span) & (y < eye[1]+.2693*span)
                 & (normals[:,2] > .2) & (np.abs(x-ex) < .3078*span))
    face_excluded = _group(groups, "upper_lip", "lower_lip", "mouth_sock", "nose_region",
                           "left_orbital_region", "right_orbital_region",
                           "left_infraorbital_region", "right_infraorbital_region",
                           "eyes","eye_sockets","ears")
    mustache = (base & groups["upper_lip_region"] & ~face_excluded & (normals[:,2] > .1)
                & (y < eye[1]-.4328*span) & (y > eye[1]-.6733*span))
    # The lower-lip-region/soul-patch trial intersected the actual mouth
    # surface under extreme face-depth morphs. Keep jaw/cheek/chin only;
    # a separate soul-patch region needs its own contact-tested design.
    jaw = (base & _group(groups, "chin_region", "left_cheek_region",
                          "right_cheek_region", "left_parotid_region", "right_parotid_region")
           & ~face_excluded & (y < eye[1]-.4617*span) & (normals[:,2] > -.15)
           & ~mustache & ~groups["lower_lip_region"])
    # The upper medial cheek abuts the oral commissure. Reserve it for a
    # separate contact-tested moustache/goatee style rather than sending
    # long jaw hairs across the mouth corner under face-depth morphs.
    medial_cheek = (_group(groups,"left_cheek_region","right_cheek_region")
                    & (np.abs(x-eye[0]) < .44*span) & (y > eye[1]-.70*span))
    jaw &= ~medial_cheek
    return {"brows": brow, "jaw": jaw, "mustache": mustache}


@dataclass(frozen=True)
class FaceBinding:
    region: str
    cap: np.ndarray
    faces: np.ndarray
    neighbour: np.ndarray
    strand_ids: np.ndarray
    root_faces: np.ndarray
    barycentric: np.ndarray
    radius: np.ndarray
    area_cm2: float
    full_count: int
    source_positions_id: int
    vertex_count: int
    flow: np.ndarray


@dataclass(frozen=True)
class FacialBundle:
    positions: np.ndarray
    radii: np.ndarray
    binding: FaceBinding

    @property
    def strand_count(self):
        return len(self.positions)


def prepare_facial_binding(asset, groups, region: str, *, density=1.0, present=True):
    """None is the explicit absent state. A density change requires rebuilding."""
    if asset["manifest"].get("sourceWeightsSha256") != BODY_SHA256:
        raise ValueError("Facial groom requires the exact verified Body 4.0 asset")
    if region not in PROFILES or not math.isfinite(density) or not 0. <= density <= 1. or not isinstance(present, bool):
        raise ValueError("Invalid facial region or density")
    if not present or density == 0.:
        return None
    mask = facial_region_masks(asset, groups)[region]
    p = np.asarray(asset["positions"], dtype=np.float64)
    tris = np.asarray(asset["indices"],dtype=np.int64).reshape(-1,3)
    faces_global = tris[mask[tris].all(axis=1)]
    if not len(faces_global):
        raise ValueError("Facial region has no admitted triangles")
    cap = np.unique(faces_global)
    remap = np.full(len(p), -1, np.int64)
    remap[cap] = np.arange(len(cap))
    faces = remap[faces_global]
    c = p[cap]
    tri = c[faces]
    area = .5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    if np.any(area <= 1e-12):
        raise ValueError("Degenerate facial region triangle")
    cdf = np.cumsum(area)
    area_cm2 = float(cdf[-1]*1e4)
    edges = np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])
    edges = np.concatenate([edges,edges[:,::-1]])
    length2 = np.sum((c[edges[:,0]]-c[edges[:,1]])**2,axis=1)
    order = np.lexsort((edges[:,1],-length2,edges[:,0]))
    e = edges[order]
    unique, first = np.unique(e[:,0],return_index=True)
    if len(unique) != len(cap):
        raise ValueError("Unconnected facial vertex")
    neighbour=e[first,1]
    profile = PROFILES[region]
    full_count = int(math.floor(area_cm2 * profile["density_cm2"]+.5))
    if not 1 <= full_count <= 20_000:
        raise ValueError("Facial region native strand budget exceeded")
    all_ids=np.arange(full_count,dtype=np.int32)
    count=max(1,int(math.floor(full_count*density+.5)))
    ids=all_ids[np.argsort(_random(all_ids,0x4172B4E3))[:count]]
    root_faces=np.searchsorted(cdf,(ids+_random(ids,0x91A5D8AB))/full_count*cdf[-1],side="right").astype(np.int32)
    r=np.sqrt(_random(ids,0xB3E4A28A));t=_random(ids,0x165667B1)
    bary=np.column_stack((1.-r,r*(1.-t),r*t)).astype(np.float32)
    radius=(profile["radius"][0]+_random(ids,0xC2B2AE35)*(profile["radius"][1]-profile["radius"][0])).astype(np.float32)
    names=asset["manifest"]["jointNames"]
    joints=neutral_joint_bind(asset)
    center=(joints[names.index("left_eye")]+joints[names.index("right_eye")])*.5
    side=np.where(c[:,0]>center[0],1.,-1.)
    if region=="brows":
        # Brow head rises; lateral tail lies along the arch, not over the eye.
        q=_smooth(np.abs(c[:,0]-center[0])/.058)
        flow=np.column_stack((side*(.45+.65*q),.78-.60*q,np.full(len(cap),.05)))
    elif region=="mustache":
        flow=np.column_stack((side*.9,np.full(len(cap),-.08),np.full(len(cap),.2)))
    else:
        flow=np.column_stack((side*.08,np.full(len(cap),-1.),np.full(len(cap),.18)))
    for item in (cap,faces,neighbour,ids,root_faces,bary,radius,flow):
        item.setflags(write=False)
    return FaceBinding(region,cap,faces,neighbour,ids,root_faces,bary,radius,
                       area_cm2,full_count,id(asset["positions"]),len(p),flow)


def build_facial_strands(asset, rest, posed, binding: FaceBinding, *, length_m=None):
    """Real native roots follow expression-corrected posed skin; no collision claim."""
    if binding is None:
        return None
    b=binding
    if b.source_positions_id != id(asset["positions"]):
        raise ValueError("Facial binding belongs to a different in-memory asset")
    rest=np.asarray(rest)
    posed=np.asarray(posed)
    if rest.shape!=(b.vertex_count,3) or posed.shape!=rest.shape or not np.isfinite(rest).all() or not np.isfinite(posed).all():
        raise ValueError("Invalid facial pose")
    profile=PROFILES[b.region]
    length=profile["default_length"] if length_m is None else length_m
    if not math.isfinite(length) or not profile["length"][0]<=length<=profile["length"][1]:
        raise ValueError("Invalid facial hair length for region")
    r=rest[b.cap].astype(np.float64);p=posed[b.cap].astype(np.float64)
    rn,ru,rv=_surface_frame(r,b.faces,b.neighbour)
    pn,pu,pv=_surface_frame(p,b.faces,b.neighbour)
    rt=_unit(b.flow-rn*(b.flow*rn).sum(axis=1,keepdims=True),ru)
    tangent=_unit(pu*(rt*ru).sum(axis=1,keepdims=True)+pv*(rt*rv).sum(axis=1,keepdims=True),pu)
    u=np.linspace(0.,1.,POINTS_PER_STRAND,dtype=np.float32)
    # Facial hair lies along the local skin, then gently lifts; brow direction
    # is anatomically distinct and mustache follows lateral rather than down.
    lengths=length*(.8+.4*_random(b.cap,0xD8163841))
    if b.region=="jaw":
        # Long jaw hairs should turn with gravity rather than extend a fixed
        # local cheek tangent into the mouth. No state or collision simulation.
        path=np.empty((len(p),POINTS_PER_STRAND,3),np.float64)
        path[:,0]=p
        down=np.array([0.,-1.,0.])
        for j in range(1,POINTS_PER_STRAND):
            q=(j-.5)/(POINTS_PER_STRAND-1)
            fall=_smooth((lengths*q-.008)/.025)
            brush=_unit(tangent+pn*.18,tangent)
            direction=_unit(brush*(1.-fall[:,None])+down*fall[:,None],brush)
            path[:,j]=path[:,j-1]+direction*(lengths/(POINTS_PER_STRAND-1))[:,None]
        path=path.astype(np.float32)
    else:
        path=(p[:,None,:]+tangent[:,None,:]*lengths[:,None,None]*u[None,:,None]
              +pn[:,None,:]*lengths[:,None,None]*(.11*u+.06*u*u)[None,:,None]).astype(np.float32)
    count=len(b.strand_ids)
    points=np.empty((count,POINTS_PER_STRAND,3),np.float32)
    for start in range(0,count,BATCH_SIZE):
        stop=min(start+BATCH_SIZE,count)
        tri=b.faces[b.root_faces[start:stop]]
        segment=np.einsum("ni,nipd->npd",b.barycentric[start:stop],path[tri],optimize=True)
        root=segment[:,:1].copy()
        jitter=(.90+.20*_random(b.strand_ids[start:stop],0x9E3779B9)).astype(np.float32)
        segment=root+(segment-root)*jitter[:,None,None]
        segment[:,0]=root[:,0]
        points[start:stop]=segment
    radii=(b.radius[:,None]*(1.-.72*u[None,:]**3)).astype(np.float32)
    if not np.isfinite(points).all():
        raise ValueError("Invalid facial hair strand")
    return FacialBundle(points,radii,b)


def eyebrow_eye_clearance(asset, posed, bundle: FacialBundle) -> float:
    """Conservative sampled distance outside the posed eyeball enclosing spheres.

    This checks control points against actual eye/cornea geometry, not a
    general continuous collision guarantee or eyelid deformation solver.
    """
    if bundle.binding.region!="brows":
        raise ValueError("Eye clearance is an eyebrow-region check")
    neutral=np.asarray(asset["positions"])
    eye_mask=np.asarray(asset["masks"]["eye"],bool)|np.asarray(asset["masks"]["cornea"],bool)
    names=asset["manifest"]["jointNames"]
    joints=neutral_joint_bind(asset)
    middle=float((joints[names.index("left_eye"),0]+joints[names.index("right_eye"),0])*.5)
    points=bundle.positions.reshape(-1,3)
    margins=[]
    for side in (-1,1):
        eye=np.asarray(posed)[eye_mask&(side*(neutral[:,0]-middle)>0.)]
        center=eye.mean(axis=0)
        radius=float(np.linalg.norm(eye-center,axis=1).max())
        margins.append(float(np.min(np.linalg.norm(points-center,axis=1)-radius)))
    return min(margins)


def _triangle_hits(origins, directions, triangles, *, segment=False):
    """Bounded two-sided Möller–Trumbore centerline/ray intersection count."""
    v0=triangles[:,0]
    e1=triangles[:,1]-v0
    e2=triangles[:,2]-v0
    counts=np.empty(len(origins),dtype=np.int32)
    for start in range(0,len(origins),128):
        stop=min(start+128,len(origins))
        d=directions[start:stop,None,:]
        o=origins[start:stop,None,:]
        h=np.cross(d,e2[None,:,:])
        det=np.sum(e1[None,:,:]*h,axis=2)
        valid=np.abs(det)>1e-14
        inv=np.divide(1.,det,out=np.zeros_like(det),where=valid)
        delta=o-v0[None,:,:]
        u=inv*np.sum(delta*h,axis=2)
        q=np.cross(delta,e1[None,:,:])
        v=inv*np.sum(d*q,axis=2)
        t=inv*np.sum(e2[None,:,:]*q,axis=2)
        valid &= (u>=-1e-10)&(v>=-1e-10)&(u+v<=1.+1e-10)
        valid &= (t>=-1e-9)&(t<=1.+1e-9) if segment else t>1e-9
        counts[start:stop]=valid.sum(axis=1)
    return counts


def eyebrow_eye_surface_check(asset, posed, bundle: FacialBundle) -> dict:
    """Root-inside and control-segment intersections with actual closed cornea.

    This is a more specific geometric diagnostic than the enclosing sphere,
    which can extend beyond the true outer eye surface. It does not resolve
    finite hair radii, curve smoothing, eyelashes, skin or cloth contacts.
    """
    if bundle.binding.region!="brows":
        raise ValueError("Eye surface check is an eyebrow-region check")
    rest=np.asarray(asset["positions"])
    posed=np.asarray(posed,dtype=np.float64)
    if posed.shape!=rest.shape or not np.isfinite(posed).all():
        raise ValueError("Invalid posed eye surface")
    f_all=np.asarray(asset["parts"]["cornea"],dtype=np.int64).reshape(-1,3)
    names=asset["manifest"]["jointNames"]
    joint=neutral_joint_bind(asset)
    middle=float((joint[names.index("left_eye"),0]+joint[names.index("right_eye"),0])*.5)
    roots=bundle.positions[:,0].astype(np.float64)
    starts=bundle.positions[:,:-1].reshape(-1,3).astype(np.float64)
    ends=bundle.positions[:,1:].reshape(-1,3).astype(np.float64)
    inside=0
    crossed=0
    for side in (-1,1):
        f=f_all[(side*(rest[f_all,0]-middle)>0.).all(axis=1)]
        edges=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
        _,counts=np.unique(edges,axis=0,return_counts=True)
        if not len(f) or np.any(counts!=2):
            raise ValueError("Cornea surface is not closed")
        tri=posed[f]
        lo,hi=tri.min(axis=(0,1)),tri.max(axis=(0,1))
        # Axis-aligned bounding boxes only cull impossible intersections.
        candidates=roots[((roots>=lo)&(roots<=hi)).all(axis=1)]
        if len(candidates):
            a=_triangle_hits(candidates,np.broadcast_to([.341,.553,.761],candidates.shape),tri)%2
            b=_triangle_hits(candidates,np.broadcast_to([-.671,.411,.619],candidates.shape),tri)%2
            if not np.array_equal(a,b):
                raise ValueError("Ambiguous cornea root classification")
            inside+=int(a.sum())
        overlap=((np.maximum(starts,ends)>=lo)&(np.minimum(starts,ends)<=hi)).all(axis=1)
        if np.any(overlap):
            crossed+=int(np.count_nonzero(_triangle_hits(starts[overlap],ends[overlap]-starts[overlap],tri,segment=True)))
    return {"roots_inside":inside,"segments_intersecting":crossed,
            "enclosing_sphere_margin_m":eyebrow_eye_clearance(asset,posed,bundle)}


def oral_surface_centerline_check(asset, groups, posed, bundle: FacialBundle) -> int:
    """Count straight control-segment intersections with selected mouth/lip faces."""
    if bundle.binding.region not in {"jaw","mustache"}:
        raise ValueError("Oral surface check is a beard-region check")
    posed=np.asarray(posed,dtype=np.float64)
    if posed.shape!=(bundle.binding.vertex_count,3) or not np.isfinite(posed).all():
        raise ValueError("Invalid posed oral surface")
    f=np.asarray(asset["indices"],dtype=np.int64).reshape(-1,3)
    excluded=_group(groups,"mouth_sock","upper_lip","lower_lip")
    f=f[excluded[f].all(axis=1)]
    if not len(f):
        raise ValueError("Actual oral groups have no surface triangles")
    tri=posed[f]
    lo,hi=tri.min(axis=(0,1)),tri.max(axis=(0,1))
    start=bundle.positions[:,:-1].reshape(-1,3).astype(np.float64)
    end=bundle.positions[:,1:].reshape(-1,3).astype(np.float64)
    overlap=((np.maximum(start,end)>=lo)&(np.minimum(start,end)<=hi)).all(axis=1)
    return int(np.count_nonzero(_triangle_hits(start[overlap],end[overlap]-start[overlap],tri,segment=True)))
