"""Reproduce the v4.3.2 stale cache and test the one persistent position writer.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_position_refresh_synthetic.py
"""
from pathlib import Path
import sys
import numpy as np
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.facial_position_refresh_research import attach_position_refresh
import native_dense_curve_io as pr
def bit(a,b):
 return np.array_equal(a.astype(np.float32).view(np.uint32),b.astype(np.float32).view(np.uint32))
def make(name,p,refresh=False):
 d=bpy.data.hair_curves.new(name);d.add_curves([8]);o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o)
 r=d.attributes.new("radius","FLOAT","POINT");r.data.foreach_set("value",np.linspace(.00005,.00001,8,dtype=np.float32))
 d.attributes["position"].data.foreach_set("vector",p.ravel());d.update_tag()
 if refresh:attach_position_refresh(o)
 return o
def update(o,p):
 d=o.data;d.attributes["position"].data.foreach_set("vector",p.ravel());d.update_tag()
 o.update_tag(refresh={"DATA"});bpy.context.view_layer.update()
p=(np.arange(8*3,dtype=np.float32).reshape((8,3))-.25)*.001
candidate=make("modified",p,True);base=make("negative control",p)
op,dp=int(candidate.as_pointer()),int(candidate.data.as_pointer())
x0,r0=pr.read_evaluated(candidate,1);xx0,rr0=pr.read_evaluated(base,1)
assert bit(x0,xx0) and bit(r0,rr0)
p[1:]*=1.5
update(base,p);xx_stale,rr_stale=pr.read_evaluated(base,1)
want=np.stack((p[:,0],p[:,2],-p[:,1]),axis=-1)
assert not bit(xx_stale[:,::12],want[None]) and bit(xx_stale,xx0)
print("OBJECT_DATA_STILL_STALE",float(np.max(np.abs(xx_stale[:,::12]-want[None]))),flush=True)
update(candidate,p);x1,r1=pr.read_evaluated(candidate,1)
fresh=make("fresh independent oracle",p);xx1,rr1=pr.read_evaluated(fresh,1)
assert bit(x1[:,::12],want[None]) and not bit(x1,x0)
assert bit(x1,xx1) and bit(r1,rr1) and bit(r0,r1)
assert int(candidate.as_pointer())==op and int(candidate.data.as_pointer())==dp and len(candidate.modifiers)==1
update(candidate,p);x2,r2=pr.read_evaluated(candidate,1)
assert bit(x1,x2) and bit(r1,r2) and len(candidate.modifiers)==1
print("SYNTHETIC_POSITION_REFRESH_PASS",flush=True)
