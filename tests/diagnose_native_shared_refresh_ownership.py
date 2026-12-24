"""Small shared-helper lifecycle/integrity control (not an actor/contact test).
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_shared_refresh_ownership.py
"""
from pathlib import Path
import json,sys
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.hair_strands import StrandBundle
from lib.native_position_refresh_research import (make_native_refresh_object,update_native_refresh_object,drop_native_refresh_object,
                                                   purge_unused_native_refresh_groups)
import native_dense_curve_io as pr
def counts():
 return dict(objects=len(bpy.data.objects),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
initial=counts()
p=(np.arange(24,dtype=np.float32).reshape((1,8,3))-.25)*.001
r=np.linspace(.00005,.00001,8,dtype=np.float32).reshape((1,8))
old=StrandBundle(p,r,None,0)
new_p=p.copy();new_p[:,1:]*=1.5;new=StrandBundle(new_p,r,None,0)
a,ga=make_native_refresh_object("Synthetic scalp-like owner",old,"#1e1510")
b,gb=make_native_refresh_object("Synthetic face-like owner",old,"#442200")
assert ga!=gb and len(a.modifiers)==len(b.modifiers)==1
unrelated=bpy.data.node_groups.new("Unrelated user Geometry Nodes","GeometryNodeTree")
orphan=ga.copy();orphan_name=orphan.name
assert orphan.users==0
bo,br=pr.read_evaluated(b,1);aid=(a.as_pointer(),a.data.as_pointer(),ga.as_pointer());bid=(b.as_pointer(),b.data.as_pointer(),gb.as_pointer())
update_native_refresh_object(a,ga,new,"#694b36");ap,ar=pr.read_evaluated(a,1)
def bits(x,y):return np.array_equal(x.view(np.uint32),y.view(np.uint32))
assert bits(ap[:,::12],new_p) and bits(ar[:,::12],r) and (a.as_pointer(),a.data.as_pointer(),ga.as_pointer())==aid
purge_unused_native_refresh_groups()
assert bpy.data.node_groups.get(orphan_name) is None and bpy.data.node_groups.get(unrelated.name)==unrelated
# A modified geometry graph must fail closed before authored coordinates move.
setter=next(n for n in ga.nodes if n.bl_idname=="GeometryNodeSetPosition")
setter.inputs["Offset"].default_value=(.01,0.,0.)
failed=False
try:update_native_refresh_object(a,ga,old,"#1e1510")
except ValueError as e:
 assert "was edited" in str(e);failed=True
assert failed
flat=np.empty(24,np.float32);a.data.attributes["position"].data.foreach_get("vector",flat)
coords=flat.reshape(1,8,3)
direct=np.stack((coords[:,:,0],coords[:,:,2],-coords[:,:,1]),axis=-1)
assert bits(direct,new_p)
drop_native_refresh_object(a,ga);purge_unused_native_refresh_groups()
bp,rp=pr.read_evaluated(b,1)
assert bits(bp,bo) and bits(rp,br) and (b.as_pointer(),b.data.as_pointer(),gb.as_pointer())==bid
assert bpy.data.node_groups.get(unrelated.name)==unrelated
drop_native_refresh_object(b,gb);assert bpy.data.node_groups.get(unrelated.name)==unrelated
bpy.data.node_groups.remove(unrelated)
assert counts()==initial
print("SHARED_OWNER_GUARD_PASS",json.dumps(dict(owner_graphs_independent=True,edited_offset_rejected_before_geometry_write=True,
    unused_owned_group_released=True,unrelated_group_retained=True,all_resources_restored=True)),flush=True)
