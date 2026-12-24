"""Two-footprint explicit normal-budget transfer research (no runtime import).

The input GGX perceptual width is already a meso-scale proxy. Unresolved
variance is returned to the BRDF, never added on top of the original width.
GGX has no finite unrestricted tangent-slope variance: this is ONLY an
effective Beckmann NDF half-width-matched, isotropic second-moment surrogate.
"""
from __future__ import annotations
import math
import numpy as np

# Actual pinned prior synthetic coupon AOVs, not measured skin histograms.
FINE=0.007213079453546626
COARSE=0.000302687602294211
# Graham paired fit minimum proxy used to choose the unchanged field.
PROXY_LIMIT=0.007275
MASK="MS_ResearchNormalFieldMask"
DELTA="MS_ResearchLodRoughnessDelta"
PREFIX="MS_ResearchLod_"

def endpoint_variance(pixel_m):
    """Only two independently measured identities; no interpolation/extrapolation."""
    if type(pixel_m) not in (float,int) or not math.isfinite(pixel_m):
        raise ValueError("Finite explicit validated metric pixel footprint required")
    if pixel_m==20e-6:return FINE
    if pixel_m==400e-6:return COARSE
    raise ValueError("Unvalidated footprint: research transfer is not generic LOD")

def effective_m(r):
    """Invert main's half-width mapping; not a GGX variance."""
    r=np.asarray(r,dtype=np.float64)
    if np.any(~np.isfinite(r)) or np.any((r<=0)|(r>=1)):
        raise ValueError("Roughness outside finite matching domain")
    a=r**4
    c=(1-math.sqrt(2)*a)/(1-a)
    if np.any(~np.isfinite(c)) or np.any((c<=0)|(c>=1)):
        raise ValueError("Unsupported main NDF half width")
    return np.sqrt((1-c)/c/(math.log(2)-2*np.log(c)))

def ggx_r(m):
    m=np.asarray(m,dtype=np.float64)
    if not np.isfinite(m).all() or np.any((m<=0)|(m>=1)):
        raise ValueError("Invalid effective Beckmann width")
    lo=np.zeros_like(m);hi=np.zeros_like(m)+np.pi/2
    for _ in range(48):
        a=(lo+hi)*.5
        ratio=np.exp(-(np.tan(a)/m)**2)/np.cos(a)**4
        gt=ratio>.5
        lo=np.where(gt,a,lo);hi=np.where(gt,hi,a)
    a=(lo+hi)*.5
    return (np.sin(a)**2/(np.sqrt(2.)-np.cos(a)**2))**.25

def transfer(original,w,resolved):
    """Conserve old matching-width square proxy at fixed measured conditions.

    Interpret m_old² as including ALL explicit candidate-scale detail. Define
    m_residual²=m_old²-w²*Vfine, unresolved=w²*(Vfine - Vresolved).
    Thus m_new² = m_old² - w²*Vresolved, never larger than old.
    Squared w is a small-angle approximation to strength-scaled slope.
    """
    r=np.asarray(original,dtype=np.float64);w=np.asarray(w,dtype=np.float64)
    if r.shape!=w.shape or r.ndim!=1 or not np.isfinite(w).all() or np.any((w<0)|(w>1)) or not np.any(w>0):
        raise ValueError("Invalid verified dry source scope")
    if type(resolved) not in (float,int) or not math.isfinite(resolved) or not 0<=resolved<=FINE or not 0<FINE<=PROXY_LIMIT:
        raise ValueError("Missing bounded calibrated resolved variance")
    m=effective_m(r);total=m*m
    micro=total-w*w*FINE
    if np.any(micro<=0):raise ValueError("Insufficient old roughness budget; HOLD")
    unresolved=w*w*(FINE-resolved)
    msq=micro+unresolved
    # exact no-op outside mask, no hidden global retune
    out=ggx_r(np.sqrt(msq));out[w==0]=r[w==0]
    if np.any(out>r+1e-12) or np.any(~np.isfinite(out)):
        raise ValueError("Unexpected roughening beyond old effective width")
    re=effective_m(out)**2+w*w*resolved-total
    if np.max(np.abs(re))>1e-12:raise RuntimeError("Moment proxy did not close")
    delta=(out-r).astype("<f4");delta[w==0]=0
    return delta,dict(resolved_slope2=resolved,fine_slope2=FINE,returned_unresolved_slope2=FINE-resolved,
        max_moment_proxy_error=float(np.max(np.abs(re))),old_range=[float(r.min()),float(r.max())],
        new_range=[float(out.min()),float(out.max())],
        effective_total_proxy_minmax=[float(total.min()),float(total.max())],
        no_increase_in_old_width=True,outside_delta_zero=True)

def apply_transfer(mat,mesh,w,original,resolved,strength=1.):
    if type(strength) not in (float,int) or not math.isfinite(strength) or strength not in (0,1):
        raise ValueError("Only explicit zero/one research option")
    if strength==0:return dict(exact_noop=True,nodes_added=0)
    n,L=mat.node_tree.nodes,mat.node_tree.links
    b=next(x for x in n if x.type=="BSDF_PRINCIPLED")
    if not b.inputs["Roughness"].is_linked or not b.inputs["Normal"].is_linked or b.inputs["Normal"].links[0].from_node.name!="MS_ResearchNormalField_BoundedHeight":
        raise ValueError("Only the exact unchanged prior candidate normal field")
    wet=n.get("MS_SkinWetness")
    if wet is None or wet.outputs[0].default_value!=0:
        raise ValueError("Dry fixed fixture only")
    w=np.ascontiguousarray(w,dtype="<f4")
    mask=mesh.attributes.get(MASK)
    if mask is None or mask.domain!="POINT" or mask.data_type!="FLOAT" or len(w)!=len(mesh.vertices) or mesh.attributes.get(DELTA) is not None:
        raise ValueError("Missing scope or duplicate research attribute")
    observed=np.empty(len(w),np.float32);mask.data.foreach_get("value",observed)
    if observed.tobytes()!=w.tobytes():raise ValueError("Actual scope mismatch")
    delta,report=transfer(original,w,resolved)
    d=mesh.attributes.new(DELTA,type="FLOAT",domain="POINT");d.data.foreach_set("value",delta)
    observed=np.empty(len(w),np.float32);d.data.foreach_get("value",observed)
    if delta.tobytes()!=observed.tobytes():raise ValueError("Actual roughness attribute mismatch")
    old=b.inputs["Roughness"].links[0].from_socket
    a=n.new("ShaderNodeAttribute");a.name=PREFIX+"Delta";a.attribute_name=DELTA
    v=n.new("ShaderNodeMath");v.name=PREFIX+"Add";v.operation="ADD"
    L.new(old,v.inputs[0]);L.new(a.outputs["Fac"],v.inputs[1]);L.new(v.outputs[0],b.inputs["Roughness"])
    return dict(**report,exact_noop=False,nodes_added=2,normal_graph_unchanged=True,actual_delta_attribute_bytes_exact=True)
