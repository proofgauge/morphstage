"""Source-only dry facial skin micro-variation research. No production import.

The original regional reflectance, micro-normal bump, SSS, IOR, geometry,
and wetness response are retained. Explicit call required; strength=0 is
an exact no-op. No photographs, new textures, personal labels or assets.
"""
from __future__ import annotations

from collections import deque
import hashlib
import math
from pathlib import Path
import numpy as np

WEIGHTS_SHA="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
TRI_SHA="c858a19e18ab59247776a77d04437666640def8471dd0b4388d9349c796b9aad"
MASK_ATTR="MS_ResearchFaceMicroMask"
REST_ATTR="MS_SkinRestMeters"
REFLECT_ATTR="MS_SkinReflectance"
PREFIX="MS_ResearchMicro_"
# Ours: mild bounded trial bands in source meters, not fit to an individual.
# Noise scale is inverse-coordinate scale, NOT a measured pore wavelength.
COLOR_SCALES=(160.,420.)
ROUGH_SCALE=650.
ROUGH_AMP=.03
LAB_DIRECTIONS=(np.array([2.0,-.35,-.65]),np.array([-.2,1.4,-.5]))
MAX_LAB_CORNER=3.2
REGIONS=("forehead_region","left_brow_region","middle_brow_region","right_brow_region",
         "left_temple_region","right_temple_region","left_zygomatic_region","right_zygomatic_region",
         "nose_region","left_infraorbital_region","right_infraorbital_region","left_cheek_region",
         "right_cheek_region","left_parotid_region","right_parotid_region","upper_lip_region",
         "lower_lip_region","chin_region")
EXCLUDE=("left_orbital_region","right_orbital_region","eye_sockets","eye_interiors","eye_exteriors",
         "mouth_sock","upper_lip","lower_lip","teeth","gums","tongue","ears")
WHITE=np.array([.95047,1.,1.08883])
RGB_XYZ=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])
XYZ_RGB=np.linalg.inv(RGB_XYZ)
DELTA=6/29


def digest(x):
    return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()


def linear_to_lab(rgb):
    xyz=(RGB_XYZ@rgb)/WHITE
    f=np.where(xyz>DELTA**3,np.cbrt(xyz),xyz/(3*DELTA**2)+4/29)
    return np.array([116*f[1]-16,500*(f[0]-f[1]),200*(f[1]-f[2])])


def lab_to_linear(lab):
    l,a,b=lab;fy=(l+16)/116;f=np.array([fy+a/500,fy,fy-b/200])
    xyz=np.where(f>DELTA,f**3,3*DELTA**2*(f-4/29))*WHITE
    return XYZ_RGB@xyz


def color_vectors(base):
    """Symmetric zero-centered *linear* deltas around the user's base.

    These are artist-limited directions in D65 Lab, not melanin/hemoglobin
    amounts, a spectral fit, or biological age/ethnicity selection.
    Check all combinations of independently bounded signed fields. Shrink
    the entire variation span to stay in gamut and below our Lab bound.
    """
    base=np.asarray(base,np.float64)
    if base.shape!=(3,) or not np.isfinite(base).all() or np.any((base<0)|(base>1)):
        raise ValueError("Finite original linear RGB required")
    lab=linear_to_lab(base)
    d=np.array([(lab_to_linear(lab+v)-lab_to_linear(lab-v))*.5 for v in LAB_DIRECTIONS])
    signs=np.array([(a,b) for a in (-1.,1.) for b in (-1.,1.)])
    perturb=signs@d
    def feasible(q):
        c=base[None,:]+q*perturb
        if np.any((c<0)|(c>1)):return False
        # No hard clipping or hidden global brightness shift.
        return max(np.linalg.norm(linear_to_lab(x)-lab) for x in c)<=MAX_LAB_CORNER
    lo,hi=0.,1.
    if feasible(1.):lo=1.
    else:
        for _ in range(48):
            mid=(lo+hi)*.5
            if feasible(mid):lo=mid
            else:hi=mid
    d*=lo
    corners=base[None,:]+signs@d
    assert np.all((corners>=0)&(corners<=1))
    return d,dict(gamut_scale=lo,corner_linear_min=corners.min(0).tolist(),
        corner_linear_max=corners.max(0).tolist(),
        max_corner_delta_e76=float(max(np.linalg.norm(linear_to_lab(x)-lab) for x in corners)),
        center_exact_linear=bool(np.array_equal(base+(0*d).sum(0),base)))


def facial_weight(weights,asset):
    """Official face exterior only, feather inward, preserve mixed faces."""
    with Path(weights).open("rb") as h:
        if hashlib.file_digest(h,"sha256").hexdigest()!=WEIGHTS_SHA:
            raise ValueError("Use verified official local GNM source")
        h.seek(0)
        with np.load(h,allow_pickle=False) as z:
            names=z["vertex_group_names"].tolist();groups=z["vertex_groups"]
            tri=np.ascontiguousarray(z["triangles"].reshape(-1,3),dtype="<u4")
    if groups.shape!=(53,37105) or len(set(names))!=53 or tri.shape!=(74000,3) or digest(tri)!=TRI_SHA:
        raise ValueError("Unexpected official GNM source")
    if asset["manifest"].get("sourceWeightsSha256")!=WEIGHTS_SHA or digest(np.asarray(asset["indices"],dtype="<u4").reshape(-1,3))!=TRI_SHA:
        raise ValueError("Unexpected actual runtime source/topology")
    def mask(name):
        v=groups[names.index(name)]
        if not np.all((v==0)|(v==1)):raise ValueError("Original source mask is not binary")
        return v.astype(bool)
    head,skin=mask("head"),mask("skin")
    if not np.array_equal(head,asset["masks"]["head"]) or not np.array_equal(skin,asset["masks"]["skin"]):
        raise ValueError("Mismatch to runtime source skin/head")
    region=np.logical_or.reduce([mask(n) for n in REGIONS])
    excluded=np.logical_or.reduce([mask(n) for n in EXCLUDE])
    eligible=head&skin&mask("skin_exterior")&region&~excluded
    full=eligible[tri].all(1);mixed=eligible[tri].any(1)&~full
    rim=np.unique(tri[mixed][eligible[tri[mixed]]])
    t=tri[full];edges=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=0),axis=1),axis=0)
    adj={int(i):[] for i in np.flatnonzero(eligible)}
    for i,j in edges:adj[int(i)].append(int(j));adj[int(j)].append(int(i))
    rings=np.full(len(eligible),-1,np.int16);rings[rim]=0;q=deque(map(int,rim))
    while q:
        i=q.popleft()
        for j in adj[i]:
            if rings[j]<0:rings[j]=rings[i]+1;q.append(j)
    w=np.clip(rings.astype(np.float32)/3,0,1);w=w*w*(3-2*w);w[~eligible]=0
    if not np.isfinite(w).all() or not np.any(w>0) or np.any(w[tri[~full]]>0) or np.any(w[~eligible]>0):
        raise ValueError("Invalid material feather scope")
    assert not np.any(w[excluded]>0)
    return w,dict(eligible_vertices=int(eligible.sum()),positive_vertices=int((w>0).sum()),
                  full_triangles=int(full.sum()),mixed_triangles=int(mixed.sum()),
                  excluded_positive_vertices=0,mixed_or_outside_positive_triangles=0)


def apply_variation(mat,mesh,w,strength=1.0):
    """Explicit node research only; caller should pass a material copy."""
    if type(strength) not in (float,int) or not math.isfinite(strength) or not 0<=strength<=1:
        raise ValueError("Strength must be finite and in [0,1]")
    if strength==0:return {"strength":0,"nodes_added":0,"exact_noop":True}
    n,L=mat.node_tree.nodes,mat.node_tree.links
    b=next(x for x in n if x.type=="BSDF_PRINCIPLED")
    if b.inputs["Base Color"].is_linked or not b.inputs["Roughness"].is_linked:
        raise ValueError("Unexpected source skin graph")
    oldrough=b.inputs["Roughness"].links[0].from_node
    if oldrough.type!="MATH" or oldrough.operation!="MULTIPLY" or not oldrough.inputs[0].is_linked or not oldrough.inputs[1].is_linked:
        raise ValueError("Unexpected existing dry-roughness / wet-factor graph")
    dry_socket=oldrough.inputs[0].links[0].from_socket
    sep=dry_socket.node
    if sep.type!="SEPXYZ" or dry_socket.name!="X" or not sep.inputs[0].is_linked or sep.inputs[0].links[0].from_node.attribute_name!=REFLECT_ATTR:
        raise ValueError("Unexpected existing official dry attribute")
    wet=n.get("MS_SkinWetness")
    if wet is None or wet.outputs[0].default_value!=0:
        raise ValueError("Only the fixed dry portrait research fixture")
    if any(x.name.startswith(PREFIX) for x in n) or mesh.attributes.get(MASK_ATTR) is not None:
        raise ValueError("Research option already bound; avoid duplicate graphs")
    rest=next((x for x in n if x.type=="ATTRIBUTE" and x.attribute_name==REST_ATTR),None)
    if rest is None or mesh.attributes.get(REST_ATTR) is None:
        raise ValueError("Missing original rest-meter coordinate field")
    w=np.ascontiguousarray(w,dtype="<f4")
    if w.shape!=(len(mesh.vertices),) or not np.isfinite(w).all() or np.any((w<0)|(w>1)):
        raise ValueError("Invalid verified source facial weight")
    base=np.array(tuple(b.inputs["Base Color"].default_value)[:3],np.float64)
    delta,c_report=color_vectors(base)
    source=mesh.attributes.get(REFLECT_ATTR)
    original=np.empty(len(mesh.vertices)*3,np.float32)
    source.data.foreach_get("vector",original)
    dr=original.reshape(-1,3)[:,0]
    if float(dr.min())-ROUGH_AMP<0 or float(dr.max())+ROUGH_AMP>1:
        raise ValueError("Unexpected roughness range")
    before=len(n)
    attr=mesh.attributes.new(MASK_ATTR,type="FLOAT",domain="POINT")
    attr.data.foreach_set("value",w)
    read=np.empty(len(w),np.float32);attr.data.foreach_get("value",read)
    if read.tobytes()!=w.tobytes():raise RuntimeError("Actual material scope readback differs")
    def node(kind,name):
        x=n.new(kind);x.name=PREFIX+name;x.label="Research: "+name;return x
    m=node("ShaderNodeAttribute","Mask");m.attribute_name=MASK_ATTR
    def signed(name,scale):
        x=node("ShaderNodeTexNoise",name);x.noise_dimensions="3D"
        x.inputs["Scale"].default_value=scale;x.inputs["Detail"].default_value=1.
        x.inputs["Roughness"].default_value=.5
        L.new(rest.outputs["Vector"],x.inputs["Vector"])
        a=node("ShaderNodeMath",name+"_Signed");a.operation="MULTIPLY_ADD"
        a.inputs[1].default_value=2.;a.inputs[2].default_value=-1.;L.new(x.outputs["Fac"],a.inputs[0])
        b1=node("ShaderNodeMath",name+"_Masked");b1.operation="MULTIPLY";L.new(a.outputs[0],b1.inputs[0]);L.new(m.outputs["Fac"],b1.inputs[1])
        return b1.outputs[0]
    # Existing roughness source and wet-factor node remain. Modulation occurs
    # only before that wet multiplicative factor and is limited in dry state.
    rd=node("ShaderNodeMath","RoughAmplitude");rd.operation="MULTIPLY";rd.inputs[1].default_value=ROUGH_AMP*strength
    L.new(signed("RoughField",ROUGH_SCALE),rd.inputs[0])
    ra=node("ShaderNodeMath","DryRoughAdd");ra.operation="ADD"
    L.new(dry_socket,ra.inputs[0]);L.new(rd.outputs[0],ra.inputs[1]);L.new(ra.outputs[0],oldrough.inputs[0])
    def vfield(name,scale,vec):
        v=node("ShaderNodeVectorMath",name+"_LinearDelta");v.operation="SCALE"
        v.inputs[0].default_value=tuple(vec*strength)
        L.new(signed(name,scale),v.inputs["Scale"])
        return v.outputs["Vector"]
    ca=node("ShaderNodeVectorMath","ColorAdd1");ca.operation="ADD";ca.inputs[0].default_value=tuple(base)
    L.new(vfield("ColorBand1",COLOR_SCALES[0],delta[0]),ca.inputs[1])
    cb=node("ShaderNodeVectorMath","ColorAdd2");cb.operation="ADD"
    L.new(ca.outputs["Vector"],cb.inputs[0]);L.new(vfield("ColorBand2",COLOR_SCALES[1],delta[1]),cb.inputs[1])
    L.new(cb.outputs["Vector"],b.inputs["Base Color"])
    return dict(strength=strength,nodes_added=len(n)-before,source_mask_bytes_exact=True,
                original_dry_bounds=[float(dr.min()),float(dr.max())],theoretical_dry_bounds=[float(dr.min())-ROUGH_AMP*strength,float(dr.max())+ROUGH_AMP*strength],
                color_corner_report=c_report)
