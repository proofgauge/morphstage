
"""Fixed medium facial groom: source-plane oriented disk audit, no shape edits.
Official local asset only; no downloads, no scalp creation, no production.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_midlength.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS
"""
from pathlib import Path
import hashlib,json,sys,copy
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset,groom_source_asset
from lib import character,facial_groom as fg
from lib.scene import load_scene,validate_scene_dict
from lib.facial_runtime import FacialRuntime
from lib.hair_strands import srgb_to_linear,hex_to_rgb
import native_dense_curve_io as pr

ARGS=sys.argv[sys.argv.index("--")+1:]
if len(ARGS)!=2:raise ValueError("Pass two authorized local official paths")
pack,weights=map(Path,ARGS)
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
def bit_equal(a,b):
 return bool(np.array_equal(np.ascontiguousarray(a,dtype=np.float32).view(np.uint32),np.ascontiguousarray(b,dtype=np.float32).view(np.uint32)))
a=load_gnm_asset(pack);groups=a["facial_groom_groups"]
verified=fg.read_verified_facial_groups(weights,a)
assert len(groups)==21 and set(groups)==set(fg.GROUPS)==set(verified)
assert all(np.array_equal(groups[k],verified[k]) for k in fg.GROUPS)
character._ASSET=a
REGIONS=("brows","jaw","mustache")
KEYS={r:"facial_"+r for r in REGIONS}
REFERENCE={"brows":(.006,"#442200"),"jaw":(.016,"#332211"),"mustache":(.012,"#221100")}
MEDIUM={"brows":(.008,"#694B36"),"jaw":(.025,"#6A523F"),"mustache":(.015,"#9B8069")}
SAMPLE_N={"brows":36,"jaw":48,"mustache":36}
BORDER_N=8
def scene(settings,present=None):
 s=load_scene(ROOT/"presets"/"athletic_walk.json");s["animation"]["clip"]="idle"
 s["render"].update(engine="cycles",format="png_seq",device="CPU")
 s["character"].update(hair_present=False,facial_groom_detail="native_strands",beard="full")
 for reg in REGIONS:
  length,color=settings[reg];s["character"][KEYS[reg]]=dict(present=True if present is None else present[reg],density=1.,length_m=length,color=color)
 return validate_scene_dict(s)
e0=character.evaluate_character(scene(MEDIUM),0.)
assert groom_source_asset(e0) is a and len(e0['beard'])==0 and len(e0['beard_indices'])==0
runtime=FacialRuntime();objects={}
runtime.sync(e0,keys=KEYS,objects=objects,root=None)
assert set(objects)==set(KEYS.values()) and set(runtime.states)==set(KEYS.values())
def pointer_map():
 return {k:int(obj.as_pointer()) for k,obj in objects.items()}
def color_read(obj,s):
 shader=next(n for n in obj.data.materials[0].node_tree.nodes if n.type=="BSDF_HAIR_PRINCIPLED")
 color=np.asarray(shader.inputs["Color"].default_value,float)
 wanted=np.asarray((*srgb_to_linear(hex_to_rgb(s)),1.),float)
 assert np.max(np.abs(color-wanted))<=1.e-6
 return color.tolist()
def control_read(obj,n):
 flat=np.empty(n*8*3,np.float32);obj.data.attributes["position"].data.foreach_get("vector",flat)
 b=flat.reshape(n,8,3);p=np.stack((b[:,:,0],b[:,:,2],-b[:,:,1]),axis=-1)
 rr=np.empty(n*8,np.float32);obj.data.attributes["radius"].data.foreach_get("value",rr)
 return p,rr.reshape(n,8)
def snapshot(e,settings,*,strict=True):
 body=e["body"];out={}
 for reg in REGIONS:
  key=KEYS[reg];binding=runtime.states[key]["binding"];obj=objects[key];n=len(binding.strand_ids)
  p8,r8=control_read(obj,n);bundle=fg.build_facial_strands(a,e["rest"],body,binding,length_m=settings[reg][0])
  assert bit_equal(p8,bundle.positions) and bit_equal(r8,bundle.radii)
  p,r=pr.read_evaluated(obj,n)
  assert p.shape==(n,85,3) and r.shape==(n,85)
  knots_exact=bit_equal(p[:,::12],p8) and bit_equal(r[:,::12],r8)
  if strict:assert knots_exact
  source_tri=binding.cap[binding.faces[binding.root_faces]]
  tri=body[source_tri].astype(float)
  canonical=np.einsum("ni,nij->nj",binding.barycentric.astype(float),tri)
  error=np.linalg.norm(p[:,0].astype(float)-canonical,axis=1)
  assert error.max()<=5.e-7
  arc=np.linalg.norm(np.diff(p.astype(float),axis=1),axis=2).sum(1)
  control_arc=np.linalg.norm(np.diff(p8.astype(float),axis=1),axis=2).sum(1)
  out[reg]=dict(binding=binding,p=p,r=r,p8=p8,r8=r8,canonical=canonical,tri=source_tri,source_normals=None,arc=arc,
      color=color_read(obj,settings[reg][1]),max_root_error_um=float(error.max()*1e6),control_arc=control_arc,knots_exact=knots_exact,
      knot_position_max_error_mm=float(np.linalg.norm(p[:,::12].astype(float)-p8,axis=2).max()*1e3),
      knot_radius_max_error_um=float(np.abs(r[:,::12].astype(float)-r8).max()*1e6))
 return out
old= snapshot(e0,MEDIUM);ptr0=pointer_map();states0={k:runtime.states[k]["binding"] for k in objects}
# Sample chosen exclusively from immutable root ID/area ordering and cap
# boundary membership, before the new length or any strict contact tests.
sample={}
for reg in REGIONS:
 b=old[reg]["binding"];order=np.argsort(b.strand_ids,kind="stable")
 idx=order[np.linspace(0,len(order)-1,SAMPLE_N[reg],dtype=np.int64)]
 edge=np.sort(np.concatenate((b.faces[:,[0,1]],b.faces[:,[1,2]],b.faces[:,[2,0]]),axis=0),axis=1)
 uniq,num=np.unique(edge,axis=0,return_counts=True)
 boundary={tuple(x) for x in uniq[num==1].tolist()}
 border=np.array([any(tuple(sorted((int(f[i]),int(f[j])))) in boundary for i,j in ((0,1),(1,2),(2,0))) for f in b.faces],bool)
 bord_order=order[border[b.root_faces[order]]]
 if not len(bord_order):raise ValueError("No facial source-boundary sample")
 bord=bord_order[np.linspace(0,len(bord_order)-1,min(BORDER_N,len(bord_order)),dtype=np.int64)]
 rows=np.unique(np.r_[idx,bord]);sample[reg]=rows
 info=dict(region=reg,full_count=len(order),area_cm2=b.area_cm2,cap_faces=len(b.faces),area_rank_n=len(idx),boundary_rank_n=len(bord),
     boundary_total=len(bord_order),sample_n=len(rows),ids=b.strand_ids[rows].astype(int).tolist(),
     source_face_ids=b.root_faces[rows].astype(int).tolist(),boundary_sample=border[b.root_faces[rows]].astype(int).tolist(),
     digest=hashlib.sha256(np.ascontiguousarray(b.strand_ids[rows],dtype="<i4").tobytes()).hexdigest())
 print("SAMPLE",json.dumps(info),flush=True)

# Fresh medium only; same predeclared rank/border samples, no contact-selected roots.
# All coordinates stay local. Source-plane geometry; not a full contact audit.
def bary_on_tri(q, tri):
    u=tri[1]-tri[0];v=tri[2]-tri[0];d=q-tri[0]
    g=np.array([[u@u,u@v],[u@v,v@v]])
    uv=np.linalg.solve(g,[u@d,v@d])
    return np.array([1.-uv.sum(),*uv])
def qt(a):
    return np.quantile(np.asarray(a),[0,.05,.25,.5,.75,.95,1]).tolist()
rows=[]
for reg in REGIONS:
    data=old[reg]
    for index in sample[reg]:
        p=data["p"][index].astype(float);r=data["r"][index].astype(float)
        p8=data["p8"][index].astype(float);tri=e0["body"][data["tri"][index]].astype(float)
        can=data["canonical"][index]; normal=np.cross(tri[1]-tri[0],tri[2]-tri[0])
        normal/=np.linalg.norm(normal)
        vector=p[1]-p[0];direction=vector/np.linalg.norm(vector)
        ctrl=p8[1]-p8[0];ctrl/=np.linalg.norm(ctrl)
        angle=float(np.degrees(np.arcsin(np.clip(direction@normal,-1.,1.))))
        angle_control=float(np.degrees(np.arcsin(np.clip(ctrl@normal,-1.,1.))))
        d=np.diff(p,axis=0);length=np.linalg.norm(d,axis=1)
        cumulative=np.r_[0.,np.cumsum(length)]
        # Strict prior source exception ends at 2*root radius; test 0.2 micrometers beyond.
        ss=2.*r[0]+2.e-7
        k=int(np.searchsorted(cumulative,ss,side="right")-1)
        assert 0<=k<84 and length[k]>0
        u=(ss-cumulative[k])/length[k]
        pos=p[k]+u*d[k];rad=r[k]+u*(r[k+1]-r[k])
        tangent=d[k]/length[k];h=float((pos-can)@normal)
        q=pos-h*normal
        capsule_inside=bool(np.min(bary_on_tri(q,tri))>=1.e-7)
        v=normal-(normal@tangent)*tangent
        norm2=float(v@v)
        if norm2>1e-14:
            disk_q=pos-h/norm2*v
            disk_r=abs(h)/np.sqrt(norm2)
            disk_inside=bool(np.min(bary_on_tri(disk_q,tri))>=1.e-7)
        else:
            disk_r=float("inf");disk_inside=False
        # Guards require actual intersection point strictly within triangle, and at least .1um
        # radius margin, not a near tangent contact or exact border rounding.
        capsule_definite=bool(capsule_inside and abs(h)<rad-1.e-7)
        disk_definite=bool(disk_inside and disk_r<rad-1.e-7)
        rows.append(dict(region=reg,id=int(data["binding"].strand_ids[index]),
            angle_deg=angle,control_angle_deg=angle_control,root_radius_um=float(r[0]*1e6),
            source_distance_after_2r_um=h*1e6,rad_after_2r_um=float(rad*1e6),
            capsule_projection_inside=capsule_inside,capsule_intersection_definite=capsule_definite,
            disk_plane_intersection_inside=disk_inside,disk_intersection_definite=disk_definite,
            disk_margin_um=(float((rad-disk_r)*1e6) if np.isfinite(disk_r) else None)))
summary={}
for reg in (*REGIONS,"all"):
    subset=[x for x in rows if reg=="all" or x["region"]==reg]
    summary[reg]={"n":len(subset),"angle_deg_quantiles":qt([x["angle_deg"] for x in subset]),
                 "control_angle_deg_quantiles":qt([x["control_angle_deg"] for x in subset]),
                 "root_radius_um_quantiles":qt([x["root_radius_um"] for x in subset]),
                 "angle_below_30":sum(x["angle_deg"]<30 for x in subset),
                 "angle_below_disk_lim":sum(x["angle_deg"]<np.degrees(np.arctan(.5)) for x in subset),
                 "capsule_plane_definite":sum(x["capsule_intersection_definite"] for x in subset),
                 "oriented_disk_definite":sum(x["disk_intersection_definite"] for x in subset)}
print("ROOT_ANGLE_JSON",json.dumps({"summary":summary,"rows":rows},allow_nan=False,default=lambda x:x.item()),flush=True)
