"""Research only: scale-aware, normalized two-lobe sensitivity.
One candidate, derived after actual old bump slope measurement.
No geometry, noise/bump amplitude, existing skin inputs, or runtime changes.
"""
from __future__ import annotations
import math
import numpy as np

# Graham et al. 2013 Table 2, mesoscale two-lobe fits, two subjects x
# forehead/temple/cheek/nose/chin. Pool *ratios and weights* only, never
# assign either subject or their skin color to the fixture.
MESO=np.array([[.25,.125,.85],[.225,.125,.8],[.275,.2,.6],[.175,.1,.65],[.25,.15,.35],
               [.25,.125,.8],[.225,.15,.7],[.225,.15,.5],[.15,.075,.8],[.3,.225,.15]])
K=float(np.mean(MESO[:,1]/MESO[:,0]))
W=float(np.mean(MESO[:,2]))
ATTR="MS_ResearchScaleLobes"
MASK="MS_ResearchScaleMask"
PREFIX="MS_ResearchLobe_"

def beckmann_from_ggx_halfwidth(r):
    """Invert main's exact NDF half-width matching, not GGX variance."""
    r=np.asarray(r,dtype=np.float64);a=r**4
    c=(1-math.sqrt(2)*a)/(1-a)
    if np.any(~np.isfinite(c)) or np.any((c<=0)|(c>=1)):
        raise ValueError("Unsupported original perceptual roughness")
    m=np.sqrt((1-c)/c/(math.log(2)-2*np.log(c)))
    return m

def ggx_halfwidth_from_beckmann(m):
    """Same 48-iteration half-width relation as current main, vectorized."""
    m=np.asarray(m,dtype=np.float64)
    if not np.isfinite(m).all() or np.any((m<=0)|(m>=1)):
        raise ValueError("Invalid effective Beckmann slope width")
    lo=np.zeros_like(m);hi=np.zeros_like(m)+np.pi/2
    for _ in range(48):
        a=(lo+hi)*.5
        ratio=np.exp(-(np.tan(a)/m)**2)/np.cos(a)**4
        gt=ratio>.5
        lo=np.where(gt,a,lo);hi=np.where(gt,hi,a)
    a=(lo+hi)*.5
    alpha2=np.sin(a)**2/(np.sqrt(2.)-np.cos(a)**2)
    return alpha2**.25

def lobe_attributes(dry,w,bump_slope2):
    """One bounded proxy: preserve original Beckmann slope second moment
    after subtracting measured local bump slope-square, then pool the
    mesoscale two-lobe *relative* shapes. Not a GGX moment match (GGX
    has unbounded slope variance), not an exact convolution/deconvolution,
    and not a measured person's BRDF. Fail rather than clip unfit data.
    """
    dry=np.asarray(dry,dtype=np.float64);w=np.asarray(w,dtype=np.float64)
    if dry.ndim!=1 or w.shape!=dry.shape or not np.isfinite(w).all() or np.any((w<0)|(w>1)):
        raise ValueError("Invalid original face support")
    if not math.isfinite(bump_slope2) or bump_slope2<0:raise ValueError("Need actual finite bump slope-square estimate")
    m=beckmann_from_ggx_halfwidth(dry)
    active=w>0
    if not np.any(active):raise ValueError("Empty measurement support")
    # Only derive candidate in source mask; outside is original closure anyway.
    # No arbitrary global roughness retune or increased bump to reach a target.
    if np.any(m[active]**2<=bump_slope2):raise ValueError("Measured slope-square exhausts original Beckmann proxy; HOLD")
    mr=np.sqrt(np.maximum(m*m-bump_slope2,0))
    b=m.copy();n=m.copy()
    b[active]=mr[active]/math.sqrt(W+(1-W)*K*K);n[active]=K*b[active]
    if np.any((b<=0)|(b>=1)|(n<=0)|(n>=1)):raise ValueError("Invalid lobe width; HOLD")
    err=np.max(np.abs((W*b[active]**2+(1-W)*n[active]**2+bump_slope2)-m[active]**2))
    if err>1e-12:raise RuntimeError("Moment proxy changed")
    broad=ggx_halfwidth_from_beckmann(b);narrow=ggx_halfwidth_from_beckmann(n)
    out=np.zeros((len(dry),3),dtype=np.float32)
    out[:,0]=broad;out[:,1]=narrow
    assert np.isfinite(out).all()
    rng=lambda x:[float(x[active].min()),float(x[active].max())]
    return out,dict(pooled_meso_relative_width=K,broad_weight=W,narrow_weight=1-W,
        original_effective_beckmann_m_range=rng(m),bump_slope2=float(bump_slope2),
        approximate_bump_fraction_of_original_m2_range=rng(bump_slope2/(m*m)),
        broad_m_range=rng(b),narrow_m_range=rng(n),broad_ggx_perceptual_range=rng(broad),
        narrow_ggx_perceptual_range=rng(narrow),max_beckmann_proxy_moment_error=float(err))

def apply_lobes(mat,mesh,w,bump_slope2,strength=1.):
    """One independent candidate on copied fixed dry portrait material."""
    if type(strength) not in (int,float) or not math.isfinite(strength) or not 0<=strength<=1:
        raise ValueError("Finite [0,1] explicit research strength required")
    if strength==0:return {"exact_noop":True,"nodes_added":0}
    if mesh.attributes.get(ATTR) is not None or mesh.attributes.get(MASK) is None:
        raise ValueError("Unexpected duplicate or missing exact source measurement mask")
    n,L=mat.node_tree.nodes,mat.node_tree.links
    b=next(x for x in n if x.type=="BSDF_PRINCIPLED")
    wet=n.get("MS_SkinWetness")
    if wet is None or wet.outputs[0].default_value!=0 or not b.inputs["Normal"].is_linked or not b.inputs["Roughness"].is_linked:
        raise ValueError("Only the validated existing dry bump/BRDF graph")
    orig_norm=b.inputs["Normal"].links[0].from_socket
    if orig_norm.node.type!="BUMP":raise ValueError("Expected original Bump, not arbitrary normal")
    output=next(x for x in n if x.type=="OUTPUT_MATERIAL")
    if not output.inputs["Surface"].is_linked or output.inputs["Surface"].links[0].from_node!=b:
        raise ValueError("Expected original single Principled surface")
    a=mesh.attributes.get("MS_SkinReflectance")
    v=np.empty(len(mesh.vertices)*3,np.float32);a.data.foreach_get("vector",v);dry=v.reshape(-1,3)[:,0]
    values,report=lobe_attributes(dry,w,bump_slope2)
    attr=mesh.attributes.new(ATTR,type="FLOAT_VECTOR",domain="POINT")
    attr.data.foreach_set("vector",values.ravel())
    read=np.empty(values.size,np.float32);attr.data.foreach_get("vector",read)
    if read.tobytes()!=values.tobytes():raise RuntimeError("Actual lobe attr differs")
    before=len(n)
    def new(kind,label):
        x=n.new(kind);x.name=PREFIX+label;x.label="Research "+label;return x
    def clone(label,rough):
        clone=new("ShaderNodeBsdfPrincipled",label)
        for k in ("distribution","subsurface_method"):
            if hasattr(b,k):setattr(clone,k,getattr(b,k))
        if len(clone.inputs)!=len(b.inputs):raise RuntimeError("Unexpected copied Principled input layout")
        for x,y in zip(b.inputs,clone.inputs):
            if x.name!=y.name or x.type!=y.type:raise RuntimeError("Mismatched Principled socket")
            if hasattr(x,"default_value"):y.default_value=x.default_value
            if x.is_linked:L.new(x.links[0].from_socket,y)
        L.new(rough,clone.inputs["Roughness"])
        assert clone.inputs["Normal"].links[0].from_socket==orig_norm
        return clone
    A=new("ShaderNodeAttribute","Lobes");A.attribute_name=ATTR
    sep=new("ShaderNodeSeparateXYZ","Split");L.new(A.outputs["Vector"],sep.inputs[0])
    broad=clone("Broad",sep.outputs["X"]);narrow=clone("Narrow",sep.outputs["Y"])
    mix=new("ShaderNodeMixShader","ConvexBRDF");mix.inputs[0].default_value=1-W
    L.new(broad.outputs["BSDF"],mix.inputs[1]);L.new(narrow.outputs["BSDF"],mix.inputs[2])
    mask=new("ShaderNodeAttribute","Scope");mask.attribute_name=MASK
    strength_node=new("ShaderNodeMath","Strength");strength_node.operation="MULTIPLY";strength_node.inputs[1].default_value=strength
    L.new(mask.outputs["Fac"],strength_node.inputs[0])
    outer=new("ShaderNodeMixShader","BoundedFace");L.new(strength_node.outputs[0],outer.inputs[0])
    L.new(b.outputs["BSDF"],outer.inputs[1]);L.new(mix.outputs[0],outer.inputs[2]);L.new(outer.outputs[0],output.inputs["Surface"])
    report.update(nodes_added=len(n)-before,lobe_attribute_exact=True,
        shared_original_bump=True,original_payload_except_surface_link_unchanged=True,strength=strength)
    return report
