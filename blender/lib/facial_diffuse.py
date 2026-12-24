"""Bounded anatomical diffuse-ratio proxy, not measured per-person skin."""
from __future__ import annotations
import numpy as np

DIFFUSE_RATIO_ATTR = "MS_SkinDiffuseRatio"
DIFFUSE_COLOR_NODE = "MS_SkinAuthoredDiffuse"

def diffuse_ratio(positions, skin_indices, head, skin):
    p=np.asarray(positions,dtype=np.float64)
    f=np.asarray(skin_indices,dtype=np.int64).reshape(-1,3)
    h=np.asarray(head,bool); s=np.asarray(skin,bool)
    if p.ndim!=2 or p.shape[1]!=3 or h.shape!=(len(p),) or s.shape!=h.shape or not np.isfinite(p).all():
        raise ValueError("Invalid neutral geometry")
    if not len(f) or f.min()<0 or f.max()>=len(p):
        raise ValueError("Invalid skin triangles")
    mask=h&s
    def zone(center,scale):
        d=(p-np.asarray(center))/np.asarray(scale)
        return np.exp(-.5*np.sum(d*d,axis=1))
    # Artist proxy in the fixed GNM neutral metric space. No image, copied
    # color map, inferred identity or painted shadow. A smooth oral/eye/
    # cheek field, bounded and normalized to the user's selected skin color.
    lip=zone((0,1.533,.146),(.024,.008,.013))
    eye=np.minimum(1.,zone((-.032,1.604,.117),(.015,.013,.018))+zone((.032,1.604,.117),(.015,.013,.018)))
    cheek=np.minimum(1.,zone((-.058,1.568,.106),(.024,.025,.028))+zone((.058,1.568,.106),(.024,.025,.028)))
    ratio=1.+lip[:,None]*np.array([-.055,-.19,-.13])+eye[:,None]*np.array([-.04,-.065,-.04])+cheek[:,None]*np.array([.055,-.025,-.035])
    q=p[f]
    area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*.5
    weight=np.zeros(len(p))
    np.add.at(weight,f.ravel(),np.repeat(area/3,3))
    weight[~mask]=0
    total=weight.sum()
    if not np.isfinite(total) or total<=0: raise ValueError("Head skin surface area required")
    mean=(ratio*weight[:,None]).sum(0)/total
    ratio[mask]/=mean
    ratio[~mask]=1.
    if not np.isfinite(ratio).all() or ratio.min()<=.70 or ratio.max()>=1.4:
        raise ValueError("Diffuse ratio out of validated bounds")
    return ratio.astype(np.float32)

def bind_facial_diffuse(obj,mat,asset):
    import bpy  # actual point attribute and physically shaded color
    ratio=diffuse_ratio(asset['positions'],asset['parts']['skin'],asset['masks']['head'],asset['masks']['skin'])
    attr=obj.data.attributes.new(name=DIFFUSE_RATIO_ATTR,type="FLOAT_VECTOR",domain="POINT")
    attr.data.foreach_set("vector",np.ascontiguousarray(ratio).ravel())
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    bsdf=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    if bsdf.inputs["Base Color"].is_linked:raise ValueError("Unexpected prelinked skin color")
    rgb=nodes.new("ShaderNodeRGB");rgb.name=DIFFUSE_COLOR_NODE
    rgb.outputs[0].default_value=tuple(bsdf.inputs["Base Color"].default_value)
    node=nodes.new("ShaderNodeAttribute");node.attribute_name=DIFFUSE_RATIO_ATTR
    multiply=nodes.new("ShaderNodeVectorMath");multiply.operation="MULTIPLY"
    links.new(rgb.outputs[0],multiply.inputs[0])
    links.new(node.outputs["Vector"],multiply.inputs[1])
    links.new(multiply.outputs["Vector"],bsdf.inputs["Base Color"])
