"""Fixed same-strand directional rim, actual skin and temporal diagnostic.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_scalp_follicular_directions.py -- FORMAL_PACK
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
from lib.hair_follicle_direction_research import finite_disk_footprint,rim_direction_points,rim_edges_first_span,angle,unit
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

# Exact former source IDs, source geometry unchanged. Source part indices and
# actual Blender skin mesh use same layout/_make_mesh coordinate transform as
# pinned PR18; read corner normals, not a substitute for physical face normal.
target=np.asarray([7538,39213,101608],np.int32);full=prepare_scalp_binding(a,.5)
rows=np.asarray([int(np.flatnonzero(full.strand_ids==k)[0]) for k in target])
b=replace(full,strand_ids=full.strand_ids[rows],root_faces=full.root_faces[rows],barycentric=full.barycentric[rows],radius=full.radius[rows])
source_ids=b.cap[b.faces[b.root_faces]]
allfaces=np.asarray(a["indices"],np.int64).reshape(-1,3);sm=np.asarray(a["masks"]["skin"],bool)
skin0=allfaces[sm[allfaces].all(1)]
parts=a["parts"];render_faces=np.asarray(parts["skin"] if "skin" in parts else parts["idx_skin"],np.int64).reshape(-1,3)
render_idx=[]
for face in source_ids:
 ix=np.flatnonzero(np.all(np.sort(render_faces,axis=1)==np.sort(face),axis=1))
 if len(ix)!=1:raise ValueError("Cannot verify actual renderer source triangle; HOLD")
 render_idx.append(int(ix[0]))
allmask=np.ones(len(a["positions"]),bool)
def small(f):return dict(indices=np.ascontiguousarray(f,dtype=np.int64).ravel(),masks={"head":allmask,"skin":allmask})
om=np.logical_or.reduce([groups[k] for k in ("mouth_sock","upper_lip","lower_lip")])
oral=allfaces[om[allfaces].all(1)];cornea=np.asarray(a["parts"]["cornea"],np.int64).reshape(-1,3)
def y2b(x):return [(float(p[0]),float(-p[2]),float(p[1])) for p in x]
def b2y(x):return np.asarray([x[0],x[2],-x[1]],np.float64)
def make_actual_skin(body):
 mesh=bpy.data.meshes.new("Directional pore diagnostic actual skin")
 mesh.from_pydata(y2b(body),[],render_faces.tolist());mesh.update()
 for poly in mesh.polygons:poly.use_smooth=True
 obj=bpy.data.objects.new("Directional pore diagnostic actual skin",mesh);bpy.context.collection.objects.link(obj)
 mesh.update()
 return obj
def read_source_normals(skinobj,face,idx):
 mesh=skinobj.data;poly=mesh.polygons[idx]
 assert poly.use_smooth and set(poly.vertices)==set(face)
 vals={int(mesh.loops[j].vertex_index):b2y(mesh.corner_normals[j].vector) for j in poly.loop_indices}
 return np.asarray([unit(vals[int(v)]) for v in face])
def adjacency(body,face,n,c):
 items=[]
 for fv0,fv1 in zip(face,np.roll(face,-1)):
  contains=(skin0==int(fv0)).any(1)&(skin0==int(fv1)).any(1)
  near=skin0[contains];other=near[~np.all(np.isin(near,face),axis=1)]
  if len(other)!=1:raise ValueError("Non-manifold source-face neighborhood; HOLD")
  tri=body[other[0]].astype(float);vn=unit(np.cross(tri[1]-tri[0],tri[2]-tri[0]))
  farther=other[0][~np.isin(other[0],face)]
  assert len(farther)==1
  h=float(np.dot(body[int(farther[0])].astype(float)-c,n))
  items.append(dict(edge=[int(fv0),int(fv1)],dihedral_degrees=angle(vn,n),other_vertex_height_um=h*1e6,
   other_vertex_distance_um=float(norm(body[int(farther[0])].astype(float)-c)*1e6)))
 return items
class Proxy:
 def __init__(self,body,faces):self.tree=BVHTree.FromPolygons(np.asarray(body).tolist(),faces.tolist(),all_triangles=True,epsilon=0.)
 def gap(self,x):
  x=Vector(x);co,n,_ix,d=self.tree.find_nearest(x,.024)
  if co is None:return None,float("inf"),.024
  return np.asarray(n,float),float((x-co).dot(n)),float(d)
def resource():return dict(objects=len(bpy.data.objects),meshes=len(bpy.data.meshes),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
initial=resource();obj=None;group=None;skinobj=None;previous={};out=[]
try:
 for fr in range(4):
  e=character.evaluate_character(s,fr/24.);body=e["body"];assert digest(body)==expected_body[fr]
  result=hc.build_scalp_rest_comb(a,e["rest"],body,style=e["hair_style"],length_m=.035,binding=b,wind=e["wind_force"])
  assert not result.guide_inside_count and not result.child_radius_gap_failures and result.guide_arc_min_ratio>=.90 and result.guide_arc_max_ratio<=1.18
  if obj is None:
   obj,group=make_native_refresh_object("Same source 3 native follicular directions",result.bundle,e["colors"]["hair"])
   identity=(int(obj.as_pointer()),int(obj.data.as_pointer()),int(group.as_pointer()))
   skinobj=make_actual_skin(body)
  else:
   update_native_refresh_object(obj,group,result.bundle,e["colors"]["hair"])
   assert (int(obj.as_pointer()),int(obj.data.as_pointer()),int(group.as_pointer()))==identity
   for k,co in enumerate(y2b(body)):skinobj.data.vertices[k].co=co
   skinobj.data.update()
  p,r=pr.read_evaluated(obj,len(target))
  assert bits(p[:,::12],result.bundle.positions) and bits(r[:,::12],result.bundle.radii)
  if fr==0:constant_r=r.copy()
  assert bits(r,constant_r)
  src=body[source_ids].astype(float);can=np.einsum("ni,nij->nj",b.barycentric.astype(float),src)
  errors=norm(p[:,0].astype(float)-can);assert np.max(errors)<=5.e-7
  sx=body[skin0].astype(float);bound=p.astype(float).reshape(-1,3)
  pad=.024+float(r.max())+continuous.EPS+continuous.numeric_margin(bound)
  near=np.all((sx.min(1)<=bound.max(0)+pad)&(sx.max(1)>=bound.min(0)-pad),axis=1)
  skin=skin0[near];sx=sx[near];Told=continuous.ActualTriangles(small(skin),body);proxy=Proxy(body,skin)
  extra={name:continuous.ActualTriangles(small(f),body) for name,f in (("oral",oral),("cornea",cornea))}
  for i,id0 in enumerate(target):
   tri=src[i];face=source_ids[i];n=unit(np.cross(tri[1]-tri[0],tri[2]-tri[0]));u=unit(tri[1]-tri[0]);v=unit(np.cross(n,u))
   guard=continuous.EPS+continuous.numeric_margin(tri,p[i]);op=make_opening(tri,can[i],guard=guard)
   root_n=read_source_normals(skinobj,face,render_idx[i])
   old=continuous.inspect_continuous(Told,proxy,p[i],r[i],face,n)
   k=np.flatnonzero(np.all(np.sort(skin,axis=1)==np.sort(face),axis=1));assert len(k)==1
   mask=np.ones(len(skin),bool);mask[k[0]]=False;untouched=sx[mask]
   modified=np.concatenate((untouched,op.surface,op.wall,op.bottom))
   assert np.array_equal(modified[:len(untouched)],untouched)
   new=evaluate_full(as_model(modified),p[i],r[i])
   other={name:evaluate_full(T,p[i],r[i]) for name,T in extra.items()}
   vertex_bary=b.barycentric[i].astype(float);smooth=unit(vertex_bary@root_n);t=unit(p[i,1].astype(float)-p[i,0].astype(float))
   root_plane=float(np.dot(p[i,0].astype(float)-op.center,n))*1e6
   footprint=finite_disk_footprint(p[i],r[i],op)
   directional=rim_direction_points(tri,op,p[i],r[i],root_n,guard)
   edges=rim_edges_first_span(op,p[i],r[i],guard)
   witness=first_span_disk_witness(tri,op,p[i],r[i],guard=guard)
   local=(p[i].astype(float)-p[i,:1].astype(float))@np.stack((u,v,n),axis=1)
   row=dict(frame=fr,id=int(id0),source_face_index=int(b.root_faces[i]),render_face_index=render_idx[i],root_canonical_error_um=float(errors[i]*1e6),
    root_signed_um=root_plane,old_strict_HOLD=continuous.continuous_hold(old),old_strict=old,explicit_geometry=new,eye_oral_HOLD=any(z["HOLD"] for z in other.values()),
    fixed_nominal_opening=dict(R_um=TOP_RADIUS*1e6,R_bottom_um=LOW_RADIUS*1e6,depth_um=DEPTH*1e6,segments=SEGMENTS,source_face_margin_um=op.planar_margin*1e6,
      rim_in_source_plane=True,wall_off_normal_deg=float(np.degrees(np.arctan((TOP_RADIUS-LOW_RADIUS)/DEPTH)))),
    finite_first_span_plane=footprint,opposed_rim_points=directional,
    edge_summary=dict(total=len(edges),definite_forward=sum(z["tag"]=="definite" and z.get("witness_side")=="forward" for z in edges),
      definite_backward=sum(z["tag"]=="definite" and z.get("witness_side")=="backward" for z in edges),
      other_tags={k:sum(z["tag"]==k for z in edges) for k in ("outside_first_span","uncertain_domain","clear_relative_first_span","uncertain")}),
    actual_rim_edges=edges,oriented_disk_witness=witness,
    source_normal=dict(root_smooth_vs_geometric_deg=angle(smooth,n),
       departure_using_actual_blender_shading_normal_deg=float(np.degrees(np.arcsin(np.clip(np.dot(t,smooth),-1.,1.)))),
       corner_smooth_vs_geometric_deg=[angle(q,n) for q in root_n],adjacent_physical_faces=adjacency(body,face,n,op.center)))
   if i in previous:
    older=previous[i]
    row.update(local_first_span_endpoint_step_mm=float(norm(local[1]-older["local"][1])*1e3),
     local_tip_step_mm=float(norm(local[-1]-older["local"][-1])*1e3),
     local_whole_strand_max_step_mm=float(norm(local-older["local"]).max()*1e3),
     local_first_span_axis_change_deg=angle(unit(local[1]-local[0]),unit(older["local"][1]-older["local"][0])),
     departure_angle_change_deg=footprint["departure_angle_deg"]-older["angle"],
     root_world_step_mm=float(norm(p[i,0].astype(float)-older["root"])*1e3))
   previous[i]=dict(local=local,angle=footprint["departure_angle_deg"],root=p[i,0].astype(float))
   out.append(row);print("PORE_DIRECTION_ROW",json.dumps(row),flush=True)
finally:
 if obj is not None:drop_native_refresh_object(obj,group)
 if skinobj is not None:
  mesh=skinobj.data;bpy.data.objects.remove(skinobj,do_unlink=True)
  if mesh.users==0:bpy.data.meshes.remove(mesh)
 assert resource()==initial
assert len(out)==12
# Exact prior 2 temporal witnesses, unaffected by diagnostic mesh.
for row in out:
 if row["frame"]==1 and row["id"]==7538:assert abs(row["local_whole_strand_max_step_mm"]-.7189998895156912)<1e-8
 if row["frame"]==2 and row["id"]==7538:assert abs(row["local_whole_strand_max_step_mm"]-.7190101275867934)<1e-8
 if row["frame"]==3 and row["id"]==39213:assert abs(row["local_whole_strand_max_step_mm"]-.5351641908364896)<1e-8
# Illustrative pixel scale, not a render. Actual neutral/rest head width as
# reference; previous separate 900px portrait images reviewed qualitatively.
head=np.asarray(a["masks"]["head"],bool);head_width=float(np.ptp(e["rest"][head,0]))
scale={str(px):dict(whole_head_width_m=head_width,pore_diameter_px=(2.*TOP_RADIUS)/head_width*px,
 max_shaft_diameter_px=(2.*float(r[:,0].max()))/head_width*px) for px in (250,512,1024)}
print("PORE_DIRECTION_SUMMARY",json.dumps(dict(rows=len(out),old_HOLD=sum(x["old_strict_HOLD"] for x in out),new_geometry_HOLD=sum(x["explicit_geometry"]["HOLD"] for x in out),
 oriented_definite_rows=sum(x["oriented_disk_witness"] is not None for x in out),
 forward_rim_definite_rows=sum(x["opposed_rim_points"]["forward"]["tag"]=="definite" for x in out),
 backward_rim_definite_rows=sum(x["opposed_rim_points"]["backward"]["tag"]=="definite" for x in out),
 cross_rim_definite_rows=sum(x["opposed_rim_points"]["cross_left"]["tag"]=="definite" or x["opposed_rim_points"]["cross_right"]["tag"]=="definite" for x in out),
 centerline_hits=sum(x["explicit_geometry"]["centerline_intersection_spans"] for x in out),eye_oral_HOLD=sum(x["eye_oral_HOLD"] for x in out),
 pixel_scale_illustrative=scale,full_pool_untested=True,continuous_temporal_untested=True,root_radii_constant_bits=True,resources_restored=True,
 no_geometry_or_motion_change=True,art_pass=False)),flush=True)
