"""Actual fixed standing GNM actor: one 8-degree finite world gaze shift.
Dense 1ms trajectory, strict/sensitive sampled finite contact, actual runtime
readback. No source asset or runtime changes. No blink-cache generalization.
"""
from __future__ import annotations
import argparse,ast,hashlib,json,math,sys,types,time,runpy
from pathlib import Path
from unittest.mock import patch
import numpy as np
from diagnose_world_gaze_fixture import *
from diagnose_world_gaze_fixture import _NORM

ASSET={"body.bin":"5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7",
       "body.json":"f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b",
       "rig.json":"2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017",
       "parts.bin":"bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4"}
RUNTIME={"blender/lib/gnm_io.py":"6333bef7a8abc661453bea07438fed5f230e6846",
         "blender/lib/motion.py":"486238afd07a3807cb420040c82500217c7a44b7",
         "blender/lib/lbs.py":"43e508675bd640c1645156ac80e3928d3a02ea44",
         "blender/lib/character.py":"53d15e33b0657c53b7473a43bbed921e0a9acb5d",
         "blender/lib/orient.py":"e321d467ed69b65f028c8f8c7bfc0477cebe0775",
         "blender/lib/plant.py":"22704fb76efd239f50638e6113d1b7f603d96d29",
         "blender/lib/lighting.py":"e23b22753014fd8acaeb679666bdfb610d1d2b01",
         "blender/lib/scene.py":"27874127706bdfe49ba48697475357aa4034649d",
         "blender/lib/meshgen.py":"e1aee06ea63982b216745d63019cf2a21e203af7",
         "presets/athletic_walk.json":"f498609802e6da1125ec3b54f3d1da30d1e98e64",
         "tests/test_face_relief.py":"c183b58cb7f7c95dbd46bf393e018e08695c3ec2"}
WEIGHTS="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
TRI_SHA="c858a19e18ab59247776a77d04437666640def8471dd0b4388d9349c796b9aad"

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def blob(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def checked(path,want):
    b=path.read_bytes()
    if blob(b)!=want:raise ValueError("Unexpected pinned source: "+path.name)
    return b
def load_runtime(args):
    rt=args.runtime.resolve();src={}
    for name,want in RUNTIME.items():
        p={"blender/lib/lighting.py":args.lighting_source,"blender/lib/scene.py":args.scene_source}.get(name) or rt/name
        src[name]=checked(p,want)
    sys.path[:0]=[str(rt/"blender")]
    import lib
    for n in ("lighting","scene"):
        path=f"blender/lib/{n}.py";full=f"lib.{n}"
        m=types.ModuleType(full);m.__package__="lib";m.__file__=str(rt/path)
        sys.modules[full]=m;setattr(lib,n,m);exec(compile(src[path],m.__file__,"exec"),m.__dict__)
    source=checked(args.ray_source,"a5a5f475f465bec43ddf85888c2d331e51d58118")
    ray={"__name__":"research_exact_ray"};exec(compile(source,str(args.ray_source),"exec"),ray)
    tree=ast.parse(src["tests/test_face_relief.py"])
    defs=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ("_perspective","_depth_region","projected_aperture")]
    assert len(defs)==3; vis={"np":np}
    exec(compile(ast.Module(body=defs,type_ignores=[]),"pinned actual aperture test","exec"),vis)
    return ray["CorneaRayIndex"],vis

def triangles_hit(p,q,threshold):
    """Prior strict finite segment/triangle predicate; no coplanar/swept claim."""
    def segment(start,end,t):
        e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0];d=end-start;cross=np.cross(d,e2);det=np.einsum("ij,ij->i",e1,cross)
        ok=np.abs(det)>threshold;inv=np.divide(1.,det,out=np.zeros_like(det),where=ok)
        off=start-t[:,0];u=np.einsum("ij,ij->i",off,cross)*inv;a=np.cross(off,e1);v=np.einsum("ij,ij->i",a,d)*inv
        s=np.einsum("ij,ij->i",e2,a)*inv;eps=1e-6
        return ok&(u>eps)&(v>eps)&(u+v<1-eps)&(s>eps)&(s<1-eps)
    found=np.zeros(len(p),bool)
    for i,j in ((0,1),(1,2),(2,0)):
        found|=segment(p[:,i],p[:,j],q);found|=segment(q[:,i],q[:,j],p)
    return found

def exact_pairs(g,skin,ocular):
    # Actual all-skin broad phase; no anatomical-mask exclusion before search.
    p=g[skin].astype(np.float64);q=g[ocular].astype(np.float64);lo=p.min(1);hi=p.max(1)
    qlo=q.min(1);qhi=q.max(1);ids=np.flatnonzero(((lo<=qhi.max(0))&(hi>=qlo.min(0))).all(1))
    si,oi=np.where(((lo[ids,None]<=qhi[None])&(hi[ids,None]>=qlo[None])).all(2))
    si=ids[si]
    if not len(si):return [set(),set()]
    x=p[si];y=q[oi]
    return [set(zip(si[hit].tolist(),oi[hit].tolist())) for hit in
            (triangles_hit(x,y,1e-12),triangles_hit(x,y,1e-15))]

def main():
    p=argparse.ArgumentParser()
    for n in ("runtime","weights","asset-dir","ray-source"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--lighting-source",type=Path);p.add_argument("--scene-source",type=Path)
    args=p.parse_args();st=time.perf_counter()
    ray,vis=load_runtime(args)
    from lib import character,plant
    from lib.scene import load_scene
    from lib.gnm_io import load_gnm_asset,actor_eye_asset,apply_morphs
    from lib.motion import evaluate_animation,solve_pose,clone_pose
    from lib.lbs import linear_blend_skin
    for k,want in ASSET.items():
        if sha(args.asset_dir/k)!=want:raise ValueError("Exact main eye-pivot pack differs: "+k)
    if sha(args.weights)!=WEIGHTS:raise ValueError("Unexpected official source")
    with np.load(args.weights,allow_pickle=False) as z:
        group_names=z["vertex_group_names"].tolist();groups=z["vertex_groups"]
        tri=np.ascontiguousarray(z["triangles"].reshape(-1,3),dtype="<u4")
    if groups.shape!=(53,37105) or hashlib.sha256(tri.tobytes()).hexdigest()!=TRI_SHA:raise ValueError("Unexpected source topology")
    def mask(n):
        g=groups[group_names.index(n)];assert np.all((g==0)|(g==1));return g.astype(bool)
    a0=load_gnm_asset(args.asset_dir);s=load_scene(args.runtime/"presets/athletic_walk.json")
    ch=s["character"];a=actor_eye_asset(a0,ch["morphs"])
    assert a["eye_bind"] is not None and a["manifest"]["sourceWeightsSha256"]==WEIGHTS
    assert np.array_equal(a["indices"].reshape(-1,3),tri) and np.array_equal(mask("head"),a["masks"]["head"])
    s["animation"]["clip"]="stand";s["animation"]["life"]={"blink":False,"breath":False,"saccade":False}
    assert not ch.get("placement")
    animation={**s["animation"],"posture":ch.get("posture"),"gait":ch.get("gait"),"pose":ch.get("pose")}
    # Freeze the same actual standing body at t=0, eye/head motion only.
    base=evaluate_animation(animation,0.)
    assert base.support=="stand" and not np.any(base.orient) and base.expression.get("blink",0)==0.
    for n in ("left_eye","right_eye"):
        e=base.joint(n);e.yaw=e.flex=e.roll=0.
    names=a["manifest"]["jointNames"];ids=np.array([names.index(n) for n in ("left_eye","right_eye")])
    head=names.index("head");assert np.all(a["joint_parent"][ids]==head)
    # Main rig has no eye ROM entry. Research narrow bounds are explicit.
    assert all(names[i] not in a["rig"]["rom"] for i in ids)
    j0,R0,_,extra=solve_pose(a,clone_pose(base));rest=apply_morphs(a,ch["morphs"],extra);assert extra["blink"]==0.
    def skinning(j,R):
        return linear_blend_skin(rest,a["joint_bind"],a["skin_index"],a["skin_weight"],j,R)
    g0=skinning(j0,R0)
    with patch.object(character,"get_asset",lambda:a0),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
        default=character.evaluate_character(s,0.)
    assert np.array_equal(default["body"],g0) and np.array_equal(default["joints"],j0)
    # Data stays private; retain only aggregate evidence.
    sk=a["parts"]["skin"].reshape(-1,3);eye=a["parts"]["eye"].reshape(-1,3);cf=a["parts"]["cornea"].reshape(-1,3)
    xyz=a["positions"];socket=mask("eye_sockets");outside=mask("skin_exterior")
    orbital=mask("left_orbital_region")|mask("right_orbital_region")
    sf=sk[socket[sk].all(1)];edges=np.sort(np.concatenate([sf[:,[0,1]],sf[:,[1,2]],sf[:,[2,0]]]),axis=1)
    ue,cnt=np.unique(edges,axis=0,return_counts=True);boundary=np.unique(ue[cnt==1])
    ocular=[];pupils=[];axis=[];offset=[];refs=[];rings=[];outer=[];subsets=[];all_oc=[]
    for k,side in zip(ids,(1,-1)):
        cfi=cf[(xyz[cf,0]*side>0).all(1)];efi=eye[(xyz[eye,0]*side>0).all(1)]
        oi=np.unique(cfi);pi=np.flatnonzero(a["masks"]["pupil"]&(xyz[:,0]*side>0))
        # Exact native ocular geometry rigid to ONE source eye joint.
        all_i=np.unique(np.r_[cfi.ravel(),efi.ravel()])
        assert len(pi)>0 and np.all(a["skin_index"][all_i][a["skin_weight"][all_i]>1e-6]==k)
        assert np.max(np.abs(a["skin_weight"][all_i].sum(1)-1))<1e-6
        ctr=fit_center(rest[oi]);ax=unit(rest[pi].mean(0,dtype=np.float64)-ctr)
        oc=ctr-a["joint_bind"][k];assert np.linalg.norm(oc)<.0004
        ocular.append(cfi);pupils.append(pi);axis.append(ax);offset.append(oc);refs.append(ctr);all_oc.append(all_i)
        ring=boundary[xyz[boundary,0]*side>0];assert len(ring)==40;rings.append(ring)
        v=rest[oi];ex=np.ptp(v,axis=0);mid=(v.min(0)+v.max(0))*.5
        chosen=np.flatnonzero(outside&orbital&~socket&(xyz[:,0]*side>0)&
            (abs(rest[:,0]-mid[0])<ex[0]*.6)&(abs(rest[:,1]-mid[1])<ex[1]*.6)&(rest[:,2]>ctr[2]))
        assert len(chosen)>20;outer.append(chosen)
        subsets.append((cfi,efi))
    axis=np.array(axis);offset=np.array(offset);refs=np.array(refs)
    def predicted(j,R):
        return np.array([j[k]+R[k]@o for k,o in zip(ids,offset)]),np.array([R[k]@x for k,x in zip(ids,axis)])
    c0,d0=predicted(j0,R0);origin=c0.mean(0);primary=unit(d0.mean(0))
    print("GAZE_FIXTURE",json.dumps(dict(eyes=ids.tolist(),eye_distance_mm=float(np.linalg.norm(c0[0]-c0[1])*1000),
         center_offset_mm=(np.linalg.norm(offset,axis=1)*1000).tolist(),ring_vertices=[len(x) for x in rings],
         exterior_vertices=[len(x) for x in outer],optical_axis_proxy=True,world_target_distance_m=RANGE_M,
         range_of_motion_research_yaw=10.5,range_of_motion_research_flex=3.,actor_fixed_body_at_zero=True),sort_keys=True),flush=True)
    # Actual FK at 1ms; contact at all 1ms saccade samples and 5ms head
    # following, plus exact phase boundaries. No claim of swept validation.
    dense=np.arange(0,651,dtype=float)/1000
    sample=sorted(set([0.,.099,SACCADE_START,SACCADE_START+SACCADE_SECONDS,HEAD_START,HEAD_START+HEAD_SECONDS,END]+
                      [i/1000 for i in range(100,150)]+[i/1000 for i in range(150,521,5)]))
    timeline=sorted(set(dense.tolist()+sample))
    sample_keys={round(x,9) for x in sample}
    full={};world=[];desired=[];local_angle=[];targets=[];max_aim=0.;max_ray_gap=0.;max_depth_error=0.;max_angles=np.zeros(2)
    head_degrees=[];verg=[]
    nonocular=~(a["masks"]["eye"]|a["masks"]["cornea"])
    influenced=np.isin(a["skin_index"],[head,*ids.tolist()])&(a["skin_weight"]>0)
    other=~influenced.any(1)
    for t in timeline:
        p=clone_pose(base);p.joint("head").yaw=head_yaw(t)
        jh,Rh,_,ex=solve_pose(a,clone_pose(p));assert ex==extra
        target=gaze_point(t,origin,primary);targets.append(target)
        for i,k in enumerate(ids):
            y,f=solve_eye(axis[i],offset[i],jh[k],Rh[head],target)
            e=p.joint(names[k]);e.yaw=y;e.flex=f;e.roll=0.
            max_angles=np.maximum(max_angles,np.abs([y,f]))
        j,R,l,ex=solve_pose(a,clone_pose(p));assert ex==extra
        other_j=~np.isin(np.arange(len(j)),ids);assert np.array_equal(j[other_j],jh[other_j])
        assert np.array_equal(R[other_j],Rh[other_j])
        c,d=predicted(j,R);world.append(d);desired.append(np.array([unit(target-ci) for ci in c]));local_angle.append(l[ids,:2].copy());head_degrees.append(p.joint("head").yaw)
        aim=max(angle(di,target-ci) for ci,di in zip(c,d));max_aim=max(max_aim,aim)
        ix=intersection(c,d,target);max_ray_gap=max(max_ray_gap,ix["distance_m"]);max_depth_error=max(max_depth_error,ix["target_error_m"])
        verg.append(ix["vergence_deg"])
        assert min(ix["depths"])>0
        if round(t,9) in sample_keys:full[t]=(p,j,R,jh,Rh,target)
    W=np.array(world);D=np.array(desired);L=np.array(local_angle);timearr=np.array(timeline);dt=np.diff(timearr)
    # 1ms comparisons only (exclude additional exact boundary tiny gaps).
    ints=np.array([timeline.index(v) for v in dense]);vw=np.array([[angle(W[i,k],W[j,k])*1000 for k in (0,1)] for i,j in zip(ints[:-1],ints[1:])])
    expected_vw=np.array([[angle(D[i,k],D[j,k])*1000 for k in (0,1)] for i,j in zip(ints[:-1],ints[1:])])
    vw_error=float(np.max(np.abs(vw-expected_vw)))
    vl=np.linalg.norm(np.diff(L[ints],axis=0),axis=2)*180/math.pi*1000
    during=(dense[:-1]>=SACCADE_START)&(dense[1:]<=SACCADE_START+SACCADE_SECONDS+.001)
    after=(dense[:-1]>=SACCADE_START+SACCADE_SECONDS+.002)
    gap=np.max(vw[dense[:-1]<SACCADE_START-.002])
    amp=[angle(W[0,k],W[-1,k]) for k in (0,1)]
    print("GAZE_KINEMATICS",json.dumps(dict(dense_frames=len(dense),saccade_seconds=SACCADE_SECONDS,
        ideal_velocity_peak_ratio=1/_NORM,actual_world_amplitude_deg=amp,peak_world_eye_deg_s=vw[during].max(0).tolist(),
        peak_local_eye_deg_s=vl[during].max(0).tolist(),head_peak_deg_s=float(np.max(np.abs(np.diff(np.array(head_degrees)[ints])))*1000),
        post_acquisition_world_speed_max_deg_s=float(vw[after].max()),initial_world_speed_max_deg_s=float(gap),
        post_acquisition_expected_from_moving_center_deg_s=float(expected_vw[after].max()),actual_expected_velocity_error_deg_s=vw_error,
        legacy_fixed_direction_gate=bool(vw[after].max()<=.2),legacy_fixed_direction_gate_failed_because_target_is_a_point_not_a_direction=True,
        post_acquisition_local_speed_peak_deg_s=vl[after].max(0).tolist(),max_actual_fk_aim_error_deg=max_aim,
        max_ray_gap_mm=max_ray_gap*1000,max_target_intersection_error_mm=max_depth_error*1000,
        vergence_range=[min(verg),max(verg)],max_research_yaw_flex_deg=max_angles.tolist()),sort_keys=True),flush=True)
    if max_aim>.01 or max_ray_gap>.0001 or max_depth_error>.01 or not all(7.9<x<8.1 for x in amp) or not all(230<x<340 for x in vw[during].max(0)) or vw_error>.02:
        raise ValueError("Kinematic numerical gate")
    after_target=np.array(targets)[timearr>=SACCADE_START+SACCADE_SECONDS]
    assert np.array_equal(after_target,np.broadcast_to(after_target[0],after_target.shape))
    # Exact rounded body checks. Finite triangle hits against ALL skin; strict
    # and sensitive predicates; compare same head zero-eye and initial finite
    # target skin-face contact. New eye/cornea triangle IDs may reflect shell
    # tessellation sliding. A new exterior skin face is stricter meaningful
    # evidence; do not treat existing internal overlaps as a clear shell.
    iris_faces=[];pupil_faces=[]
    for cfi,efi in subsets:
        iris_faces.append(a["masks"]["iris"][efi].all(1));pupil_faces.append(a["masks"]["pupil"][efi].all(1))
    def contacts(g):
        values=[];clear=[]
        for side,(cfi,efi) in enumerate(subsets):
            ctr=fit_center(g[np.unique(cfi)]);index=ray(ctr,g[cfi])
            q=g[np.r_[rings[side],outer[side]]].astype(np.float64)-ctr;d=np.linalg.norm(q,axis=1)
            r=index.radii(q);assert np.isfinite(r).all()
            clear.append(d-r)
            values.append([exact_pairs(g,sk,cfi),exact_pairs(g,sk,efi)])
        return values,clear
    outer_face=outside[sk].all(1);socket_face=socket[sk].any(1)
    def hitset(pair,filter_eye=None):
        return {i for i,j in pair if outer_face[i] and (filter_eye is None or filter_eye[j])}
    def tally(new,reference):
        metrics=[]
        for i in (0,1):
            for shell in (0,1):
                for sensitivity in (0,1):
                    p=new[i][shell][sensitivity];q=reference[i][shell][sensitivity]
                    oo=hitset(p);oo0=hitset(q);r=dict(side=i,shell="cornea" if shell==0 else "eye",sensitivity=sensitivity,
                      all_pairs=len(p),ref_pairs=len(q),new_pairs=len(p-q),
                      exterior_faces=len(oo),ref_exterior_faces=len(oo0),new_exterior_faces=len(oo-oo0),
                      new_outer_without_socket=len({f for f in oo-oo0 if not socket_face[f]}))
                    if shell==1:
                        r.update(new_iris_exterior_faces=len(hitset(p,iris_faces[i])-hitset(q,iris_faces[i])),
                                 new_pupil_exterior_faces=len(hitset(p,pupil_faces[i])-hitset(q,pupil_faces[i])))
                    metrics.append(r)
        return metrics
    initial=None;worst_new=0;worst_outer=0;worst_iris=0;worst_pupil=0;worst_radial=0.;worst_deep=0;strict_frames=0
    shape_max=0.;actual_aim_max=0.;actual_ray_gap=0.;actual_target_depth=0.;full_readbacks=0
    worst=None;rad_worst=None;aperture_min=1.;pupil_min=1.;pupil_records=[];contact_bad=[]
    sample_vis=[0.,.12,SACCADE_START+SACCADE_SECONDS,.20,.52,END]
    def pupil_visibility(g,yaw):
        xy,z=vis["_perspective"](g,a["masks"]["head"],yaw,g)
        co=xy[a["masks"]["cornea"]];lo=np.floor(co.min(0)-4).astype(int);hi=np.ceil(co.max(0)+4).astype(int);w,h=hi-lo+1
        pup=a["masks"]["pupil"][eye].all(1);pe=eye[pup]
        sx=xyz[pe,0].mean(1)
        fs=[sk,eye[~pup],pe[sx>0],pe[sx<0]]
        zz=np.array([vis["_depth_region"](xy,z,f,lo,int(w),int(h)) for f in fs]);best=np.argmin(zz,axis=0);present=np.isfinite(zz.min(0))
        return [float(np.sum(present&(best==i))/np.sum(np.isfinite(zz[i]))) for i in (2,3)]
    for t,(p,j,R,jh,Rh,target) in full.items():
        g=skinning(j,R);ref=skinning(jh,Rh)
        assert np.array_equal(g[nonocular],ref[nonocular]) and np.array_equal(g[other],g0[other])
        c=[];d=[]
        for i,k in enumerate(ids):
            ic=np.unique(ocular[i]);ctr=fit_center(g[ic]);ac=unit(g[pupils[i]].mean(0,dtype=np.float64)-ctr)
            c.append(ctr);d.append(ac)
            actual_aim_max=max(actual_aim_max,angle(ac,target-ctr))
            # Both true shells/iris/pupil rigid in exact source-eye frame;
            # inverse actual transformation recovers original coordinates.
            recovered=(g[all_oc[i]].astype(np.float64)-j[k])@R[k].astype(np.float64)+a["joint_bind"][k]
            shape_max=max(shape_max,float(np.linalg.norm(recovered-rest[all_oc[i]].astype(np.float64),axis=1).max()))
        hit=intersection(c,d,target)
        actual_ray_gap=max(actual_ray_gap,hit["distance_m"]);actual_target_depth=max(actual_target_depth,hit["target_error_m"])
        P,cc=contacts(g);Q,rc=contacts(ref)
        if initial is None:initial=(P,cc)
        t0=tally(P,Q);t1=tally(P,initial[0])
        row=max(t0+t1,key=lambda v:v["new_exterior_faces"])
        count=row["new_exterior_faces"]
        if count>worst_new:worst_new=count;worst=dict(t=t,metric=row,matched=t0,initial=t1)
        worst_outer=max(worst_outer,max(x["new_outer_without_socket"] for x in t0+t1))
        worst_iris=max(worst_iris,max(x.get("new_iris_exterior_faces",0) for x in t0+t1))
        worst_pupil=max(worst_pupil,max(x.get("new_pupil_exterior_faces",0) for x in t0+t1))
        strict_frames+=bool(count)
        any_bad=bool(count)
        for i in (0,1):
            for label,old in (("head_matched_zero",rc[i]),("initial_target",initial[1][i])):
                df=cc[i]-old
                deep=(cc[i]<-.0002)&(df<-.0002)
                num=int(deep.sum());worst_deep=max(worst_deep,num)
                if num:any_bad=True
                if float(df.min())<worst_radial:
                    worst_radial=float(df.min());rad_worst=dict(t=t,side=i,reference=label,
                        new_deep=num,ring40_delta_min_mm=float(df[:40].min()*1000),
                        outside_delta_min_mm=float(df[40:].min()*1000),
                        baseline_min_mm=float(old.min()*1000),changed_min_mm=float(cc[i].min()*1000))
        if any_bad:contact_bad.append(t)
        if any(abs(t-x)<1e-8 for x in sample_vis):
            # Actual full character runtime at same world timestamp, only
            # explicitly supplied fixed pose replaces procedural life here.
            with patch.object(character,"get_asset",lambda:a0),patch.object(character,"evaluate_animation",lambda *aa,**kk:clone_pose(p)),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
                e=character.evaluate_character(s,t)
            assert np.array_equal(e["body"],g) and np.array_equal(e["joints"],j);full_readbacks+=1
            for yaw in (0.,-15.,15.):
                v=vis["projected_aperture"](a,g,yaw,g);pup=pupil_visibility(g,yaw)
                aperture_min=min(aperture_min,v["left_fraction"],v["right_fraction"]);pupil_min=min(pupil_min,*pup)
                pupil_records.append(dict(t=t,angle=yaw,iris_fraction=[v["left_fraction"],v["right_fraction"]],pupil_fraction=pup,sclera=v["sclera"]))
        if t in (0.,SACCADE_START+SACCADE_SECONDS,END):
            print("GAZE_CONTACT_KEY",t,json.dumps(dict(head_matched=t0,radial_min_mm=[float(x.min()*1000) for x in cc]),sort_keys=True),flush=True)
    print("GAZE_GEOMETRY",json.dumps(dict(contact_samples=len(full),actual_runtime_selected_readbacks=full_readbacks,
      max_actual_body_optical_axis_error_deg=actual_aim_max,max_actual_body_ray_gap_mm=actual_ray_gap*1000,
      max_actual_body_target_error_mm=actual_target_depth*1000,max_ocular_inverse_rigid_error_mm=shape_max*1000,
      nonocular_head_matched_bytes_exact=True,unaffected_body_bytes_exact=True,
      existing_aperture_gate=min(x["sclera"] for x in pupil_records)>100 and aperture_min>.45,
      iris_fraction_min=aperture_min,pupil_fraction_min=pupil_min,pupil_records=pupil_records,
      any_new_exterior_contact_frames=strict_frames,worst_new_exterior_skin_faces=worst_new,
      worst_new_outer_without_socket=worst_outer,worst_new_iris_exterior_faces=worst_iris,worst_new_pupil_exterior_faces=worst_pupil,
      worst_clearance_change_mm=worst_radial*1000,worst_new_deep_radial_vertices=worst_deep,worst_face_record=worst,radial_worst_record=rad_worst,
      contact_failure_samples=len(contact_bad),first_failure=None if not contact_bad else contact_bad[0],
      passed=(not contact_bad and shape_max<5e-6 and actual_aim_max<.02 and actual_ray_gap<.0002 and actual_target_depth<.02 and aperture_min>.45 and pupil_min>.5),
      elapsed_seconds=time.perf_counter()-st),sort_keys=True),flush=True)

if __name__=="__main__":main()
