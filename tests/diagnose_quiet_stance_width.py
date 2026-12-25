"""Single quiet-stance width-only probe, not a walking-width target.

McIlroy/Maki's reported group mean heel-centre spacing 0.17 m motivates
one authored target for the neutral posterior-bin X midpoint proxy.
No anatomical heel centre or personal preference is identified by it.
Keep old root XYZ, flat foot orientations, all non-X anchors, material
references, official registered shape and fixed-zero IK unchanged.
No alternative candidate, no dynamic synthesis or acceptance.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import SOURCE_WEIGHTS,FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,_partial_pose_frame
from lib.gnm_io import load_gnm_asset
from lib.authored_one_step_diagnostic import IK_RESIDUAL
from lib.retarget_math_prototype import RetargetError,validate_target_layout,decode_semantic_angles,_limits
from lib.motion import SIGN
from lib.gait_cause_audit import hull_distance
from diagnose_registered_reach_height import source_configuration,setup_registered_route,finite_contact_geometry
from diagnose_lateral_transfer_probe import assemble,fit_all
from diagnose_station_width_probe import width_interval,registered_width_geometry,build_skin
from diagnose_terminal_support import direction_bounds
from diagnose_plantar_area import PlantarRegionGeometry
from diagnose_world_material_anchor_step import corridor_distance
from arm_source_contact import strict_skin_pairs,face_categories

SIDES=("left","right")
QUIET_POSTERIOR_PROXY_M=.170 # one group-mean inspired choice; no tuning


def shift_quiet_pair(geom,goals,sites):
    """Symmetric X-only shift; refuse ambiguous or nonfinite input."""
    original=geom["original_width_m"]
    rear,mid=original["posterior_heel_proxy"],original["mid_envelope"]
    if not np.isfinite([rear,mid]).all() or min(rear,mid)<=0.:
        raise ValueError("invalid registered foot proxy separation")
    delta=(QUIET_POSTERIOR_PROXY_M-rear)/2.
    goal={};site={}
    for s,sign in (("left",1),("right",-1)):
        a,b=np.asarray(goals[s],float),np.asarray(sites[s],float)
        if a.shape!=(1,3) or b.shape!=(1,3) or not np.isfinite([a,b]).all():
            raise ValueError("one finite static pose required")
        if np.any(np.abs(a)>1e3) or np.any(np.abs(b)>1e3):
            raise ValueError("unreasonable coordinate")
        v=np.array([delta*sign,0.,0.])
        goal[s]=a+v;site[s]=b+v
        if not np.array_equal(goal[s][:,1:],a[:,1:]) or not np.array_equal(site[s][:,1:],b[:,1:]):
            raise ValueError("modified non-X coordinate")
    return goal,site,delta,mid+2.*delta


def inspect_static(d,new,raw,root,goal,site,seq,tri,labels,weights):
    assert root.shape==(1,3)
    wp,wr,c=_partial_pose_frame(dict(tn=d["tn"],bind=d["bind"],root=root-d["delta"],
        pelvis=np.eye(3)[None],lengths=d["lengths"]),new,seq,0,0)
    mesh=build_skin(d,new,root,seq,0)
    pa=new["joint_parent"];j=np.flatnonzero(pa>=0)
    len0=np.linalg.norm(d["bind"][j]-d["bind"][pa[j]],axis=1)
    center=(wp[d["tn"]["left_leg"]]+wp[d["tn"]["right_leg"]])/2.
    skin=mesh[new["masks"]["skin"]]
    surface=weights@mesh.astype(float)
    row={"all_joint_count":len(wp),"all_parent_bone_error_m":float(np.max(np.abs(np.linalg.norm(wp[j]-wp[pa[j]],axis=1)-len0))),
        "hip_midpoint_error_m":float(np.linalg.norm(center-root[0])),
        "full_skin_floor_min_m":float(mesh[:,1].min()-FLOOR),"skin_X_width_m":float(np.ptp(skin[:,0])),
        "skin_height_m":float(np.ptp(skin[:,1])),"skin_surface_centroid_proxy_m":surface.tolist(),"feet":{}}
    feet={};lp={};patch=[];axes=[];exact_points=[]
    for s in SIDES:
        t=d["tn"];ref=d["refs"][s];length=d["lengths"][s];tol=FLOOR_TOL_L*length
        p=mesh[d["masks"][s]].astype(float);feet[s]=p
        g=PlantarRegionGeometry(new,raw,d["neutral"],s,d["masks"][s])
        ab,cp,n=finite_contact_geometry(g,p,tol)
        target=site[s][0].copy();target[1]=FLOOR
        err=float(np.linalg.norm(p[ref[1]]-(target+ref[3]),axis=1).max())
        floor_err=float(p[:,1].min()-FLOOR);low=float(abs(p[ref[0],1]-FLOOR))
        ank=float(np.linalg.norm(wp[t[s+"_foot"]]-goal[s][0]))
        ori=wr[t[s+"_foot"]];axis=ori@g.axis;axis[1]=0.;axis/=np.linalg.norm(axis);axes.append(axis)
        rear=p[g.along<=g.bounds[1]]
        foot_bone_axis=wp[t[s+"_knee"]]-wp[t[s+"_foot"]];hip_axis=wp[t[s+"_leg"]]-wp[t[s+"_knee"]]
        leg_vertices=np.unique(tri[labels==s+"_leg"]);lp[s]=mesh[leg_vertices].astype(float)
        patch.append(p[ref[1]][:,[0,2]]);exact_points.append(p[p[:,1]==FLOOR][:,[0,2]])
        row["feet"][s]={"knee_flex_deg":float(seq[s][0].knee_flex_deg),"ankle_error_m":ank,
            "shank_inclination_from_vertical_deg":float(np.rad2deg(np.arctan2(np.linalg.norm(foot_bone_axis[[0,2]]),foot_bone_axis[1]))),
            "thigh_inclination_from_vertical_deg":float(np.rad2deg(np.arctan2(np.linalg.norm(hip_axis[[0,2]]),hip_axis[1]))),
            "world_orientation_matrix_error_Frobenius":float(np.linalg.norm(ori-np.eye(3))),
            "material_ref_patch_error_m":err,"lowest_material_floor_abs_error_m":low,"foot_min_floor_signed_error_m":floor_err,
            "floor_tol_m":tol,"foot_X_width_m":float(np.ptp(p[:,0])),"foot_max_extent_m":np.ptp(p,axis=0).tolist(),
            "posterior_proxy_X_m":float(.5*(rear[:,0].min()+rear[:,0].max())),
            "mid_envelope_X_m":float(.5*(p[:,0].min()+p[:,0].max())),
            "actual_foot_corridor_m":float(corridor_distance(p[None]).max()),
            "exact_floor_coplanar_area_m2":cp,"minimum_plane_coplanar_face_count":n,
            "floor_band_projected_plantar_facet_upper_m2":ab.tolist(),
            "fixed_static_old_gates":{"anchor":bool(err/length<=ANCHOR_RESIDUAL_L),"ankle":bool(ank<=IK_RESIDUAL),
                "point_floor":bool(low<tol),"stance_floor":bool(abs(floor_err)<tol),
                "foot_corridor":bool(float(corridor_distance(p[None]).max())<=d["plan"].settings["foot_corridor_m"])}}
    row["feet_axis_separation_deg"]=float(np.rad2deg(np.arccos(np.clip(axes[0]@axes[1],-1.,1.))))
    row["actual_foot_X_separation_m"]=float(feet["left"][:,0].min()-feet["right"][:,0].max())
    row["actual_leg_X_separation_m"]=float(lp["left"][:,0].min()-lp["right"][:,0].max())
    row["actual_leg_X_width_m"]={s:float(np.ptp(lp[s][:,0])) for s in SIDES}
    row["actual_posterior_proxy_separation_m"]=row["feet"]["left"]["posterior_proxy_X_m"]-row["feet"]["right"]["posterior_proxy_X_m"]
    row["actual_mid_envelope_width_m"]=row["feet"]["left"]["mid_envelope_X_m"]-row["feet"]["right"]["mid_envelope_X_m"]
    row["actual_ankle_X_separation_m"]=float(wp[d["tn"]["left_foot"],0]-wp[d["tn"]["right_foot"],0])
    for name,points in (("optimistic_material_patch",np.concatenate(patch)),("exact_floor_vertices",np.concatenate(exact_points))):
        dq,n,inside=hull_distance(points,surface[[0,2]])
        row[name+"_hull"]={"point_count":len(points),"hull_count":n,"surface_proxy_inside":inside,
            "surface_proxy_distance_m":dq,"surface_proxy_axis_margins_m":direction_bounds(points,surface[[0,2]]).tolist() if len(points) else None}
    pairs=strict_skin_pairs(mesh,tri)
    return row,pairs


def diagnose(clip,asset,model):
    new,raw,shape=source_configuration(clip,asset,model);d=setup_registered_route(asset,new)
    if shape["single_coefficient"]!=-0.025362037122249603:raise RetargetError("registered shape changed")
    root,g0,s0,co,sup=assemble(d);root=root[:1].copy();g0={s:g0[s][:1].copy() for s in SIDES};s0={s:s0[s][:1].copy() for s in SIDES}
    # Prior function only measures old geometry here. Its archived walking
    # candidate is neither posed nor used as our quiet stance target.
    geom,*_=registered_width_geometry(d,new,raw,g0,s0)
    goal,site,delta,W=shift_quiet_pair(geom,g0,s0);w0=geom["original_width_m"]["mid_envelope"]
    interval={s:width_interval(root[0],d["bind"][d["tn"][s+"_leg"]]-d["mid"],g0[s][0],
            d["specs"][s]["hinge_reach_distance_interval_m"],w0,sign) for s,sign in (("left",1),("right",-1))}
    joint_interval=[max(0.,*(v[0] for v in interval.values())),min(v[1] for v in interval.values())]
    lay=validate_target_layout(new["rig"]);rom=new["rig"]["rom"]
    if set(lay.missing_rom)!={"left_toe_base","right_toe_base"}:raise RetargetError("unexpected toe ROM")
    decode_semantic_angles("hips",np.eye(3),rom)
    reject=[k for k in rom if k not in {"hips",*(s+"_"+j for s in SIDES for j in ("leg","knee","foot"))}
        and (k not in SIGN or not all(a<=0.<=b for a,b in _limits(rom,k)))]
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)]
    labels=np.asarray(face_categories(new,tri));p=d["neutral"][tri].astype(float)
    ar=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    w=np.zeros(len(d["neutral"]),dtype=float);np.add.at(w,tri.reshape(-1),np.repeat(ar/3,3));w/=w.sum()
    result={"accepted":False,"one_unique_static_pose_only":True,"no_timing_or_motion":True,
        "fixed_registered_shape_and_source_material_ids":True,"only_symmetric_material_anchor_X_change":True,
        "root_model_hip_midpoint_XYZ_m":root[0].tolist(),"old_width_geometry":geom["original_width_m"],
        "explicit_quiet_posterior_target_m":QUIET_POSTERIOR_PROXY_M,"candidate_mid_envelope_width_m":W,
        "per_side_X_shift_left_m":delta,"corresponding_geometric_width_ratio_to_native_hip_height":W/geom["model_native_hip_height_above_sole_m"],
        "corresponding_geometric_width_ratio_to_body_height":W/geom["model_skin_height_m"],
        "native_hip_width_m":geom["model_native_hip_X_width_m"],"source_foot_geometry":geom["source_foot_geometry"],
        "fixed_root_geometry_width_interval_necessary_only_m":joint_interval,
        "candidate_interval_viable":bool(joint_interval[0]<=W<=joint_interval[1]),"neutral_other_ROM_rejects":reject,
        "pressure_com_cop_unknown":True,"toe_ROM_unknown":True,"preferred_personal_orientation_unknown":True}
    base,info=fit_all(d,root,g0)
    if not all(base[s][0] is not None for s in SIDES):raise RetargetError("baseline invalid")
    old,P=inspect_static(d,new,raw,root,g0,s0,base,tri,labels,w);result["old"]=old;result["old_ROM"]=info
    seq,info=fit_all(d,root,goal);result["candidate_ROM"]=info
    if reject or not all(seq[s][0] is not None for s in SIDES):return result
    newrow,Q=inspect_static(d,new,raw,root,goal,site,seq,tri,labels,w)
    def legs(pairs):
        return sum(labels[i].endswith("_leg") or labels[j].endswith("_leg") for i,j in pairs)
    def crossleg(pairs):
        return sum({labels[i],labels[j]}=={"left_leg","right_leg"} for i,j in pairs)
    result["candidate"]=newrow
    result["strict_noncoplanar_nonadjacent_interior_skin_crossings"]={
        "old_all":len(P),"candidate_all":len(Q),"additional_all":len(Q-P),"removed_all":len(P-Q),
        "old_leg_associated":legs(P),"candidate_leg_associated":legs(Q),"additional_leg_associated":legs(Q-P),
        "old_cross_leg":crossleg(P),"candidate_cross_leg":crossleg(Q),"additional_cross_leg":crossleg(Q-P)}
    result["no_new_strict_skin_crossings"]=not bool(Q-P)
    result["finite_exact_both_foot_contact_gate"]=all(f["exact_floor_coplanar_area_m2"]>0. for f in newrow["feet"].values())
    result["natural_stance_or_gait_accepted"]=False
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file_for_rest_geometry_only",type=Path)
    p.add_argument("verified_gnm_pack",type=Path);p.add_argument("official_weights",type=Path)
    a=p.parse_args();size=HOLD_REFERENCES["004"][0]
    if a.reference_file_for_rest_geometry_only.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file_for_rest_geometry_only.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    with a.official_weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("official weights hash mismatch")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(a.official_weights))
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack),model),indent=2,allow_nan=False))
if __name__=="__main__":main()
