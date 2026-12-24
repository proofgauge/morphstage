"""Local actual optical attribute and shader graph readback, no render."""
from pathlib import Path
import argparse
import sys
import numpy as np
import bpy

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_io import load_gnm_asset
from lib.gnm_scene import _make_mesh
from lib.materials import principled,hex_to_rgb,srgb_linear
from lib.eye_materials import eye_material_indices
from lib.eye_optical_material import install_continuous_eye_material
from lib.eye_optics import expanded_eye_directions, optical_cos_edges


def run(pack):
    a=load_gnm_asset(pack)
    if "eye_optics" not in a:raise ValueError("Optional local pack required")
    m=[principled("Audit_Eye","#f4f1ea",.18,0.,.05),
       principled("Audit_Iris","#3d5c4a",.22,0.,0.),
       principled("Audit_Pupil","#050505",.28,0.,0.)]
    for material,color in zip(m,("#f4f1ea","#3d5c4a","#050505")):
        n=next(n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        n.inputs["Base Color"].default_value=(*srgb_linear(hex_to_rgb(color)),1.)
    obj=_make_mesh("VerifiedEye",a["positions"],a["parts"]["eye"],m[0])
    obj.data.materials.append(m[1]);obj.data.materials.append(m[2])
    labels=eye_material_indices(a["parts"]["eye"],a["masks"]["iris"],a["masks"]["pupil"])
    for poly,label in zip(obj.data.polygons,labels,strict=True):poly.material_index=int(label)
    def coords():
        v=np.empty(len(obj.data.vertices)*3,np.float32)
        obj.data.vertices.foreach_get("co",v)
        i=np.empty(len(obj.data.polygons)*3,np.int32)
        obj.data.polygons.foreach_get("vertices",i)
        return v,i
    before=coords()
    install_continuous_eye_material(obj,a)
    after=coords()
    assert all(np.array_equal(x,y) for x,y in zip(before,after))
    assert len(obj.data.materials)==4 and all(obj.data.materials[i] is x for i,x in enumerate(m))
    assert all(p.material_index==3 for p in obj.data.polygons)
    attr=np.empty(len(obj.data.vertices)*3,np.float32)
    obj.data.attributes["MS_EyeLocalOptical"].data.foreach_get("vector",attr)
    assert np.array_equal(attr,expanded_eye_directions(a["eye_optics"],a["masks"]).ravel())
    nodes=obj.data.materials[3].node_tree.nodes
    maps=[n for n in nodes if n.type=="MAP_RANGE"]
    expected=optical_cos_edges(a["eye_optics"]["angles"])
    got=np.array([[n.inputs["From Min"].default_value,n.inputs["From Max"].default_value] for n in maps],np.float32)
    assert np.array_equal(got,expected) and all(n.clamp and n.interpolation_type=="SMOOTHERSTEP" for n in maps)
    new=[n for n in nodes if n.type=="BSDF_PRINCIPLED"]
    for orig,dst in zip(m,new,strict=True):
        source=next(n for n in orig.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        for key in ("Base Color","Roughness","Metallic","Subsurface Weight"):
            if key in source.inputs and key in dst.inputs:
                assert np.array_equal(source.inputs[key].default_value,dst.inputs[key].default_value)
    print("PASS: source eye topology and positions byte-identical, actual Blender optical attribute/cos bounds and original BSDF endpoints exactly retained.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("pack",type=Path);run(p.parse_args().pack)
