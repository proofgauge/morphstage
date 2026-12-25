"""One anatomy/root/short facial native control diagnostic, no geometry candidate.
blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/diagnose_native_short_facial_anatomy.py -- FORMAL_PACK OFFICIAL_WEIGHTS [PRIVATE_OUTPUT]
"""
from pathlib import Path
import sys,hashlib,json,time
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,facial_groom as fg
from lib.gnm_scene import GnmScene
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import srgb_to_linear,hex_to_rgb
import native_dense_curve_io as pr
import native_continuous_clearance as continuous
ARGS=sys.argv[sys.argv.index("--")+1:]
if len(ARGS) not in (2,3):raise ValueError("Supply authorized pack, weights, optional existing private output")
pack,weights=map(Path,ARGS[:2]);out=Path(ARGS[2]) if len(ARGS)==3 else None
if out is not None and not out.is_dir():raise ValueError("Authorize output first")
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);groups=a["facial_groom_groups"];official=fg.read_verified_facial_groups(weights,a)
assert len(groups)==21 and set(groups)==set(official)==set(fg.GROUPS) and all(np.array_equal(groups[k],official[k]) for k in groups)
character._ASSET=a
REGIONS=("brows","jaw","mustache");KEYS={r:"facial_"+r for r in REGIONS}
SHORT={"brows":(.0045,"#442200"),"jaw":(.0015,"#332211"),"mustache":(.0015,"#221100")}
LONGER={"brows":(.006,"#694B36"),"jaw":(.004,"#614531"),"mustache":(.004,"#51371E")}
def scene(settings,present=None,density=None):
 s=load_scene(ROOT/"presets"/"athletic_walk.json");s["animation"]["clip"]="idle"
 s["render"].update(engine="cycles",format="png_seq",device="CPU")
 s["character"].update(hair_present=True,hair_detail="legacy",facial_groom_detail="native_strands",beard="full")
 for reg in REGIONS:
  l,c=settings[reg];s["character"][KEYS[reg]]=dict(present=True if present is None else present[reg],density=1. if density is None else density[reg],length_m=l,color=c)
 return validate_scene_dict(s)
def bits(a,b):
 return bool(np.array_equal(np.ascontiguousarray(a).view(np.uint8),np.ascontiguousarray(b).view(np.uint8)))
def sha(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def tri_area(t):return .5*np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
def quant(x,s=1.):return (np.quantile(x,[0,.25,.5,.75,1])*s).tolist() if len(x) else []
# Neutral source binding and anatomical strata predeclared before native build/contact.
neutral=np.asarray(a["positions"],float);jn=a["manifest"]["jointNames"];jb=np.asarray(a["joint_bind"],float)
cx=float((jb[jn.index("left_eye"),0]+jb[jn.index("right_eye"),0])*.5)
B={reg:fg.prepare_facial_binding(a,groups,reg) for reg in REGIONS}
def neutral_facts(b):
 ff=b.cap[b.faces];src=ff[b.root_faces]
 rr=np.einsum("ni,nij->nj",b.barycentric.astype(float),neutral[src])
 ar=tri_area(neutral[ff]);assert abs(ar.sum()*1e4-b.area_cm2)<1e-8
 assert np.isfinite(rr).all() and all(np.asarray(a["masks"][m],bool)[src].all() for m in ("head","skin"))
 return ff,src,rr,ar
# Exact plane clipping on neutral source triangles, not a projected image area.
def clip(poly,x,keep_hi):
 result=[]
 for p,q in zip(poly,np.roll(poly,-1,axis=0)):
  v=p[0]-x;w=q[0]-x;inside=(v>=0 if keep_hi else v<=0);other=(w>=0 if keep_hi else w<=0)
  if inside:result.append(p)
  if inside!=other:
   result.append(p+(q-p)*(v/(v-w)))
 return np.asarray(result,float).reshape(-1,3)
def slab(poly,lo,hi):
 p=clip(poly,lo,True)
 return clip(p,hi,False) if len(p) else p
def polygon_area(p):
 return sum(.5*np.linalg.norm(np.cross(p[i]-p[0],p[i+1]-p[0])) for i in range(1,len(p)-1))
ANATOMY={};strata={};extras={}
for reg,b in B.items():
 ff,src,rr,ar=neutral_facts(b);facts={}
 if reg=="brows":
  side_faces=np.where(neutral[ff,0].mean(1)>cx,1,-1)
  side_roots=np.sign(rr[:,0]-cx).astype(int)
  assert np.array_equal(side_faces[b.root_faces],side_roots)
  assert not np.any((neutral[ff,0].min(1)<cx)&(neutral[ff,0].max(1)>cx))
  for side in (-1,1):
   ix=np.flatnonzero(side_faces==side);tri=neutral[ff[ix]].copy();tri[:,:,0]=side*(tri[:,:,0]-cx)
   q=side*(rr[:,0]-cx);xlo,xhi=tri[:,:,0].min(),tri[:,:,0].max()
   limits=np.linspace(xlo,xhi,4);area=[];rrng=[]
   # Local midline from 12 physical slabs for vertical lower/upper diagnostic.
   xs=np.linspace(xlo,xhi,13);mid=[];xmid=(xs[:-1]+xs[1:])*.5
   for lo,hi in zip(xs[:-1],xs[1:]):
    parts=[slab(t,lo,hi) for t in tri];uv=np.concatenate([p for p in parts if len(p)],axis=0)
    mid.append((uv[:,1].min()+uv[:,1].max())*.5)
   mid=np.asarray(mid);dy=np.gradient(mid,xmid)
   rmid=np.interp(q,xmid,mid);slope=np.interp(q,xmid,dy)
   extras[str(side)]=dict(midline=rmid,slope=slope)
   for j,name in enumerate(("head","body","tail")):
    lo,hi=limits[j:j+2]
    acm=sum(polygon_area(slab(t,lo,hi)) for t in tri)*1e4
    rm=(side_roots==side)&(q>=lo)&((q<hi) if j<2 else (q<=hi))
    lab=f"{side}_{name}";idx=np.flatnonzero(rm);strata[(reg,lab)]=idx
    facts[lab]=dict(n=len(idx),area_cm2=acm,density_roots_cm2=len(idx)/acm,diameter_um=quant(2.*b.radius[idx],1e6),
       width_mm=(hi-lo)*1e3,relative_zone="neutral projected x third; not exact measurement-site equivalence")
    # Fixed two roots per upper/lower band where present, prior to actual condition.
    for upper in (False,True):
     u=idx[(rr[idx,1]>=rmid[idx])==upper]
     strata[reg,lab+("_upper" if upper else "_lower")]=u
    area.append(acm);rrng += idx.tolist()
   assert abs(sum(area)-ar[ix].sum()*1e4)<1e-8 and len(rrng)==int((side_roots==side).sum())
 elif reg=="jaw":
  # Exclusive all-vertex semantic-face membership; mixed faces explicitly separate.
  cats=("chin","cheek","parotid")
  masks=(groups["chin_region"],fg._group(groups,"left_cheek_region","right_cheek_region"),
      fg._group(groups,"left_parotid_region","right_parotid_region"))
  full=np.column_stack([m[ff].all(1) for m in masks]);mixed=full.sum(1)!=1
  for j,lab in enumerate(cats+("mixed_or_boundary",)):
   face=full[:,j]&~mixed if j<3 else mixed
   idx=np.flatnonzero(face[b.root_faces]);area=ar[face].sum()*1e4
   strata[reg,lab]=idx
   facts[lab]=dict(n=len(idx),area_cm2=area,density_roots_cm2=len(idx)/area if area else None,
      diameter_um=quant(2.*b.radius[idx],1e6))
  assert sum(v["n"] for v in facts.values())==len(rr) and abs(sum(v["area_cm2"] for v in facts.values())-b.area_cm2)<1e-8
 elif reg=="mustache":
  # Fixed central |x-cx| <= outer-third extent, clipped continuous surface.
  # Four zones (left/right, central/lateral) cover every face and root.
  side=np.sign(rr[:,0]-cx);outer=np.abs(neutral[ff,0]-cx).max()
  lim=outer/3.
  for sign in (-1,1):
   tri=neutral[ff].copy();tri[:,:,0]=sign*(tri[:,:,0]-cx)
   for lab,lo,hi in (("central",0.,lim),("lateral",lim,outer)):
    area=sum(polygon_area(slab(t,lo,hi)) for t in tri)*1e4
    q=sign*(rr[:,0]-cx);m=(side==sign)&(q>=lo)&((q<hi) if lab=="central" else (q<=hi))
    idx=np.flatnonzero(m);name=f"{sign}_{lab}";strata[reg,name]=idx
    facts[name]=dict(n=len(idx),area_cm2=area,density_roots_cm2=len(idx)/area if area else None,diameter_um=quant(2.*b.radius[idx],1e6))
  assert sum(v["n"] for v in facts.values())==len(rr) and abs(sum(v["area_cm2"] for v in facts.values())-b.area_cm2)<1e-8
 ANATOMY[reg]=dict(n=len(rr),faces=len(ff),area_cm2=b.area_cm2,total_density=len(rr)/b.area_cm2,source_face_sha=sha(src.astype("<i4")),ids_sha=sha(b.strand_ids.astype("<i4")),radius_um=quant(b.radius,1e6),zones=facts)
# Small fixed actual85 sample: brow lower/upper each side thirds x two
# IDs; jaw each exclusive/mixed group x three; moustache four groups x3.
locked={reg:{} for reg in REGIONS}
for (reg,lab),ix in strata.items():
 if reg=="brows" and not lab.endswith(("_upper","_lower")):continue
 order=ix[np.argsort(B[reg].strand_ids[ix])]
 locked[reg][lab]=order[:2 if reg=="brows" else 3]
samples={r:np.unique(np.concatenate(list(locked[r].values()))) for r in REGIONS}
print("FACIAL_ANATOMY_LOCK",json.dumps(dict(source=ANATOMY,sample_regions={r:{k:B[r].strand_ids[v].astype(int).tolist() for k,v in locked[r].items()} for r in REGIONS},
  sample_ids_sha={r:sha(B[r].strand_ids[samples[r]].astype("<i4")) for r in REGIONS})),flush=True)
# Actual existing GnmScene entry, WITH unchanged legacy scalp and all face meshes.
s0=scene(SHORT);s1=scene(LONGER);g=GnmScene();root,_,e0=g.build(s0,0.)
assert e0["asset"] is a and len(e0["hair"])>0 and len(e0["beard"])==0
member=e0.get("id") or "hero";keys=g._face_keys(member);assert set(keys)==set(REGIONS)
def mesh_state():
 out={}
 for key,obj in g.objects.items():
  if obj.type!="MESH":continue
  data=obj.data;v=np.empty(len(data.vertices)*3,np.float32);data.vertices.foreach_get("co",v)
  loop=np.empty(len(data.loops),np.int32);data.loops.foreach_get("vertex_index",loop)
  out[key]=dict(vertex_sha=sha(v),loop_sha=sha(loop),vertex_count=len(data.vertices),poly_count=len(data.polygons),
      identities=[int(obj.as_pointer()),int(data.as_pointer()),*[int(m.as_pointer()) for m in data.materials]])
 return out
mesh0=mesh_state();assert g._prefix(member,"hair") in mesh0
def read(e,settings):
 result={}
 for reg in REGIONS:
  k=keys[reg];obj=g.objects[k];state=g._facial_runtime.states[k];b=state["binding"];p,r=pr.read_evaluated(obj,len(b.strand_ids))
  base=B[reg];assert np.array_equal(b.strand_ids,base.strand_ids) and np.array_equal(b.root_faces,base.root_faces) and bits(b.barycentric,base.barycentric) and bits(b.radius,base.radius) and np.array_equal(b.cap,base.cap) and np.array_equal(b.faces,base.faces)
  bundle=fg.build_facial_strands(a,e["rest"],e["body"],b,length_m=settings[reg][0])
  assert p.shape==(len(b.strand_ids),85,3) and r.shape==p.shape[:2] and bits(p[:,::12],bundle.positions) and bits(r[:,::12],bundle.radii)
  src=b.cap[b.faces[b.root_faces]];can=np.einsum("ni,nij->nj",b.barycentric.astype(float),e["body"][src].astype(float))
  er=np.linalg.norm(p[:,0].astype(float)-can,axis=1);assert er.max()<=5e-7
  shader=next(x for x in obj.data.materials[0].node_tree.nodes if x.type=="BSDF_HAIR_PRINCIPLED");color=np.asarray(shader.inputs["Color"].default_value,float)
  assert np.max(np.abs(color-np.asarray((*srgb_to_linear(hex_to_rgb(settings[reg][1])),1.))))<=1e-6
  lengths=np.linalg.norm(np.diff(p.astype(float),axis=1),axis=2).sum(1)
  assert np.isfinite(lengths).all() and np.all(lengths>0.)
  result[reg]=dict(p=p,r=r,b=b,src=src,can=can,error=er,arc=lengths,color=color.tolist(),
      ident=(int(obj.as_pointer()),int(obj.data.as_pointer()),int(obj.data.materials[0].as_pointer()),int(obj.modifiers[0].as_pointer()),int(state["position_refresh"].as_pointer()),id(b)),
      legacy_contact=g._facial_runtime.diagnostics[k]["contact"])
 return result
x0=read(e0,SHORT);g.update(s1,0.);e1=character.evaluate_character(s1,0.)
assert bits(e0["body"],e1["body"]) and bits(e0["rest"],e1["rest"]) and bits(e0["hair"],e1["hair"]) and bits(e0["hair_indices"],e1["hair_indices"])
assert mesh0==mesh_state()
x1=read(e1,LONGER);body=e1["body"]
for reg in REGIONS:
 x,y=x0[reg],x1[reg]
 assert x["ident"]==y["ident"] and x["b"] is y["b"] and bits(x["p"][:,0],y["p"][:,0]) and bits(x["r"],y["r"])
 assert x["color"]!=y["color"] and np.all(y["arc"]>x["arc"])
# Direction statistics of ACTUAL native85 first chord and source triangle normals.
# Source tangent is used for angular elevation; image/frontal x-y direction
# and local cap midline relative slope are separate aesthetic diagnostics.
def direction_summary(x,reg):
 b=x["b"];ff,src,rr,ar=neutral_facts(b);T=body[src].astype(float);v=x["p"][:,1].astype(float)-x["p"][:,0].astype(float)
 N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);N/=np.linalg.norm(N,axis=1)[:,None];V=v/np.linalg.norm(v,axis=1)[:,None]
 angle=np.degrees(np.arcsin(np.clip((V*N).sum(1),-1.,1.)))
 tangent=V-N*(V*N).sum(1)[:,None]
 # Actual actor's t0 skin is posed, but coordinate axes remain fixed Y-up.
 # Use neutral x membership, actual posed x/y directions, and neutral local
 # midline slope only as descriptive (not a rotation-invariant anatomical law).
 side=np.sign(rr[:,0]-cx);outward=side*tangent[:,0];up=tangent[:,1]
 frontal=np.degrees(np.arctan2(up,outward))
 out={}
 for (r,lab),idx in strata.items():
  if r!=reg or not len(idx):continue
  ar0=dict(n=len(idx),emergence_deg=quant(angle[idx]),frontal_deg=quant(frontal[idx]),
       upward=int((up[idx]>0).sum()),outward=int((outward[idx]>0).sum()),native_arc_mm=quant(x["arc"][idx],1e3),
       below_26_565=int((angle[idx]<np.degrees(np.arctan(.5))).sum()))
  if r=="brows":
   sd=lab.split("_")[0];relative=up[idx]-extras[sd]["slope"][idx]*outward[idx]
   ar0["up_relative_midline"]=int((relative>0.).sum())
   ar0["down_relative_midline"]=int((relative<0.).sum())
  out[lab]=ar0
 return dict(all_emergence_deg=quant(angle),all_below_disk_tangent_limit=int((angle<np.degrees(np.arctan(.5))).sum()),
     zones=out,first_chord_unprojected_mm=quant(np.linalg.norm(v,axis=1),1e3))
print("FACIAL_ANATOMY_ACTUAL",json.dumps({r:dict(count=len(x1[r]["p"]),root_max_um=float(max(x0[r]["error"].max(),x1[r]["error"].max())*1e6),
      roots_source_ids_radii_bits=True,same_live_object=True,color_A=x0[r]["color"],color_B=x1[r]["color"],arc_A_mm=quant(x0[r]["arc"],1e3),arc_B_mm=quant(x1[r]["arc"],1e3),
      arc_ratio=quant(x1[r]["arc"]/x0[r]["arc"]),legacy_contact_A=x0[r]["legacy_contact"],legacy_contact_B=x1[r]["legacy_contact"],
      direction_A=direction_summary(x0[r],r),direction_B=direction_summary(x1[r],r)) for r in REGIONS}),flush=True)
print("FACIAL_NONTARGET_MESH",json.dumps({k:{x:y for x,y in v.items() if x!="identities"} for k,v in mesh0.items()}),flush=True)
# Explicit absence per facial region, compare all others native85 + non-target
# mesh geometry/identity and same root. No legacy fallback.
base_resources=lambda:dict(objects=len(bpy.data.objects),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
resources=base_resources()
for absent in REGIONS:
 present={r:r!=absent for r in REGIONS};g.update(scene(LONGER,present),0.)
 assert keys[absent] not in g.objects and keys[absent] not in g._facial_runtime.states and g._prefix(member,"beard") not in g.objects
 assert mesh0==mesh_state()
 for reg in REGIONS:
  if reg!=absent:
   obj=g.objects[keys[reg]];p,r=pr.read_evaluated(obj,len(B[reg].strand_ids))
   assert bits(p,x1[reg]["p"]) and bits(r,x1[reg]["r"]) and int(obj.as_pointer())==x1[reg]["ident"][0]
 g.update(s1,0.);back=read(e1,LONGER);assert base_resources()==resources and mesh0==mesh_state()
 for reg in REGIONS:
  assert bits(back[reg]["p"],x1[reg]["p"]) and bits(back[reg]["r"],x1[reg]["r"]) and back[reg]["color"]==x1[reg]["color"]
 # Later iterations compare current retained object identities after rebirth.
 x1=back
print("FACIAL_NONTARGET_LIFECYCLE",json.dumps(dict(each_region_off_on_exact_all_native=True,all_other_mesh_bits_identity_unchanged=True,controls_color_and_arc_exact=True,
 no_legacy_face_fallback=True,resources_restored_after_each=resources)),flush=True)
# Hardened contact on predeclared samples, not an all-hair claim.
fullfaces=np.asarray(a["indices"],np.int64).reshape(-1,3);skinmask=np.asarray(a["masks"]["skin"],bool);skinfaces=fullfaces[skinmask[fullfaces].all(1)]
oral_mask=fg._group(groups,"mouth_sock","upper_lip","lower_lip");oral=fullfaces[oral_mask[fullfaces].all(1)]
cornea=np.asarray(a["parts"]["cornea"],np.int64).reshape(-1,3);allmask=np.ones(len(body),bool)
def small_asset(f):return dict(indices=np.ascontiguousarray(f,dtype=np.int64).ravel(),masks={"head":allmask,"skin":allmask})
class TriangleProxy:
 def __init__(self,f):self.faces=f;self.tree=BVHTree.FromPolygons(np.asarray(body).tolist(),f.tolist(),all_triangles=True,epsilon=0.)
 def gap(self,p):
  point=Vector(p);co,n,_i,d=self.tree.find_nearest(point,.024)
  if co is None:return None,float("inf"),.024
  return np.asarray(n,float),float((point-co).dot(n)),float(d)
def extra_check(T,p,r):
 counts=np.zeros(3,int);hits=nc=0
 for j in range(1,len(p)):
  tag,_,_=T.span(p[j-1],p[j],r[j-1],r[j]);counts[{"safe":0,"uncertain":1,"collision":2}[tag]]+=1
  if tag!="safe":
   h,_,_=T.span(p[j-1],p[j],0.,0.);nc+=int(h!="safe");hits+=int(bool(T.root_hits(p[j-1],p[j])))
 return dict(radius_spans=counts.tolist(),centerline_hits=hits,centerline_nonclear=nc)
ext={k:continuous.ActualTriangles(small_asset(f),body) for k,f in (("oral",oral),("cornea",cornea))}
summ={}
for reg in REGIONS:
 ix=samples[reg];Z=np.concatenate([x[reg]["p"][ix] for x in (x0,x1)]).astype(float).reshape(-1,3)
 guard=.024+float(x1[reg]["r"].max())+continuous.EPS+continuous.numeric_margin(Z)
 lo,hi=Z.min(0)-guard,Z.max(0)+guard;tri=body[skinfaces]
 selected=skinfaces[np.all((tri.min(1)<=hi)&(tri.max(1)>=lo),axis=1)]
 ts=continuous.ActualTriangles(small_asset(selected),body);proxy=TriangleProxy(selected)
 assert np.array_equal(ts.faces,proxy.faces)
 records={}
 for tag,x in (("short",x0[reg]),("longer",x1[reg])):
  # Exact actual85 POLY readback proof for sampled audit geometry only.
  p0,r0=x["p"][ix],x["r"][ix];poly=pr.make_poly("Native85 exact audit tessellation "+reg+tag,p0,r0);d=poly.data;ng=poly.modifiers[0].node_group
  try:
   qp,qr=pr.read_evaluated(poly,len(ix));assert bits(qp,p0) and bits(qr,r0)
  finally:
   bpy.data.objects.remove(poly,do_unlink=True)
   if d.users==0:bpy.data.hair_curves.remove(d)
   if ng.users==0:bpy.data.node_groups.remove(ng)
  rows=[]
  for i in ix:
   p,r=x["p"][i],x["r"][i];face=x["src"][i];t=body[face].astype(float);n=np.cross(t[1]-t[0],t[2]-t[0]);n/=np.linalg.norm(n)
   assert np.linalg.norm(p[0].astype(float)-x["can"][i])<=5e-7
   sk=continuous.inspect_continuous(ts,proxy,p,r,face,n);extra={k:extra_check(T,p,r) for k,T in ext.items()}
   hold=continuous.continuous_hold(sk) or any(sum(z["radius_spans"][1:])+z["centerline_hits"]+z["centerline_nonclear"] for z in extra.values())
   rows.append(dict(id=int(B[reg].strand_ids[i]),skin=sk,extra=extra,HOLD=bool(hold)))
  records[tag]=rows
  print("FACIAL_ANATOMY_CONTACT_ROWS",json.dumps(dict(region=reg,tag=tag,n=len(rows),skin_faces=len(selected),rows=rows)),flush=True)
 def summary(rows):
  return dict(n=len(rows),HOLD=sum(r["HOLD"] for r in rows),radius_definite=sum(r["skin"]["radius_spans"][2] for r in rows),
      radius_uncertain=sum(r["skin"]["radius_spans"][1] for r in rows),root_HOLD=sum(r["skin"]["root_source_status"]!="outward" for r in rows),
      post_root_centerline_hits=sum(r["skin"]["centerline_intersection_spans"] for r in rows),eye_oral_radius_nonsafe=sum(sum(e["radius_spans"][1:]) for r in rows for e in r["extra"].values()),
      max_penetration_um=max([0.]+[-r["skin"]["worst"][1]*1e6 for r in rows if r["skin"]["worst"] is not None and r["skin"]["worst"][1] is not None]))
 summ[reg]={k:summary(rows) for k,rows in records.items()}
print("FACIAL_ANATOMY_CONTACT_SUMMARY",json.dumps(dict(regions=summ,verdict="HOLD" if any(v["HOLD"] for z in summ.values() for v in z.values()) else "LIMITED_SAMPLE_NOT_PRODUCTION",actual_native85=True,full_skin_finite_not_tested=True,
 old_root_gate_unchanged=True,oral_triangles=len(oral),cornea_triangles=len(cornea),full_skin_triangles=len(skinfaces))),flush=True)
# Diagnostic actual images of the unchanged short baseline, not a new candidate.
if out is not None:
 cap=np.concatenate([body[b.cap] for b in B.values()],axis=0);center=cap.mean(0)
 target=Vector((float((cap[:,0].min()+cap[:,0].max())*.5),float(-center[2]),float((cap[:,1].min()+cap[:,1].max())*.5)))
 width=max(.20,float(np.ptp(cap[:,0]))*1.36,float(np.ptp(cap[:,1]))*1.40)
 sc=bpy.context.scene;cd=bpy.data.cameras.new("Short facial audit camera");cam=bpy.data.objects.new("Short facial audit camera",cd);bpy.context.collection.objects.link(cam)
 cd.type="ORTHO";cd.ortho_scale=width;cd.clip_start=.01;cd.clip_end=10.;sc.camera=cam
 def area(name,offset,power,size,color):
  d=bpy.data.lights.new(name,"AREA");d.energy=power;d.shape="DISK";d.size=size;d.color=color
  obj=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(obj);obj.location=target+Vector(offset);obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
 area("Short facial key",(-.16,-.32,.20),50.,.25,(1.,.94,.86));area("Short facial fill",(.19,-.25,.06),18.,.22,(.88,.94,1.))
 if sc.world is None:sc.world=bpy.data.worlds.new("Short facial neutral world")
 sc.world.use_nodes=True;bg=sc.world.node_tree.nodes.get("Background");bg.inputs["Color"].default_value=(.18,.18,.18,1.);bg.inputs["Strength"].default_value=.35
 sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=16;sc.cycles.use_denoising=False;sc.cycles.seed=2718
 sc.render.threads_mode="FIXED";sc.render.threads=2;sc.render.resolution_x=640;sc.render.resolution_y=640;sc.render.resolution_percentage=100
 sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.image_settings.color_depth="8";sc.render.image_settings.compression=15
 sc.view_settings.view_transform="AgX"
 for tag,d in (("front",(0.,-.45,0.)),("oblique",(.28,-.35,0.))):
  cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
  f=out/(tag+".png");sc.render.filepath=str(f);t=time.perf_counter();bpy.ops.render.render(write_still=True)
  print("FACIAL_ANATOMY_RENDER",json.dumps(dict(tag=tag,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),seconds=time.perf_counter()-t,width=640,height=640,samples=16)),flush=True)
assert mesh0==mesh_state()
print("FACIAL_ANATOMY_DONE",flush=True)
