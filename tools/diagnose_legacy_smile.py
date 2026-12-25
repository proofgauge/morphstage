"""Fixed existing smile diagnostic, not a new expression proposal.
Exact earlier neutral, existing .2 smile corrective, jaw/blink/eyes fixed.
Observe old pose failures; never use old diagnosis as a production acceptance.
"""
from __future__ import annotations
import argparse,ast,hashlib,json,math,runpy,sys,time
from pathlib import Path
from unittest.mock import patch
import numpy as np
import bpy
from mathutils import Vector
FIXTURE="d2b1bac4e45d9381275fdd1eff74f400bf797244"
PAIR_SOURCE="c1e3941bc632f4545b1fef5c296e2fa396403e77"
WEIGHTS="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
DECODER="c49f8c409bb179ead7765aaea1606eaf3b7d2220064f8bdfe3db4a1b833eec4a"
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def checked(p,want):
    b=p.read_bytes()
    if blob(b)!=want:raise ValueError("Unexpected verified source "+p.name)
    return b
def exact_hit_function(path):
    src=checked(path,PAIR_SOURCE).decode("utf8");tree=ast.parse(src)
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="triangles_hit")
    ns={"np":np};exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),"exec"),ns)
    return ns["triangles_hit"]
def pairsets(g,t,A,B,hit,nonadjacent=True):
    # Same actual finite segment/triangle predicates, bounded broad-phase
    # chunks; source face IDs retained, never clip to a jaw projection.
    a=g[t[A]].astype(np.float64);b=g[t[B]].astype(np.float64);result=[set(),set()]
    if not len(a) or not len(b):return result
    lo=a.min(1);hi=a.max(1);bl=b.min(1);bh=b.max(1)
    use=((lo<=bh.max(0))&(hi>=bl.min(0))).all(1);A=A[use];a=a[use];lo=lo[use];hi=hi[use]
    for k in range(0,len(b),256):
        l=bl[k:k+256];h=bh[k:k+256]
        i,j=np.where(((lo[:,None]<=h[None])&(hi[:,None]>=l[None])).all(2));j+=k
        if not len(i):continue
        if nonadjacent:
            ok=~(t[A[i],:,None]==t[B[j],None,:]).any((1,2));i=i[ok];j=j[ok]
        if not len(i):continue
        x=a[i];y=b[j]
        for si,theta in enumerate((1e-12,1e-15)):
            z=hit(x,y,theta)
            result[si].update((min(int(u),int(v)),max(int(u),int(v))) for u,v in zip(A[i[z]],B[j[z]]))
    return result
def geom_strain(g,h,t,ids):
    f=t[ids];a=g[f].astype(np.float64);b=h[f].astype(np.float64)
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    L0=np.linalg.norm(g[e[:,1]].astype(np.float64)-g[e[:,0]],axis=1);L1=np.linalg.norm(h[e[:,1]].astype(np.float64)-h[e[:,0]],axis=1)
    r=L1/L0
    U=a[:,1]-a[:,0];V=a[:,2]-a[:,0];u=b[:,1]-b[:,0];v=b[:,2]-b[:,0]
    ll=np.linalg.norm(U,axis=1);dot=np.sum(V*U,axis=1)/ll;N=np.cross(U,V);n=np.linalg.norm(N,axis=1);height=n/ll
    if np.any(ll<=0) or np.any(height<=0):raise ValueError("Degenerate old shape")
    Nnew=np.cross(u,v);ar=np.linalg.norm(Nnew,axis=1)/n
    # Intrinsic two-dimensional triangle deformation gradient; its SVD
    # gives principal stretches, distinct from clinical major strain.
    F=np.stack((u/ll[:,None],(v-u*(dot/ll)[:,None])/height[:,None]),axis=2)
    s=np.linalg.svd(F,compute_uv=False);strain=s-1.
    return dict(faces=len(f),edges=len(e),edge_ratio_min_max=[float(r.min()),float(r.max())],
        area_ratio_min_max=[float(ar.min()),float(ar.max())],max_principal_percent_range=(np.array([strain.min(),strain.max()])*100).tolist(),
        p95_abs_principal_percent=float(np.quantile(np.abs(strain),.95)*100),
        flips=int((np.sum(N*Nnew,axis=1)<=0).sum()),broad_violations=int(((r<.25)|(r>2)).sum()+((ar<.15)|(ar>3)).sum()))
def rigid(g,h,ids,t):
    X=g[ids].astype(np.float64);Y=h[ids].astype(np.float64);xm=X.mean(0);ym=Y.mean(0)
    U,S,V=np.linalg.svd((X-xm).T@(Y-ym));R=U@V
    if np.linalg.det(R)<0:U[:,-1]*=-1;R=U@V
    q=(X-xm)@R+ym
    err=np.linalg.norm(Y-q,axis=1)*1000
    ix=np.isin(t,ids).all(1);f=t[ix]
    ee=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    aa=np.linalg.norm(g[ee[:,1]].astype(np.float64)-g[ee[:,0]],axis=1);bb=np.linalg.norm(h[ee[:,1]].astype(np.float64)-h[ee[:,0]],axis=1)
    return dict(vertices=len(ids),fit_rms_mm=float(np.sqrt(np.mean(err*err))),fit_max_mm=float(err.max()),
        edge_ratio_min_max=[float(np.min(bb/aa)),float(np.max(bb/aa))],rigid_translation_center_mm=((ym-xm)*1000).tolist())
def rims(t,mask,g):
    e=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1),axis=0)
    rims=[]
    for label in ("upper_lip","lower_lip"):
        lp=mask(label);ms=mask("mouth_sock")
        E=e[lp[e].any(1)&ms[e].any(1)]
        ids=np.unique(E[lp[E]]);ids=ids[np.argsort(g[ids,0])];rims.append(ids)
    assert [len(r) for r in rims]==[29,29]
    return rims
def rim_metrics(g,h,edge):
    U,L=edge
    # Sorted transverse rim point proxy, not a donor/clinical landmark
    # correspondence; finite triangle contacts are evaluated separately.
    def rec(v):
        d=v[U].astype(np.float64)-v[L];m=len(U)//2
        return dict(x_match_max_mm=float(np.abs(d[:,0]).max()*1000),up_minus_low_gap_mm_p0_p50_p100=np.quantile(d[:,1]*1000,[0,.5,1]).tolist(),
            center_gap_mm=float(d[m,1]*1000),center_distance_mm=float(np.linalg.norm(d[m])*1000),
            pair_distances_mm_p0_p50_p100=np.quantile(np.linalg.norm(d,axis=1)*1000,[0,.5,1]).tolist(),
            max_width_upper_mm=float((v[U[-1],0]-v[U[0],0])*1000),max_width_lower_mm=float((v[L[-1],0]-v[L[0],0])*1000))
    ends=np.array([U[0],U[-1],L[0],L[-1]])
    d=(h[ends].astype(np.float64)-g[ends])*1000
    d*=np.c_[np.sign(g[ends,0]),np.ones(4),-np.ones(4)]
    return dict(neutral=rec(g),legacy_smile=rec(h),corner_rim_proxy_ids=ends.tolist(),corner_delta_out_up_back_mm=d.tolist())
def basis_diagnose(asset,z,g,edges,mask,decoder):
    n=z["expression_names"].tolist()
    basis=z["expression_basis"][[n.index("lower_face_region_000"),n.index("lower_face_region_001")]]
    delta=asset["correctives"]["smile"]
    linear=2.2*basis[0]+1.4*basis[1]
    protected=mask("eyes")|mask("eye_sockets")|mask("left_orbital_region")|mask("right_orbital_region")|mask("forehead_region")
    B=basis[:,protected,:].reshape(2,-1).T.astype(np.float64)
    # Full column rank means neither old PC mixture nor its sign reversal
    # can be exactly nonzero while preserving all these conservative
    # non-target orbital/forehead source vertices, absent NEW masking.
    sv=np.linalg.svd(B,compute_uv=False)
    U,L=edges;ends=np.array([U[0],U[-1],L[0],L[-1]])
    signed=basis[:,ends,:].astype(np.float64)*np.c_[np.sign(g[ends,0]),np.ones(4),-np.ones(4)][None]*1000
    with np.load(decoder,allow_pickle=False) as q:
        dim=int(q["kernel_4"].shape[1]);classes=int(q["condition_dim"])
    print("ORAL_BASIS_DIAG",json.dumps(dict(raw_exported_linear_max_error_m=float(np.abs(delta-linear).max()),
        body_expression_count=len(n),decoder_output_dim=dim,decoder_condition_classes=classes,
        official_semantic_decoder_bundled_v3_only=True,body_v4_semantic_compatibility_not_established=True,
        basis_out_up_back_mm_per_coefficient=signed.tolist(),negative_pc001_corner_direction_positive=bool(np.all(-signed[1]>0)),
        old_basis_protected_rank=int(np.linalg.matrix_rank(B)),protected_singular_values_m=sv.tolist(),
        nonzero_exact_protected_null_solution_exists=bool(np.linalg.matrix_rank(B)<2),
        positive_pc001_is_not_a_smile_direction=True,masking_or_candidate_not_applied=True),sort_keys=True),flush=True)
def main():
    p=argparse.ArgumentParser()
    for k in ("runtime","weights","decoder","asset-dir","render-base","out","fixture-probe","pair-source"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--lighting-source",type=Path);p.add_argument("--scene-source",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    f=runpy.run_path(str(a.fixture_probe),run_name="exact_prior_dependency") if blob(a.fixture_probe.read_bytes())==FIXTURE else None
    if f is None:raise ValueError("Unexpected exact portrait fixture")
    hit=exact_hit_function(a.pair_source);rt=a.runtime.resolve();f["load_runtime"](rt,a)
    from lib import character,plant
    from lib.gnm_io import load_gnm_asset
    from lib.scene import load_scene,validate_daylight_angular_diameter
    from lib.gnm_scene import GnmScene,add_ground,_update_mesh
    from lib.lighting import setup_lighting,apply_view_grade
    from lib.render import configure_render
    for k,v in f["ASSET"].items():assert f["sha"](a.asset_dir/k)==v
    assert f["sha"](a.weights)==WEIGHTS and f["sha"](a.decoder)==DECODER
    asset=load_gnm_asset(a.asset_dir);z=np.load(a.weights,allow_pickle=False)
    names=z["vertex_group_names"].tolist();G=z["vertex_groups"];t=z["triangles"].astype(np.int64).reshape(-1,3)
    assert np.array_equal(t,np.asarray(asset["indices"]).reshape(-1,3))
    mask=lambda k:G[names.index(k)]>0
    s=load_scene(rt/"presets/athletic_walk.json");s["animation"]["clip"]="idle";s["lighting"].setdefault("sun",{})["angular_diameter_deg"]=12.
    validate_daylight_angular_diameter(s);s["render"].update(width=512,height=512,samples=12,format="png_seq",device="CPU")
    orig=character.evaluate_animation
    def pose(value):
        def fn(*aa,**kk):
            q=orig(*aa,**kk)
            for n in ("left_eye","right_eye"):q.joint(n).yaw=0;q.joint(n).flex=0
            assert q.expression.get("blink",0)==0
            q.expression["smile"]=value;q.expression["jaw_open"]=0.;return q
        return fn
    with patch.object(character,"get_asset",lambda:asset),patch.object(character,"evaluate_animation",pose(0.)),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
        scene=GnmScene();_,_,e0=scene.build(s,0.)
    with patch.object(character,"get_asset",lambda:asset),patch.object(character,"evaluate_animation",pose(.2)),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
        e1=character.evaluate_character(s,0.)
    g=e0["body"];h=e1["body"]
    with np.load(a.render_base,allow_pickle=False) as q:assert np.array_equal(g,q["base"])
    assert np.array_equal(e0["joints"],e1["joints"]) and e0["colors"]==e1["colors"]
    ocular=mask("eyes")|mask("eye_sockets")
    assert np.array_equal(g[ocular],h[ocular])
    changed=np.any(g!=h,axis=1);d=np.linalg.norm(h.astype(np.float64)-g,axis=1)
    def groupstat(k):
        m=mask(k);return dict(vertices=int(m.sum()),changed=int((changed&m).sum()),max_mm=float(d[m].max()*1000))
    print("ORAL_ACTUAL_SOURCE_CHANGE",json.dumps(dict(source_geometry_changed_total=int(changed.sum()),
        outside_head_changed=int((changed&~mask("head")).sum()),old_smile_value=.2,jaw_open=0.,ocular_and_socket_bytes_exact=True,
        groups={k:groupstat(k) for k in ("left_orbital_region","right_orbital_region","forehead_region","upper_lip","lower_lip","upper_teeth_and_gums","lower_teeth_and_gums","tongue","mouth_sock","left_cheek_region","right_cheek_region")}),sort_keys=True),flush=True)
    rr=rims(t,mask,g);print("ORAL_RIMS",json.dumps(rim_metrics(g,h,rr),sort_keys=True),flush=True)
    basis_diagnose(asset,z,g,rr,mask,a.decoder);z.close()
    idx=lambda m:np.flatnonzero(m[t].all(1))
    up=idx(mask("upper_lip"));lo=idx(mask("lower_lip"));teethU=idx(mask("upper_teeth_and_gums"));teethL=idx(mask("lower_teeth_and_gums"));tongue=idx(mask("tongue"));ms=idx(mask("mouth_sock"))
    contacts=(("upper_lower_lips",up,lo),("lip_upper_dental",np.r_[up,lo],teethU),("lip_lower_dental",np.r_[up,lo],teethL),
        ("upper_lower_dental",teethU,teethL),("mouth_sock_dental",ms,np.r_[teethU,teethL]),("tongue_dental",tongue,np.r_[teethU,teethL]))
    # Full skin triangles, including oral socket; test every unaffected
    # skin triangle against every moved skin triangle via bounded chunks.
    skin=idx(mask("skin"));affected=skin[changed[t[skin]].any(1)]
    contacts+=(("full_skin_nonadjacent_self",skin,affected),)
    for name,A,B in contacts:
        p0=pairsets(g,t,A,B,hit);p1=pairsets(h,t,A,B,hit)
        print("ORAL_FINITE_CONTACT",json.dumps(dict(name=name,source_faces=[len(A),len(B)],
            neutral=[len(x) for x in p0],legacy_smile=[len(x) for x in p1],new=[len(x-y) for x,y in zip(p1,p0)],
            resolved=[len(y-x) for x,y in zip(p1,p0)]),sort_keys=True),flush=True)
    for name,M in (("upper_lip",mask("upper_lip")),("lower_lip",mask("lower_lip")),("mouth_sock",mask("mouth_sock")),
                    ("cheeks",mask("left_cheek_region")|mask("right_cheek_region")),("chin",mask("chin_region")),
                    ("nonocular_exterior_affected",mask("skin_exterior")&mask("head")&~ocular)):
        ff=idx(M);ff=ff if name!="nonocular_exterior_affected" else ff[changed[t[ff]].any(1)]
        print("ORAL_STRAIN",name,json.dumps(geom_strain(g,h,t,ff),sort_keys=True),flush=True)
    print("ORAL_DENTAL_RIGID",json.dumps(dict(upper=rigid(g,h,np.flatnonzero(mask("teeth")&mask("upper_teeth_and_gums")),t),
        lower=rigid(g,h,np.flatnonzero(mask("teeth")&mask("lower_teeth_and_gums")),t),
        lower_gums_included=rigid(g,h,np.flatnonzero(mask("lower_teeth_and_gums")),t)),sort_keys=True),flush=True)
    # Diagnostic observation of the original existing expression only.
    # Actual eye/socket positions are fixed; conservative orbital/forehead
    # leakage of the legacy expression is explicitly a failure above.
    for k in ("hair","beard"):
        if k in scene.objects:scene.objects[k].hide_render=True
    add_ground(s);light=s["lighting"];setup_lighting(light,None,float(light.get("hdri_strength",.6)),"photoreal");apply_view_grade(light)
    assert abs(bpy.data.objects["MS_Sun"].data.angle-math.radians(12))<1e-6
    em=g[asset["masks"]["eye"]|asset["masks"]["cornea"]].mean(0);target=Vector((float(em[0]),float(-em[2]),float(em[1]-.012)))
    cd=bpy.data.cameras.new("OldSmileDiagnosticCamera");cd.lens=58;cd.sensor_fit="VERTICAL";cd.sensor_height=24
    cam=bpy.data.objects.new("OldSmileDiagnosticCamera",cd);bpy.context.collection.objects.link(cam);bpy.context.scene.camera=cam
    def view(yaw):
        r=math.radians(yaw);cam.location=target+Vector((math.sin(r)*.53,-math.cos(r)*.53,.005))
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();bpy.context.view_layer.update()
    out=a.out.resolve();out.mkdir(exist_ok=False,parents=True);configure_render(s,out);sc=bpy.context.scene
    sc.render.threads_mode="FIXED";sc.render.threads=2;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False;sc.cycles.seed=47;assert sc.cycles.device=="CPU"
    view(7);rig=f["lighting_signature"]();signature=f["graph_signature"]
    mats={k:signature(obj.data.materials[0].node_tree) for k,obj in scene.objects.items() if len(obj.data.materials)}
    geo=f["geometry_signature"]();changed_body_objs={scene.objects[k].name for k in ("skin","eye","cornea","teeth","tongue")};times={};cams={}
    def verify(p):
        for k in ("skin","eye","cornea","teeth","tongue"):
            o=scene.objects[k];v=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get("co",v);v=v.reshape(-1,3)
            q=np.asarray(p[:,[0,2,1]],np.float32);q[:,1]*=-1
            assert np.array_equal(q,v)
        assert f["lighting_signature"]()==rig
        assert all(signature(scene.objects[k].data.materials[0].node_tree)==r for k,r in mats.items())
        cur=f["geometry_signature"]()
        assert all(cur[k]==v for k,v in geo.items() if k not in changed_body_objs)
    for label,p in (("neutral",g),("legacy-smile",h)):
        # Actual old evaluated runtime arrays, no new deformer or mask;
        # unchanged eye/cornea referenced source vertices are exact even
        # though each mesh also stores unused full-body coordinates.
        for k in ("skin","eye","cornea","teeth","tongue"):_update_mesh(scene.objects[k],p)
        for yaw in (7,30):
            view(yaw);verify(p);cs=f["camera_signature"](sc)
            if label=="neutral":cams[yaw]=cs
            else:assert cs==cams[yaw]
            name=f"{label}-{yaw}";sc.render.filepath=str(out/(name+".png"));st=time.perf_counter();bpy.ops.render.render(write_still=True);times[name]=time.perf_counter()-st
            verify(p);assert cs==f["camera_signature"](sc)
            print("ORAL_OLD_MATCHED_RENDER",name,times[name],flush=True)
    # Restore exact old neutral scene positions.
    for k in ("skin","eye","cornea","teeth","tongue"):_update_mesh(scene.objects[k],g)
    verify(g)
    print("ORAL_DONE",json.dumps(dict(times=times,legacy_only_no_new_candidate=True,geometry_and_mats_restored=True,eye_socket_and_optical_source_exact=True,
        no_new_production_change=True,exact_runtime_old_poses=True),sort_keys=True),flush=True)
if __name__=="__main__":main()
