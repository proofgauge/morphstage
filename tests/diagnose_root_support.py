"""Actual small-sample root support study retaining all existing contact gates.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_root_support.py -- /private/verified/gnm
"""
from pathlib import Path
import sys,hashlib,json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib import character,hair_rest_comb_adaptive as cm,hair_triangle_contact as ct
from lib.gnm_io import load_gnm_asset
from lib.scene import load_scene
from lib.hair_strands import prepare_scalp_binding
import native_dense_contact_math as maths
import native_dense_curve_io as pr
import native_root_transition_math as rt
import native_root_support_math as research
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=1:raise ValueError("Provide one authorized local pack path")
from dataclasses import replace
from lib.hair_strands import StrandBundle,make_native_hair_object
from lib.hair_rest_comb_adaptive import HeadSurface
from lib.hair_triangle_contact import TriangleSurface
directory=Path(args[0]); digest=hashlib.sha256((directory/"body.bin").read_bytes()).hexdigest()
if digest!="4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295":
 raise ValueError("Unexpected actual calibrated GNM pack")
a=load_gnm_asset(directory)
if a["manifest"]["sourceWeightsSha256"]!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
 raise ValueError("Unexpected GNM source")
character._ASSET=a
sc=load_scene(ROOT/"presets"/"athletic_walk.json")
sc["character"].update(hair="short_textured",hair_detail="native_strands",hair_present=True,hair_density=1.,hair_length_m=.10,hair_color="#24190f")
b=prepare_scalp_binding(a,1.)
if len(b.strand_ids)!=120000 or len(np.unique(b.root_faces))!=4720:raise ValueError("Unexpected root pool")
sc['animation']['clip']='idle'
e=character.evaluate_character(sc,0.)

def sel(b,ids):
 return replace(b,strand_ids=b.strand_ids[ids],root_faces=b.root_faces[ids],barycentric=b.barycentric[ids],radius=b.radius[ids])
prefix=np.unique(np.r_[np.arange(0,8192,128),[243,610,1352,1537,4970,5265,7679]]).astype(np.int64);small=sel(b,prefix)
raw=cm.build_scalp_rest_comb(a,e['rest'],e['body'],binding=small,style='short_textured',length_m=.10,wind=e['wind_force'])
assert raw.child_radius_gap_failures==0 and raw.guide_inside_count==0
strict=ct.correct_native_triangle_contact(a,e['body'],raw.bundle)
assert strict.accepted
changed=np.flatnonzero(np.any(strict.bundle.positions!=raw.bundle.positions,axis=(1,2)))
ids=np.arange(len(prefix))
bi=sel(small,ids);bundle=StrandBundle(strict.bundle.positions[ids],strict.bundle.radii[ids],bi,strict.bundle.guide_count)
sobj=make_native_hair_object("Adaptive baseline diagnostic",bundle,"#24190f")
v,r=pr.read_evaluated(sobj,len(ids))
assert v.shape==(len(ids),85,3) and np.array_equal(v[:,::12],bundle.positions) and np.array_equal(r[:,::12],bundle.radii)
surface=TriangleSurface(a,e['body']);proxy=HeadSurface(a,e['body'],bi.cap)
tri=e['body'][bi.cap[bi.faces[bi.root_faces]]].astype(float)
normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normals/=np.linalg.norm(normals,axis=1,keepdims=True)
before=[]; prevh=[]; prevr=[]; proximal=[]
for j,(orig,rad) in enumerate(zip(v,r)):
 q,h,hq,ok,amt=maths.refine(surface,proxy,orig,rad,normals[j])
 before.append(q);prevh.append(maths.inspect(surface,proxy,q,rad,normals[j],False)[0])
 proximal.append(maths.inspect(surface,proxy,q[:25],rad[:25],normals[j],False)[0])
before=np.array(before);prevh=np.array(prevh);proximal=np.array(proximal)
assert prevh.sum(axis=0).tolist()==[20,12,159,118,0] and np.count_nonzero(prevh.any(axis=1))==58
print('ROOT BASE',prevh.sum(axis=0).tolist(),proximal.sum(axis=0).tolist(),flush=True)
past=[]
for old,rad,n in zip(before,r,normals):
 q,ok,pa=rt.root_transition(surface,proxy,old,rad,n,allow_first=True);past.append(q)
past=np.array(past)
prev=np.array([maths.inspect(surface,proxy,q,rad,n,False)[0] for q,rad,n in zip(past,r,normals)])
pro=np.array([maths.inspect(surface,proxy,q[:25],rad[:25],n,False)[0] for q,rad,n in zip(past,r,normals)])
assert prev.sum(0).tolist()==[13,6,70,61,0] and pro.sum(0).tolist()==[0,0,18,43,0]
def arclength(path):
 ds=np.linalg.norm(np.diff(path,axis=0),axis=1);return np.r_[0.,np.cumsum(ds)]
def mid_curvature(path,k):
 if k==0 or k>=len(path)-1:return float('inf')
 a,b,c=path[k-1:k+2]
 ab=np.linalg.norm(b-a);bc=np.linalg.norm(c-b);ca=np.linalg.norm(a-c)
 twice=float(np.linalg.norm(np.cross(b-a,c-a)))
 return .5*ab*bc*ca/max(twice,1.e-12)
def proxy_details(point):
 y=proxy.query(np.array([point]));p=np.asarray(point)
 d=np.linalg.norm(proxy.positions-p,axis=1)
 idx=np.argpartition(d,2)[:2];idx=idx[np.argsort(d[idx])]
 return float(y.signed[0]),y.normal[0],float((d[idx[1]]-d[idx[0]])*.5)
def summarize_event(i,j,u,pos,rad,arc,nn,gap,margin=None):
 p=past[i].astype(float);orig=v[i].astype(float);n=normals[i]
 v0=orig[1]-orig[0];a0=rt._angle(v0,n)
 s=arclength(p)
 # Local source-normal departure bound if link lengths are retained.
 # Root departure is capped by original+30 and 60. Added turn <=12°
 # after every previously existing vertex; present root direction may roll.
 direction_alpha=min(60.,a0+30.)
 orig_turn=maths.turns(orig)
 endalpha=direction_alpha
 zmax=0.;dspan=np.diff(s)
 for k in range(j):
  if k>0:endalpha=min(90.,endalpha+orig_turn[k-1]+12.)
  zmax+=dspan[k]*np.sin(np.radians(endalpha))*(u if k==j-1 else 1.)
 need=rad-gap
 drive=n
 projection=float(np.dot(nn,n));required_lift=need/max(projection,1.e-9)
 curv=mid_curvature(p,min(j,83))
 # Maximum reachable local fixed-plane support in source-normal cone;
 # use an arbitrary initial azimuth and total angular turn budget.
 # Only a bound under preserved link lengths, not globally impossible.
 a0p=maths.turns(orig)
 maxdot=0.;alpha=min(60.,a0+30.);sourceangle=np.degrees(np.arccos(np.clip(np.dot(n,nn),-1.,1.)))
 for k in range(j):
  if k>0:alpha=min(90.,alpha+a0p[k-1]+12.)
  # face elevation lower than alpha, not angle from n. Since allowed
  # elevation is capped, can point closest toward the plane normal by azimuth.
  minimum_angular_distance=max(0.,90.-alpha-sourceangle)
  maxdot+=dspan[k]*np.cos(np.radians(minimum_angular_distance))*(u if k==j-1 else 1.)
 # Actual projected gap using plane through measured witness:
 root_gap=gap+float(np.dot(p[0]-pos,nn))
 return dict(j=j,u=u,s_um=arc*1.e6,r_um=rad*1.e6,gap_um=gap*1.e6,need_um=need*1.e6,normal_dot=projection,driving_lift_um=required_lift*1.e6,source_cap_z_um=zmax*1.e6,plane_root_gap_um=root_gap*1.e6,plane_cap_um=(root_gap+maxdot)*1.e6,nearest_stable_bound_um=None if margin is None else margin*1.e6,local_curvature_radius_mm=curv*1.e3)
for i,(p,rad,n) in enumerate(zip(past,r,normals)):
 if not prev[i].any():continue
 p=p.astype(float);orig=v[i].astype(float);s=arclength(p);ev_pro=[];ev_mid=[]
 for j in range(1,85):
  nn,g,_=surface.gap(p[j])
  if s[j]>2.*rad[0] and g<rad[j]:
   (ev_pro if s[j]<.001 else ev_mid).append(('triangle',summarize_event(i,j,1.,p[j],rad[j],s[j],nn,g)))
  pg,pn,margin=proxy_details(p[j])
  if s[j]>2.*rad[0] and pg<rad[j]:
   (ev_pro if s[j]<.001 else ev_mid).append(('proxy',summarize_event(i,j,1.,p[j],rad[j],s[j],pn,pg,margin)))
  for u in (.25,.5,.75):
   t=s[j-1]+u*(s[j]-s[j-1]);x=p[j-1]*(1-u)+p[j]*u;radius=rad[j-1]*(1-u)+rad[j]*u
   nn,g,_=surface.gap(x)
   if t>2.*rad[0] and g<radius:
    (ev_pro if t<.001 else ev_mid).append(('triangle',summarize_event(i,j,u,x,radius,t,nn,g)))
 def worst(ev,kind):return max((e for tag,e in ev if tag==kind),key=lambda e:e["need_um"],default=None)
 row=dict(id=int(prefix[i]),orig_first_len_um=float(np.linalg.norm(orig[1]-orig[0])*1e6),first_len_um=float(s[1]*1e6),r0_um=float(rad[0]*1e6),a0=rt._angle(orig[1]-orig[0],n),a=rt._angle(p[1]-p[0],n), proximal=[len(ev_pro),worst(ev_pro,'triangle'),worst(ev_pro,'proxy')],mid=[len(ev_mid),worst(ev_mid,'triangle'),worst(ev_mid,'proxy')])
 x=p[0];yd=proxy.query(x[None,:]);dvec=proxy.positions-x;d2=(dvec*dvec).sum(1);smallest=int(np.argmin(d2))
 dv=proxy.positions-proxy.positions[smallest];valid=np.linalg.norm(dv,axis=1)>1.e-12
 margin=float(np.min((d2[valid]-d2[smallest])/(2.*np.linalg.norm(dv[valid],axis=1))))
 rootgap=float(yd.signed[0]);R=float(rad[0]);s0=2.*R+1.e-6
 rstart=float(np.interp(s0,s,rad));possiblemax=rootgap+s0*float(np.linalg.norm(yd.normal[0]))
 radius_floor=float(np.min(rad[:25]));support=float(np.linalg.norm(p[24]-x));same_pos=~valid;identical_normals=np.allclose(proxy.normals[same_pos],yd.normal[0],rtol=0.,atol=1e-8)
 row.update(root_proxy_um=rootgap*1.e6,root_voronoi_ball_um=margin*1.e6,start_um=s0*1.e6,start_radius_um=rstart*1.e6,start_proxy_upper_um=possiblemax*1.e6,radius_floor_um=radius_floor*1e6,strict_arc_ball_impossible=bool(identical_normals and support>s0+1e-7 and margin>s0+1e-7 and possiblemax+1e-7<radius_floor))
 print('RESIDUAL',json.dumps(row,default=lambda x:x.item()),flush=True)

for j in np.flatnonzero(pro.any(1)):
 p=past[j];rad=r[j]
 cert=research.all_possible_nearest_planes(proxy,p[0],rad[0],np.min(rad[:25]),np.linalg.norm(p[24].astype(float)-p[0]))
 print("ALL_PLANES",int(prefix[j]),json.dumps(cert),flush=True)
results=[];candidate=past.copy();physical_before=[];fixed_before=[];where=[]
for j,(p,rad,n) in enumerate(zip(past,r,normals)):
 if not pro[j].any():continue
 x,detail=research.solve_root_lift(surface,proxy,p,rad,n,v[j])
 candidate[j]=x;f=research.fixed_arc_probe(surface,proxy,p,rad);q=research.fixed_arc_probe(surface,proxy,x,rad)
 if detail["reason"]=="accepted":assert not q.any()
 else:assert np.array_equal(x,p)
 results.append(dict(id=int(prefix[j]),detail=detail,fixed_before=f.tolist(),fixed_after=q.tolist()))
 where.append(j);fixed_before.append(f)
print("FAMILY",json.dumps(results,default=lambda x:x.item()),flush=True)
obj=pr.make_poly('Bounded witness based root emergence',candidate,r);obj.data.materials.append(sobj.data.materials[0])
pp,rr=pr.read_evaluated(obj,len(candidate))
assert np.array_equal(pp,candidate) and np.array_equal(rr,r) and np.array_equal(pp[:,0],v[:,0]) and np.array_equal(pp[:,24::12],v[:,24::12])
after=np.array([maths.inspect(surface,proxy,q,rad,n,False)[0] for q,rad,n in zip(pp,rr,normals)])
afterprox=np.array([maths.inspect(surface,proxy,q[:25],rad[:25],n,False)[0] for q,rad,n in zip(pp,rr,normals)])
fixafter=np.array([research.fixed_arc_probe(surface,proxy,pp[j],rr[j]) for j in where])
changed=np.any(pp!=past,axis=(1,2))
shape=np.array([rt.assess_shape(orig.astype(float),q.astype(float),n,True) for orig,q,n in zip(v,pp,normals)])
print("NATIVE FINAL",json.dumps(dict(prox_before=int(pro.any(1).sum()),prox_after=int(afterprox.any(1).sum()),whole_before=int(prev.any(1).sum()),whole_after=int(after.any(1).sum()),after_tot=after.sum(0).tolist(),after_prox=afterprox.sum(0).tolist(),supp_fixed_before=np.array(fixed_before).sum(0).tolist(),supp_fixed_after=fixafter.sum(0).tolist(),supp_fixed_rows_before=int(np.any(fixed_before,axis=1).sum()),supp_fixed_rows_after=int(np.any(fixafter,axis=1).sum()),roots_and_knots_equal=True,radii_equal=True,changed=int(changed.sum()),changed_ids=prefix[changed].tolist(),shape_ok_changed=int(np.sum(shape[changed,0])),whole_arc_bounds=[shape[:,1].min(),shape[:,1].max()],max_shift_mm=float(shape[:,2].max()*1e3),max_added_turn_deg=float(shape[:,3].max()),max_first_knot_mm=float(shape[:,5].max()*1e3))),flush=True)

if np.any(after) or np.any(fixafter):raise ValueError("Residual actual contact/proxy failures: HOLD")
