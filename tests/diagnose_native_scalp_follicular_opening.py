"""Explicit local scalp pore geometry: fixed three actual native strands.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_scalp_follicular_opening.py -- FORMAL_PACK
"""
from pathlib import Path
from dataclasses import replace
import inspect,hashlib,json,sys
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,hair_rest_comb as hc
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import prepare_scalp_binding,_random,POINTS_PER_STRAND
from lib.hair_groom import _unit
from lib.hair_follicle_opening_research import make_opening,first_span_disk_witness,TOP_RADIUS,LOW_RADIUS,DEPTH,SEGMENTS
from lib.native_position_refresh_research import make_native_refresh_object,update_native_refresh_object,drop_native_refresh_object
import native_dense_curve_io as pr
import native_continuous_clearance as continuous
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=1:raise ValueError("Pass authorized official local pack")
pack=Path(args[0]);assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);groups=a["facial_groom_groups"];assert len(groups)==21;character._ASSET=a
s=load_scene(ROOT/"presets"/"athletic_walk.json");assert s["animation"]["clip"]=="walk_cycle"
s["render"].update(engine="cycles",format="png_seq",device="CPU")
s["character"].update(hair="short_textured",hair_present=True,hair_density=.5,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",
 facial_groom_detail="native_strands",beard="full")
for reg,(length,color) in {"brows":(.008,"#694B36"),"jaw":(.025,"#6A523F"),"mustache":(.015,"#9B8069")}.items():
 s["character"]["facial_"+reg]=dict(length_m=length,color=color,density=1.,present=True)
s=validate_scene_dict(s)
expected_body=("f05f8927db0232fcc04fc0c3a440b03abd3ff30bc3bab64c6c974cf233ec2ae0",
 "cd9b6d7c8046e93b470060b9f56cdd325f6a0d4c510563cfea7dee4947a45210",
 "52f89a9bcd3a0cd8612397ba69fe8c9d89e43da59f6394931225eaa390f9c022",
 "2058ea42e640a58e4a8c93a085daddda9fe28aa65ef8857e312d4ab099c0b3eb")

# Distances remain physical: no 2r exclusion in NEW explicit-geometry test.
# Old strict native gate is run and recorded unchanged against original skin.
def norm(x):return np.linalg.norm(x,axis=-1)
def bits(a,b):
 return np.array_equal(np.ascontiguousarray(a,np.float32).view(np.uint32),np.ascontiguousarray(b,np.float32).view(np.uint32))
def digest(x):return hashlib.sha256(np.ascontiguousarray(x,dtype="<f4").tobytes()).hexdigest()
def as_model(tri):
 tri=np.asarray(tri,np.float64);verts=tri.reshape(-1,3);faces=np.arange(len(verts),dtype=np.int64).reshape(-1,3)
 mask=np.ones(len(verts),bool)
 return continuous.ActualTriangles(dict(indices=faces.ravel(),masks={"head":mask,"skin":mask}),verts)
def evaluate_full(T,points,radii):
 p=np.asarray(points,float);r=np.asarray(radii,float)
 assert p.ndim==2 and p.shape[1]==3 and r.shape==(len(p),) and np.all(norm(np.diff(p,axis=0))>1e-8)
 ar=np.r_[0.,np.cumsum(norm(np.diff(p,axis=0)))]
 tags={"safe":0,"uncertain":1,"collision":2};counts=np.zeros(3,int);center=np.zeros(3,int)
 intersections=0;events=[];worst=None
 for j in range(1,len(p)):
  tag,t,gap=T.span(p[j-1],p[j],r[j-1],r[j]);counts[tags[tag]]+=1
  ct,_,_=T.span(p[j-1],p[j],0.,0.);center[tags[ct]]+=1
  h=T.root_hits(p[j-1],p[j]);intersections+=int(bool(h))
  if tag!="safe":
   s=float(ar[j-1]+(0. if t is None else t)*(ar[j]-ar[j-1]))
   event=dict(span=j,arc_um=s*1e6,gap_um=None if gap is None else gap*1e6,tag=tag)
   events.append(event)
   if gap is not None and (worst is None or event["gap_um"]<worst["gap_um"]):worst=event
 return dict(radius_spans=counts.tolist(),center_spans=center.tolist(),centerline_intersection_spans=intersections,
  events=events,worst=worst,HOLD=bool(counts[1] or counts[2] or center[1] or center[2] or intersections))
def joined(op):return np.concatenate((op.surface,op.wall,op.bottom),axis=0)
# Independent analytic cases: explicit opening permits vertical exit, not
# shallow shaft wider than ostium, re-entry, wall/base crossing, or other skin.
t0=np.asarray([[-.001,-.001,0.],[.001,-.001,0.],[0.,.001,0.]])
p0=np.zeros(3);synthetic=make_opening(t0,p0)
S=as_model(joined(synthetic))
vert=np.array([[0.,0.,0.],[0.,0.,.0002],[0.,0.,.001]])
r=np.full(len(vert),40.e-6)
clear=evaluate_full(S,vert,r);assert not clear["HOLD"]
shallow=np.array([[0.,0.,0.],[.0005,0.,.0005*np.tan(np.radians(5.))]])
sh=evaluate_full(S,shallow,np.full(2,40.e-6));assert sh["HOLD"] and sh["radius_spans"][2]>0
synth_oriented_witness=first_span_disk_witness(t0,synthetic,shallow,np.full(2,40.e-6))
assert synth_oriented_witness is not None and first_span_disk_witness(t0,synthetic,vert,r) is None
returning=np.array([[0.,0.,0.],[0.,0.,.00015],[.0003,0.,.0001],[.0003,0.,-.0001]])
reentry=evaluate_full(S,returning,np.full(4,40.e-6));assert reentry["HOLD"] and reentry["centerline_intersection_spans"]>0
into_bottom=np.array([[0.,0.,0.],[0.,0.,-.0004]])
bot=evaluate_full(S,into_bottom,np.full(2,20.e-6));assert bot["HOLD"] and bot["centerline_intersection_spans"]>0
extra_triangle=np.array([[[-.0002,-.0002,.00012],[.0002,-.0002,.00012],[0.,.0002,.00012]]])
extra_test=evaluate_full(as_model(np.concatenate((joined(synthetic),extra_triangle))),vert,r);assert extra_test["HOLD"]
try:make_opening(t0,np.asarray([.00095,-.00095,0.]));raise AssertionError("Outside face opening was accepted")
except ValueError:pass
print("FOLLICLE_SYNTH",json.dumps(dict(vertical=clear,shallow=sh,shallow_oriented_disk_witness=synth_oriented_witness,reentry=reentry,bottom=bot,unrelated_skin=extra_test,edge_HOLD=True,
  planar_area_um2=synthetic.planar_area*1e12,hole_area_um2=synthetic.mouth_area*1e12,annulus_area_um2=synthetic.annulus_area*1e12)),flush=True)

# Fixed prior actual witnesses, original PR18 rest comb, not the rejected
# broad/narrow steering candidates. These are source scalp, not beard pores.
target=np.asarray([7538,39213,101608],np.int32)
full=prepare_scalp_binding(a,.5);rows=np.asarray([int(np.flatnonzero(full.strand_ids==k)[0]) for k in target])
b=replace(full,strand_ids=full.strand_ids[rows],root_faces=full.root_faces[rows],barycentric=full.barycentric[rows],radius=full.radius[rows])
e=character.evaluate_character(s,0.);body=e["body"];assert digest(body)==expected_body[0]
result=hc.build_scalp_rest_comb(a,e["rest"],body,style=e["hair_style"],length_m=.035,binding=b,wind=e["wind_force"])
assert not result.guide_inside_count and not result.child_radius_gap_failures and result.guide_arc_min_ratio>=.90 and result.guide_arc_max_ratio<=1.18
obj,group=make_native_refresh_object("Fixed pore geometry audit native",result.bundle,e["colors"]["hair"])
try:p,r=pr.read_evaluated(obj,len(target))
finally:drop_native_refresh_object(obj,group)
assert bits(p[:,::12],result.bundle.positions) and bits(r[:,::12],result.bundle.radii)
initial_p=p.copy();initial_r=r.copy()
source_ids=b.cap[b.faces[b.root_faces]];source_tri=body[source_ids].astype(float)
can=np.einsum("ni,nij->nj",b.barycentric.astype(float),source_tri)
error=norm(p[:,0].astype(float)-can);assert np.max(error)<=5e-7
all_source=full.cap[full.faces[full.root_faces]]
all_canonical=np.einsum("ni,nij->nj",full.barycentric.astype(float),body[all_source].astype(float))
allfaces=np.asarray(a["indices"],np.int64).reshape(-1,3)
sm=np.asarray(a["masks"]["skin"],bool);skin=allfaces[sm[allfaces].all(1)]
skin_xyz=body[skin].astype(float)
bound=p.astype(float).reshape(-1,3);guard=.024+float(r.max())+continuous.EPS+continuous.numeric_margin(bound)
near=(np.all((skin_xyz.min(1)<=bound.max(0)+guard)&(skin_xyz.max(1)>=bound.min(0)-guard),axis=1))
skin=skin[near];skin_xyz=skin_xyz[near]
allmask=np.ones(len(body),bool)
def small(f):return dict(indices=np.ascontiguousarray(f,dtype=np.int64).ravel(),masks={"head":allmask,"skin":allmask})
Told=continuous.ActualTriangles(small(skin),body)
class Proxy:
 def __init__(self):self.tree=BVHTree.FromPolygons(np.asarray(body).tolist(),skin.tolist(),all_triangles=True,epsilon=0.)
 def gap(self,x):
  x=Vector(x);co,n,_ix,d=self.tree.find_nearest(x,.024)
  if co is None:return None,float("inf"),.024
  return np.asarray(n,float),float((x-co).dot(n)),float(d)
proxy=Proxy()
om=np.logical_or.reduce([groups[k] for k in ("mouth_sock","upper_lip","lower_lip")])
oral=allfaces[om[allfaces].all(1)];cornea=np.asarray(a["parts"]["cornea"],np.int64).reshape(-1,3)
extra={name:continuous.ActualTriangles(small(f),body) for name,f in (("oral",oral),("cornea",cornea))}
out=[]
for i,id0 in enumerate(target):
 tri=source_tri[i];face=source_ids[i];n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=norm(n)
 line=(p[i,1].astype(float)-p[i,0].astype(float));nh=float(np.dot(line/norm(line),n))
 departure=float(np.degrees(np.arcsin(np.clip(nh,-1.,1.))))
 needed=float(r[i,0]/nh) if nh>0. else None
 old=continuous.inspect_continuous(Told,proxy,p[i],r[i],face,n)
 orig_all=evaluate_full(Told,p[i],r[i])
 ex={name:evaluate_full(x,p[i],r[i]) for name,x in extra.items()}
 root_signed=float(np.dot(p[i,0].astype(float)-tri[0],n))
 center=can[i]-n*np.dot(can[i]-tri[0],n)
 distances=norm(all_canonical-center);distances[rows[i]]=np.inf
 other_near=(distances<float(TOP_RADIUS)+full.radius.astype(float)+continuous.EPS+continuous.numeric_margin(center))
 j=int(np.argmin(distances));k=np.flatnonzero(np.all(np.sort(skin,axis=1)==np.sort(face),axis=1))
 assert len(k)==1
 mask=np.ones(len(skin),bool);mask[k[0]]=False
 untouched=skin_xyz[mask];assert np.array_equal(untouched,body[skin[mask]].astype(float))
 unchanged=evaluate_full(as_model(untouched),p[i],r[i])
 row=dict(id=int(id0),pool_row=int(rows[i]),source_face_index=int(b.root_faces[i]),radius_root_um=float(r[i,0])*1e6,
  departure_angle_deg=departure,ideal_straight_shaft_plane_major_radius_um=None if needed is None else needed*1e6,
  root_canonical_error_um=float(error[i])*1e6,stored_root_signed_source_plane_um=root_signed*1e6,
  hole_center_to_material_address_um=float(norm(center-can[i])*1e6),
  nearest_other_pool_root_id=int(full.strand_ids[j]),nearest_other_pool_root_um=float(distances[j]*1e6),
  root_neighborhood_overlap_count=int(other_near.sum()),old_strict=old,old_strict_HOLD=continuous.continuous_hold(old),
  original_full_no_skip=orig_all,non_target_skin_full_no_skip=unchanged,other_geometry=ex)
 # Construct even if another root nearby for geometric diagnosis, but explicit
 # neighbor veto keeps the research held; no change to any actual source mesh.
 try:op=make_opening(tri,can[i],guard=continuous.EPS+continuous.numeric_margin(tri,can[i]))
 except ValueError as err:
  row.update(outcome="HOLD_APERTURE_NOT_CONSTRUCTIBLE",construction_error=str(err));out.append(row)
  print("FOLLICLE_ROW",json.dumps(row),flush=True);continue
 assert norm(op.center-center)<1.e-12 and np.dot(op.normal,n)>.999999
 # All non-target source triangles unchanged; actual planar annulus + cavity
 # surface geometry appended, no source-face blanket exception.
 modified=np.concatenate((untouched,op.surface,op.wall,op.bottom),axis=0)
 assert np.array_equal(modified[:len(untouched)],untouched)
 new=evaluate_full(as_model(modified),p[i],r[i])
 localized={}
 for name,triangles in (("rim_surface",op.surface),("cavity_wall",op.wall),("cavity_bottom",op.bottom)):
  localized[name]=evaluate_full(as_model(triangles),p[i],r[i])
 # Root center must be geometrically in or above the physical lumen. If the
 # stored point is slightly below source plane, model must contain it within
 # the tapered inscribed polygon; not a numerical root-tolerance exemption.
 v0=p[i,0].astype(float)-op.center;z=float(np.dot(v0,op.normal));rho=float(norm(v0@op.basis.T))
 if z>=0.:
  inside=False;start_free=True
 else:
  cavity_r=TOP_RADIUS+(LOW_RADIUS-TOP_RADIUS)*(-z/DEPTH)
  inside=(-DEPTH<z<0. and rho<cavity_r*np.cos(np.pi/SEGMENTS))
  start_free=inside
 row.update(analytic_first_span_oriented_disk_witness=first_span_disk_witness(tri,op,p[i],r[i],guard=continuous.EPS+continuous.numeric_margin(tri,p[i])),aperture=dict(top_radius_um=TOP_RADIUS*1e6,bottom_radius_um=LOW_RADIUS*1e6,depth_um=DEPTH*1e6,
  segments=SEGMENTS,face_edge_margin_um=op.planar_margin*1e6,source_planar_area_um2=op.planar_area*1e12,mouth_area_um2=op.mouth_area*1e12,
  annulus_area_um2=op.annulus_area*1e12,minimum_twice_triangle_area_um2=op.minimum_triangle_twice_area*1e12,
  actual_annulus_tris=len(op.surface),actual_wall_tris=len(op.wall),actual_bottom_tris=len(op.bottom),
  retained_unmodified_skin_tris=len(untouched),root_center_z_um=z*1e6,root_center_rho_um=rho*1e6,root_center_inside_cavity=bool(inside),
  root_start_free=bool(start_free),non_target_exact=True),
  explicit_geometry_full_no_skip=new,contact_by_geometry=localized,
  outcome="LIMITED_GEOMETRY_CLEAR_ANATOMY_HOLD" if not (new["HOLD"] or unchanged["HOLD"] or any(x["HOLD"] for x in ex.values()) or not start_free or np.any(other_near)) else "HOLD_PHYSICAL_OR_NEIGHBOUR")
 out.append(row);print("FOLLICLE_ROW",json.dumps(row),flush=True)
assert bits(p,initial_p) and bits(r,initial_r)
print("FOLLICLE_SUMMARY",json.dumps(dict(fixed_ids=target.tolist(),rows=len(out),old_strict_HOLD=sum(x["old_strict_HOLD"] for x in out),
 constructed=sum("aperture" in x for x in out),oriented_disk_definite=sum(x.get("analytic_first_span_oriented_disk_witness") is not None for x in out),full_geometry_clear=sum(x.get("outcome")=="LIMITED_GEOMETRY_CLEAR_ANATOMY_HOLD" for x in out),
 all_outcomes=[x["outcome"] for x in out],root_radius_all_unchanged=True,original_source_unchanged=True,
 all_actual_spans_no_skip=True,anatomical_individual_unmeasured=True,full_pool_not_tested=True)),flush=True)
