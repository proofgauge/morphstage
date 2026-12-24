"""Bounded rest-meter smooth micro-furrow diagnostic; never a production import."""
from __future__ import annotations
import math
import numpy as np

MASK="MS_ResearchNormalFieldMask"
REST="MS_SkinRestMeters"
PREFIX="MS_ResearchNormalField_"
# Graham et al Table 1 and 3 paired patch moment proxy. Neither is a
# directly measured normal slope histogram; no anatomical phenotype assigned.
MICRO=((.15,.05,.88),(.15,.075,.55),(.15,.125,.60),(.10,.075,.80),(.125,.10,.90),
       (.15,.05,.60),(.175,.05,.80),(.10,.075,.50),(.10,.05,.50),(.15,.05,.75))
FILTERED=((.175,.15,.60),(.20,.125,.95),(.225,.20,.60),(.175,.125,.95),(.225,.20,.75),
          (.225,.10,.60),(.225,.20,.30),(.275,.125,.45),(.125,.05,.85),(.325,.15,.70))

def moment(v):
    a,b,w=v
    return w*a*a+(1-w)*b*b

BUDGET=min(moment(b)-moment(a) for a,b in zip(MICRO,FILTERED))
TARGET_RMS=math.sqrt(BUDGET)
SCALE=2500.       # 0.4mm nominal 3D cell coordinate pitch (ours)
WIDTH=.20        # 80um nominal wide transition (ours, not pore diameter)
MAX_SLOPE=2*TARGET_RMS # conservative bounded profile, ours
HEIGHT=MAX_SLOPE*WIDTH/SCALE/1.5  # ~9.10 um peak-to-valley, ours
# Distance to cell boundary is 1-Lipschitz in normalized coordinates.
# Smoothstep(s/w)' <= 1.5/w. This bounds the ideal identity-coordinate
# height gradient, NOT actual finite-difference shaded normal under a morph.

def apply_field(mat,mesh,w,strength=1.):
    if type(strength) not in (float,int) or not math.isfinite(strength) or not 0<=strength<=1:
        raise ValueError("Finite strength in [0,1] required")
    if strength==0:return dict(exact_noop=True,nodes_added=0)
    w=np.ascontiguousarray(w,dtype="<f4")
    if w.shape!=(len(mesh.vertices),) or not np.isfinite(w).all() or np.any((w<0)|(w>1)) or not np.any(w>0):
        raise ValueError("Verified facial vertex weights required")
    n,L=mat.node_tree.nodes,mat.node_tree.links
    b=next(x for x in n if x.type=="BSDF_PRINCIPLED")
    old=b.inputs["Normal"]
    if not old.is_linked or old.links[0].from_node.type!="BUMP":
        raise ValueError("Expected original bump source")
    old_normal=old.links[0].from_socket
    coord=next((x for x in n if x.type=="ATTRIBUTE" and x.attribute_name==REST),None)
    if coord is None or mesh.attributes.get(REST) is None or mesh.attributes.get(MASK) is None:
        raise ValueError("Existing immutable rest-meter coordinate and verified face mask required")
    m=mesh.attributes[MASK]
    if m.domain!="POINT" or m.data_type!="FLOAT":raise ValueError("Invalid research scope")
    read=np.empty(len(w),np.float32);m.data.foreach_get("value",read)
    if read.tobytes()!=w.tobytes():raise ValueError("Actual mask bytes differ")
    wet=n.get("MS_SkinWetness")
    if wet is None or wet.outputs[0].default_value!=0:
        raise ValueError("Only the original fixed dry skin is being isolated")
    if any(x.name.startswith(PREFIX) for x in n):raise ValueError("Duplicate diagnostic")
    before=len(n)
    def node(kind,name):
        x=n.new(kind);x.name=PREFIX+name;x.label="Research "+name;return x
    mask=node("ShaderNodeAttribute","Mask");mask.attribute_name=MASK
    cells=node("ShaderNodeTexVoronoi","FurrowCells")
    cells.voronoi_dimensions="3D";cells.feature="DISTANCE_TO_EDGE"
    cells.inputs["Scale"].default_value=SCALE
    cells.inputs["Randomness"].default_value=1.
    L.new(coord.outputs["Vector"],cells.inputs["Vector"])
    shape=node("ShaderNodeMapRange","SmoothFurrow")
    shape.clamp=True;shape.interpolation_type="SMOOTHSTEP"
    shape.inputs["From Min"].default_value=0.;shape.inputs["From Max"].default_value=WIDTH
    shape.inputs["To Min"].default_value=0.;shape.inputs["To Max"].default_value=1.
    L.new(cells.outputs["Distance"],shape.inputs["Value"])
    blend=node("ShaderNodeMath","Strength");blend.operation="MULTIPLY"
    blend.inputs[1].default_value=strength;L.new(mask.outputs["Fac"],blend.inputs[0])
    bump=node("ShaderNodeBump","BoundedHeight")
    bump.inputs["Distance"].default_value=HEIGHT
    L.new(blend.outputs[0],bump.inputs["Strength"])
    L.new(shape.outputs["Result"],bump.inputs["Height"])
    L.new(old_normal,bump.inputs["Normal"])
    L.new(bump.outputs["Normal"],old)
    return dict(nodes_added=len(n)-before,exact_noop=False,height_m=HEIGHT,nominal_coordinate_pitch_m=1/SCALE,
        nominal_transition_m=WIDTH/SCALE,ideal_identity_gradient_cap=MAX_SLOPE,
        measured_reflection_moment_proxy_floor=BUDGET,proxy_rms=TARGET_RMS,
        original_color_roughness_sss_ior_unchanged=True,source_mask_bytes_exact=True)
