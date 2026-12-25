"""Exact-stage diagnosis of medial thigh intersections in fixed quiet stance.

Independent read-only research: no new identity, skinning rule, joint pose,
world station, root, shape scaling, corrective or collision repair. The
official evaluator, full collapsed weights, runtime top4, warp residual
and existing correctives are separated at identical posed control joints.
The ablations are NOT candidate poses or deployable combinations.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from gnm.shape import gnm_common,gnm_data_schema
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import SOURCE_WEIGHTS,FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L
from lib.gnm_io import apply_morphs,load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.retarget_math_prototype import RetargetError
from lib.authored_one_step_diagnostic import IK_RESIDUAL
from diagnose_registered_reach_height import source_configuration,setup_registered_route,finite_contact_geometry
from diagnose_lateral_transfer_probe import assemble,fit_all
from diagnose_station_width_probe import registered_width_geometry,build_skin
from diagnose_quiet_stance_width import shift_quiet_pair
from diagnose_quiet_hinge_swivel import frame,pair_metrics
from diagnose_plantar_area import PlantarRegionGeometry
from arm_source_contact import strict_skin_pairs,face_categories

SIDES=("left","right")


def norm_range(v):
    x=np.asarray(v,float)
    if not len(x) or not np.isfinite(x).all():raise RetargetError("invalid finite summary")
    return [float(x.min()),float(np.median(x)),float(x.max())]


def axis_angle(R):
    """Stable principal inverse for this small-rotation static reference."""
    a=np.asarray(R,float)
    if a.shape!=(3,3) or not np.isfinite(a).all() or np.linalg.norm(a.T@a-np.eye(3))>1e-8 or abs(np.linalg.det(a)-1.)>1e-8:
        raise RetargetError("not proper rotation")
    v=.5*np.array([a[2,1]-a[1,2],a[0,2]-a[2,0],a[1,0]-a[0,1]])
    c=(float(np.trace(a))-1.)*.5;s=float(np.linalg.norm(v))
    if s<1e-12:
        if c<0.:raise RetargetError("ambiguous near-pi axis")
        return v.copy()
    return v*(math.atan2(s,c)/s)


def official_control(model,new,wp,wr):
    bind=new["joint_bind"].astype(np.float32);pa=new["joint_parent"];names=tuple(map(str,model.joint_names))
    if names!=tuple(new["rig"]["jointNames"]) or not np.array_equal(np.asarray(model.joint_parent_indices)[1:],pa[1:]):
        raise RetargetError("native control layout differs from runtime")
    local=np.stack([wr[j] if p<0 else wr[p].T@wr[j] for j,p in enumerate(pa)])
    r=np.array([axis_angle(R) for R in local],dtype=np.float32)
    conv=np.asarray(gnm_common.axis_angle_to_rotation_matrix(r))
    locerr=float(np.max(np.abs(conv-local)))
    if model.rotation_frame is gnm_data_schema.JointRotationFrame.BONE_ALIGNED:
        inp=model.world_aligned_to_bone_aligned_rotations(r)
    elif model.rotation_frame is gnm_data_schema.JointRotationFrame.WORLD_ALIGNED:
        inp=r
    else:raise RetargetError("unknown source rotation frame")
    inp=inp.astype(np.float32);trans=(wp[0]-bind[0].astype(float)).astype(np.float32)
    T=model.joint_transforms_world(bind,inp,trans)
    poserr=float(np.linalg.norm(T[:,:3,3]-wp,axis=1).max());roterr=float(np.max(np.abs(T[:,:3,:3]-wr)))
    if max(locerr,poserr,roterr)>3e-7 or not np.isfinite(T).all():
        raise RetargetError("official FK differs from fixed control FK")
    return inp,trans,T,{"official_rotation_frame":str(model.rotation_frame),"world_local_matrix_error_max":locerr,
        "joint_world_position_error_max_m":poserr,"joint_world_rotation_matrix_error_max":roterr,
        "root_translation_used_same_world_root":True}


def geometry_stage(mesh,bind_for_report,tri,labels,d):
    if mesh.shape!=d["neutral"].shape or not np.isfinite(mesh).all():raise RetargetError("bad stage mesh")
    m=mesh.astype(float)
    leg={s:np.unique(tri[labels==s+"_leg"]) for s in SIDES}
    pairs=strict_skin_pairs(mesh,tri)
    row=pair_metrics(pairs,mesh,tri,labels,bind_for_report,d)
    row["leg_X_projected_separation_m"]=float(m[leg["left"],0].min()-m[leg["right"],0].max())
    row["skin_only_body_width_m"]=float(np.ptp(m[np.unique(tri),0]))
    return row,pairs


def contact_stage(mesh,d,new,raw,site):
    row={}
    for s in SIDES:
        ref=d["refs"][s];p=mesh[d["masks"][s]].astype(float);length=d["lengths"][s];tol=FLOOR_TOL_L*length
        g=PlantarRegionGeometry(new,raw,d["neutral"],s,d["masks"][s])
        target=site[s][0].copy();target[1]=FLOOR
        e=float(np.linalg.norm(p[ref[1]]-(target+ref[3]),axis=1).max())
        gap=float(p[:,1].min()-FLOOR);low=float(p[ref[0],1]-FLOOR)
        area,coplanar,n=finite_contact_geometry(g,p,tol)
        row[s]={"floor_signed_min_m":gap,"point_floor_signed_m":low,"material_patch_error_m":e,
            "exact_coplanar_floor_area_m2":coplanar,"optimistic_floor_band_sum_m2":float(area.sum()),
            "existing_anchor_floor_gates":bool(e/length<=ANCHOR_RESIDUAL_L and abs(low)<tol and abs(gap)<tol)}
    return row


def affected_vertices(pairs,tri,labels):
    ids={s:set() for s in SIDES}
    for i,j in pairs:
        if {labels[i],labels[j]}!={"left_leg","right_leg"}:continue
        for f in (i,j):ids[str(labels[f]).removesuffix("_leg")].update(map(int,tri[f]))
    return {s:np.array(sorted(ids[s]),dtype=np.int64) for s in SIDES}


def transition_metrics(a,b,ids):
    out={}
    for s,sign in (("left",-1),("right",1)):
        dv=b[ids[s]].astype(float)-a[ids[s]].astype(float)
        out[s]={"delta_norm_min_median_max_m":norm_range(np.linalg.norm(dv,axis=1)),
            "medial_X_displacement_min_median_max_m":norm_range(sign*dv[:,0])}
    return out


def diagnose(clip,asset,model):
    new,raw_eval,shape=source_configuration(clip,asset,model);d=setup_registered_route(asset,new)
    if shape["single_coefficient"]!=-0.025362037122249603:raise RetargetError("registered identity changed")
    root,g0,s0,_,_=assemble(d);root=root[:1].copy();g0={s:g0[s][:1].copy() for s in SIDES};s0={s:s0[s][:1].copy() for s in SIDES}
    geom,*_=registered_width_geometry(d,new,raw_eval,g0,s0);goal,site,delta,W=shift_quiet_pair(geom,g0,s0)
    if not np.array_equal(root[0],np.array([0.,.8823470768407092,0.])) or delta!=-.08606208205223083 or W!=.20097350150346757:
        raise RetargetError("previous quiet stance geometry did not reproduce")
    seq,info=fit_all(d,root,goal)
    if not all(seq[s][0] is not None for s in SIDES):raise RetargetError("previous quiet stance ROM changed")
    wp,wr,cor=frame(d,new,root,seq)
    pa=new["joint_parent"];j=np.flatnonzero(pa>=0);bind=new["joint_bind"];b0=asset["joint_bind"]
    bone=float(np.max(np.abs(np.linalg.norm(wp[j]-wp[pa[j]],axis=1)-np.linalg.norm(d["bind"][j]-d["bind"][pa[j]],axis=1))))
    if bone>IK_RESIDUAL:raise RetargetError("same pose bone error")
    axis_in,translation,T,official=official_control(model,new,wp,wr)
    rig=model.deformation_rig
    if rig is None or model.pose_correctives_regressor is not None:raise RetargetError("pinned official rig/corrective configuration changed")
    Z=np.zeros(model.identity_dim,np.float32);ident=Z.copy();E=np.zeros(model.expression_dim,np.float32)
    for n in shape["paired_official_names"]:ident[list(map(str,model.identity_names)).index(n)]=shape["single_coefficient"]
    raw0=np.asarray(model.vertex_positions_bind_pose(Z,E),np.float32)
    raw1=np.asarray(model.vertex_positions_bind_pose(ident,E),np.float32)
    if not np.array_equal(model.joint_positions_bind_pose(ident),bind) or not np.array_equal(model.joint_positions_bind_pose(Z),b0):
        raise RetargetError("official source bind identity mismatch")
    neutral=apply_morphs(new,{})
    if not np.array_equal(neutral,d["neutral"]):raise RetargetError("runtime neutral changed")
    full=np.asarray(model.skinning_weights,np.float32)
    # Confirm full collapsed weights come from the exact source native
    # deformation rig; then isolate top4 reduction with the same pose.
    if not np.array_equal(full,rig.collapsed_skinning_weights()):raise RetargetError("source collapsed weights differ")
    picked=np.take_along_axis(full,new["skin_index"].astype(int).T,axis=0)
    four=np.maximum(picked,0);denom=np.maximum(four.sum(axis=0),1e-8)
    if not np.array_equal((four/denom).T.astype(np.float32),new["skin_weight"]):
        raise RetargetError("exact runtime top4 normalization changed")
    native=np.asarray(model.vertex_positions_world(raw1,bind,axis_in,translation),np.float32)
    native_direct=np.asarray(model(identity=ident,expression=E,rotations=axis_in,translation=translation),np.float32)
    if not np.array_equal(native,native_direct):raise RetargetError("official direct and native stage disagree")
    collapsed=np.asarray(gnm_common.apply_linear_blend_skinning_with_transforms(raw1,bind,T,full),np.float32)
    sk=lambda v:linear_blend_skin(v,bind,new["skin_index"],new["skin_weight"],wp.astype(np.float32),wr.astype(np.float32))
    top4raw=sk(raw1);top4warp=sk(neutral);actual=build_skin(d,new,root,seq,0)
    if not np.array_equal(actual,sk(apply_morphs(new,{},cor))):raise RetargetError("actual pose not reproduced")
    mesh={"A_official_mean_bind":raw0,"B_official_registered_bind":raw1,"C_runtime_registered_bind":neutral,
        "D_official_88_native_weighted_raw":native,"E_full_collapsed_64_raw":collapsed,
        "F_runtime_top4_raw":top4raw,"G_runtime_top4_warp_no_pose_correctives":top4warp,
        "H_actual_runtime_warp_with_pose_correctives":actual}
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)];labels=np.asarray(face_categories(new,tri))
    rows={};pairs={}
    for k,m in mesh.items():
        tt=time.monotonic()
        poses=b0 if k.startswith("A") else bind if k[0] in "BC" else wp
        rows[k],pairs[k]=geometry_stage(m,poses,tri,labels,d)
        rows[k]["diagnostic_seconds"]=time.monotonic()-tt
        if k[0] in "DEFGH":rows[k]["same_intended_station_contact_diagnostic_not_candidate"]=contact_stage(m,d,new,raw_eval,site)
    last=next(reversed(rows));P=pairs[last]
    if rows[last]["all_strict_pairs"]!=279 or rows[last]["cross_leg_pairs"]!=38:
        raise RetargetError("previous actual quiet pose pair counts not reproduced")
    ids=affected_vertices(P,tri,labels)
    if min(len(v) for v in ids.values())==0:raise RetargetError("missing cross-leg material group")
    route=list(rows);changes={}
    # Independent causal comparisons at fixed shape and/or pose.
    edges=[(route[a],route[b]) for a,b in ((0,1),(1,2),(1,3),(3,4),(4,5),(5,6),(6,7),(1,5),(2,6))]
    for a,b in edges:
        A,B=pairs[a],pairs[b]
        f=lambda q:sum({labels[i],labels[j]}=={"left_leg","right_leg"} for i,j in q)
        changes[a+" -> "+b]={"all_added":len(B-A),"all_removed":len(A-B),"all_shared":len(B&A),
            "cross_leg_added":f(B-A),"cross_leg_removed":f(A-B),"cross_leg_shared":f(B&A),
            "same_final_38_pair_material_vertex_deltas":transition_metrics(mesh[a],mesh[b],ids)}
    weights={}
    for s,id in ids.items():
        groups={n:full[d["tn"][n],id] for n in ("hips",s+"_leg",s+"_knee",s+"_foot")}
        helpers=np.asarray(rig.skinning_weights)[len(bind):,id].sum(axis=0)
        lost=full[:,id].sum(axis=0)-picked[:,id].sum(axis=0)
        weights[s]={"vertices":len(id),"source_group_weight_min_median_max":{n:norm_range(v) for n,v in groups.items()},
            "native_helper_weight_min_median_max":norm_range(helpers),"full_minus_export_top4_mass_min_median_max":norm_range(lost),
            "registered_raw_bind_Y_range_m":[float(raw1[id,1].min()),float(raw1[id,1].max())],
            "actual_posed_Y_range_m":[float(actual[id,1].min()),float(actual[id,1].max())],
            "active_authored_corrective_vertex_displacement_max_m":{n:float(np.linalg.norm(new["correctives"][n][id].astype(float)*q,axis=1).max()) for n,q in cor.items() if q!=0.}}
    return {"accepted":False,"only_stage_ablation_no_pose_or_shape_edit":True,"quiet_17cm_root_anchor_identity_and_ROM_exact":True,
        "root_m":root[0].tolist(),"neutral_foot_mid_envelope_width_m":W,"rated_ROM":info,"all_parent_bone_error_m":bone,
        "same_foot_joint_world_rotation_matrix_error_max":max(float(np.linalg.norm(wr[d["tn"][s+"_foot"]]-np.eye(3))) for s in SIDES),
        "official_FK":official,"official_controls":len(bind),"official_deformation_joints":len(rig.joint_names),
        "native_helper_names_for_leg_controls":[str(rig.joint_names[i]) for i in range(len(bind),len(rig.joint_names))
            if str(model.joint_names[rig.control_joint_indices[i]]).startswith(("left_leg","right_leg","left_knee","right_knee"))],
        "official_pose_corrective_regressor_missing":True,"runtime_default_registered_basis_vs_raw_bind_max_m":float(np.linalg.norm(neutral.astype(float)-raw1.astype(float),axis=1).max()),
        "registered_official_rest_eval_vs_direct_bind_max_m":float(np.linalg.norm(raw_eval.astype(float)-raw1.astype(float),axis=1).max()),
        "existing_corrective_weights":{n:q for n,q in cor.items() if q!=0.},
        "stages":rows,"stage_pair_identity_changes":changes,
        "final_cross_leg_material_weight_and_corrective_support":weights,"native_tissue_contact_or_mass_model_unavailable":True}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file_for_rest_geometry_only",type=Path);p.add_argument("verified_gnm_pack",type=Path)
    p.add_argument("official_weights",type=Path);a=p.parse_args();size=HOLD_REFERENCES["004"][0]
    if a.reference_file_for_rest_geometry_only.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file_for_rest_geometry_only.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    with a.official_weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("official weights hash mismatch")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(a.official_weights))
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack),model),indent=2,allow_nan=False))
if __name__=="__main__":main()
