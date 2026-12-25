"""One unchanged actual forward window: plantar material-region correspondence.

No new motion, pitch, foot geometry, shader, morphology or contact solver.
Reproduce old Take004 3169..3224 point-anchored pose. The fixed source
foot material partition is refined only for MEASUREMENT by a transverse
cut through the existing longitudinal axis. This is not an anatomical
landmark, body change, force or pressure estimate. The BVH only contains
two estimated marker nodes per foot; missing region observations remain
unknown. No data is uploaded or reconstructed.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from dataclasses import replace
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
sys.path.insert(0,str(ROOT/"tools"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference,evaluate_native_fk
from lib.hold_source_analysis import UP
from lib.hold_cross_source_support import _map_source,_fixed_world
from lib.hold_world_route_diagnostic import route_fixture
from lib.hold_gnm_transfer_diagnostic import _frames
from lib.hold_support_transfer_diagnostic import _fit_lists,explicit_marker_states
from lib.hold_constrained_retarget_diagnostic import FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,SLIP_L_S,SOURCE_WEIGHTS,_partial_pose_frame
from lib.constrained_retarget_prototype import choose_continuous,rotation_distance
from lib.retarget_math_prototype import RetargetError,decode_semantic_angles
from lib.gnm_io import apply_morphs,load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.plant import foot_masks
from diagnose_plantar_area import clip_barycentric,band_fraction
from diagnose_independent_heel_toe import source_audit,foot_geometry,continuous_roll,ankle_derivatives

SIDES=("left","right")
REGIONS=("posterior_heel_proxy","lateral_midfoot_proxy","medial_midfoot_proxy","anterior_forefoot_proxy","distal_toe_proxy")


def fraction(poly):
    """Material fraction of cyclic barycentric polygon within one triangle."""
    p=np.asarray(poly,float).reshape(-1,3)
    if not np.isfinite(p).all():raise ValueError("invalid polygon material coordinates")
    if len(p)<3:return 0.
    f=float(sum(abs(np.linalg.det(p[[0,j,j+1]])) for j in range(1,len(p)-1)))
    if not np.isfinite(f) or f>1.+1e-10:raise ValueError("invalid fraction")
    return min(1.,f)


def joint_band_fraction(ys,lower,upper):
    """Exact shared material subset in a height band at supplied poses.

    Fixed barycentric triangle coordinates, not interpolation or force.
    Each pose contributes two independent affine half-space cuts.
    """
    a=np.asarray(ys,float)
    if a.ndim!=2 or a.shape[1]!=3 or len(a)<1 or not np.isfinite(a).all() or not np.isfinite([lower,upper]).all() or lower>upper:
        raise ValueError("invalid temporal material bands")
    p=np.eye(3)
    for y in a:
        p=clip_barycentric(p,y,lower,True)
        if len(p)<3:return 0.
        p=clip_barycentric(p,y,upper,False)
        if len(p)<3:return 0.
    return fraction(p)


def medial_partition(g,raw,bind,side):
    """Subdivide only the fixed midfoot material bin; exact area partition."""
    p=raw[g.ids].astype(float)
    lateral=np.cross([0.,1.,0.],g.axis)
    sign=1. if side=="left" else -1.
    lat=sign*(p-bind[g.ankle])@lateral
    refs=[];weights=[];regions=[];down=[];parent=[]
    def add(poly,n,k):
        for j in range(1,len(poly)-1):
            w=poly[[0,j,j+1]]
            if np.linalg.det(w)>1e-14:
                refs.append(g.ref[n]);weights.append(w);regions.append(k);down.append(g.material_down[n]);parent.append(n)
    for n,reg in enumerate(g.region):
        poly=g.weight[n]
        if reg==0:add(poly,n,0)
        elif reg==2:add(poly,n,3)
        elif reg==3:add(poly,n,4)
        elif reg==1:
            value=lat[g.ref[n]]
            z=poly@value
            if np.all(z>=0.):add(poly,n,1)
            elif np.all(z<=0.):add(poly,n,2)
            else:
                add(clip_barycentric(poly,value,0.,True),n,1)
                add(clip_barycentric(poly,value,0.,False),n,2)
        else:raise RetargetError("unknown source region")
    refs=np.asarray(refs,dtype=np.int64);weights=np.asarray(weights);regions=np.asarray(regions,int);down=np.asarray(down,bool)
    xyz=np.einsum("fij,fjk->fik",weights,p[refs])
    raw_n=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    mat_area=.5*np.linalg.norm(raw_n,axis=1)
    old=np.einsum("fij,fjk->fik",g.weight,p[g.ref])
    old_area=.5*np.linalg.norm(np.cross(old[:,1]-old[:,0],old[:,2]-old[:,0]),axis=1)
    reconstructed=np.bincount(parent,weights=mat_area,minlength=len(g.ref))
    err=float(np.max(np.abs(reconstructed-old_area)))
    if err>1e-12 or not down.any() or np.any(~np.isfinite(mat_area)):raise RetargetError("material area not conserved")
    loc_reg=np.clip(np.searchsorted(g.bounds,g.along,side="right")-1,0,3)
    vertex_region=np.where(loc_reg==0,0,np.where(loc_reg==1,np.where(lat>=0.,1,2),loc_reg+1))
    return dict(ref=refs,weight=weights,region=regions,down=down,mat_area=mat_area,
        vertex_region=vertex_region,raw_neutral_area_conservation_m2=err,lateral_axis=lateral,lat=lat)


def finite_region_measure(part,foot,floor,tol):
    """Projected area and true coplanarity from actual weighted skin."""
    q=np.einsum("fij,fjk->fik",part["weight"],np.asarray(foot,float)[part["ref"]])
    n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);y=q[:,:,1]
    proj=.5*np.abs(n[:,1]);down=part["down"]&(n[:,1]<0.)
    reg=part["region"];b=band_fraction(np.sort(y,axis=1),floor-tol,floor+tol)
    any_low=float(np.asarray(foot)[:,1].min());a=np.bincount(reg,weights=proj*b*down,minlength=5)
    minY=np.array([y[(reg==k)&down].min() if np.any((reg==k)&down) else np.nan for k in range(5)])
    if not np.isfinite(minY).all():raise RetargetError("missing fixed downward region")
    exact=np.bincount(reg,weights=proj*down*np.all(y==floor,axis=1),minlength=5)
    return dict(y=y,down=down,band_fraction=b,projected_area=a,exact_area=exact,
        region_min_y=minY,whole_min_y=any_low,region_gap=np.maximum(0.,minY-any_low))


def common_material(part,frames,tol):
    """Neutral true 3D material area shared across given discrete poses."""
    keep=np.logical_and.reduce([f["down"]&(f["band_fraction"]>0.) for f in frames])
    v=np.zeros(5);count=0
    for k in np.flatnonzero(keep):
        f=joint_band_fraction(np.stack([a["y"][k] for a in frames]),FLOOR-tol,FLOOR+tol)
        if f>0.:
            v[part["region"][k]]+=f*part["mat_area"][k];count+=1
    return v,count


def ranges(x):
    a=np.asarray(x,float)
    return [float(a.min()),float(a.max())]


def source_geometry(clip,cal,d,p,r,asset,raw,g,part,model):
    rc=len(clip.joints[0].channels);v=np.zeros((1,clip.channel_count));v[0,:rc]=clip.values[0,:rc]
    neutral,_=evaluate_native_fk(replace(clip,values=v))
    sn=d["names"];sf=_frames(neutral[0],sn,True,UP);bind=d["bind"]
    names=asset["rig"]["jointNames"];tn=d["tn"];out={}
    scale=cal.morphology_scale(sum(d["lengths"].values())/2.)
    for s in SIDES:
        F=sn[s.capitalize()+"Foot"];T=sn[s.capitalize()+"ToeBase"]
        markers=[sn[s.capitalize()+suffix] for suffix in ("SoleHeel_Estimated","SoleToe_Estimated")]
        foot=tn[s+"_foot"];toe=tn[s+"_toe_base"];S=sf[s+"_foot"];D=d["tf"][s+"_foot"]
        idx=g[s].ids;q=raw[idx].astype(float)
        rgn=part[s]["vertex_region"]
        h=np.flatnonzero(rgn==0);t=np.flatnonzero(rgn==4)
        he=int(h[np.argmin(q[h,1])]);to=int(t[np.argmin(q[t,1])])
        # Independent source marker and actual target material endpoints
        # have their own geometry frames; clinical landmark equivalence
        # is not asserted. No solve, offset or orientation correction.
        qsrc=(neutral[0,markers]-neutral[0,F])@S*scale
        qtar=(q[[he,to]]-bind[foot])@D
        src_chord=(neutral[0,markers[1]]-neutral[0,markers[0]])*scale
        tar_chord=q[to]-q[he]
        f=lambda u,up:math.degrees(math.atan2(float(u@up),float(np.linalg.norm(u-up*(up@u)))))
        weights={};skin=asset["skin_weight"][idx];si=asset["skin_index"][idx]
        for k,n in enumerate(REGIONS):
            sel=rgn==k;w=skin[sel];j=si[sel]
            weights[n]={"vertices":int(sel.sum()),"foot_weight_min_max":ranges((w*(j==foot)).sum(1)),
                "toe_weight_min_max":ranges((w*(j==toe)).sum(1)),
                "other_control_weight_max":float((w*((j!=foot)&(j!=toe))).sum(1).max())}
        rig=model.deformation_rig;helper=[str(rig.joint_names[i]) for i in range(len(bind),len(rig.joint_names))
                 if int(rig.control_joint_indices[i]) in (foot,toe)] if rig is not None else []
        out[s]={"source_estimated_marker_parent_names":[clip.joints[clip.joints[i].parent].name for i in markers],
            "source_foot_descendants":[j.name for j in clip.joints if j.parent in (F,T)],
            "target_foot_children":[names[i] for i in np.flatnonzero(asset["joint_parent"]==foot)],
            "target_toe_children":[names[i] for i in np.flatnonzero(asset["joint_parent"]==toe)],
            "target_toe_ROM_exists":s+"_toe_base" in asset["rig"]["rom"],"native_deformation_helpers_for_foot_and_toe":helper,
            "source_neutral_marker_offsets_geometric_foot_frame_m":qsrc.tolist(),
            "actual_target_neutral_material_proxy_offsets_geometric_foot_frame_m":qtar.tolist(),
            "neutral_source_marker_chord_length_m":float(np.linalg.norm(src_chord)),
            "neutral_actual_target_material_chord_length_m":float(np.linalg.norm(tar_chord)),
            "neutral_source_marker_chord_elevation_deg":f(src_chord,UP),
            "neutral_target_material_chord_elevation_deg":f(tar_chord,np.array([0.,1.,0.])),
            "fixed_material_proxy_indices_in_process_only":True,"source_midfoot_forefoot_pressure_landmarks_supplied":False,
            "material_vertex_weights_by_region":weights}
    return out


def phase_measure(frames,sel,tol,part,ticks):
    ii=np.flatnonzero(sel)
    if not len(ii):return None
    a=np.array([frames[i]["projected_area"] for i in ii]);ex=np.array([frames[i]["exact_area"] for i in ii])
    gap=np.array([frames[i]["region_gap"] for i in ii])
    all_common,count=common_material(part,[frames[i] for i in ii],tol)
    out={}
    for j,n in enumerate(REGIONS):
        out[n]={"strict_floor_band_projected_area_range_m2":ranges(a[:,j]),
            "strict_floor_band_positive_area_ticks":int(np.sum(a[:,j]>0.)),
            "exact_coplanar_floor_area_max_m2":float(ex[:,j].max()),
            "region_min_above_whole_floor_min_range_m":ranges(gap[:,j]),
            "minimax_vertical_translation_error_range_m":ranges(.5*gap[:,j]),
            "ticks_even_possible_region_and_whole_min_both_old_tolerance":int(np.sum(gap[:,j]<2.*tol)),
            "same_neutral_material_area_common_all_phase_ticks_m2":float(all_common[j])}
    return {"ticks":[int(ticks[ii[0]]),int(ticks[ii[-1]])],"samples":len(ii),
        "common_material_fragment_count":int(count),"regions":out}


def diagnose(clip,asset,model):
    if asset["manifest"]["sourceWeightsSha256"]!=SOURCE_WEIGHTS:raise RetargetError("unexpected official source")
    a,audit=source_audit(clip);cal,p,r,names,votes,choice=a
    w,s,h,k,l,m=choice
    if (w["frames"],s,h,k,l,m)!=([3159,3304],1,3169,3182,3175,3224):raise RetargetError("pinned source window changed")
    ticks=np.arange(h,m+1);d,local,meta,pelvis_local=_map_source(clip,asset,cal,p,r,names,w)
    route,plan=route_fixture(ROOT/"tests/fixtures/world_footfalls_v1.json")["straight"];d,placement=_fixed_world(d,route,plan,ticks)
    raw=np.asarray(model(identity=np.zeros(model.identity_dim,np.float32),expression=np.zeros(model.expression_dim,np.float32)),np.float32)
    base=apply_morphs(asset,{});masks=dict(zip(SIDES,foot_masks(base),strict=True))
    R={s:d["world"][s+"_foot"][ticks] for s in SIDES}
    g={};ar={};v={};reg={};parts={}
    for s in SIDES:
        g[s],ar[s],v[s],reg[s]=foot_geometry(asset,raw,base,masks,s,d,local,R[s],ticks)
        parts[s]=medial_partition(g[s],raw,d["bind"],s)
    src={s:d["source_world"][ticks,names[s.capitalize()+"Foot"]] for s in SIDES}
    goal,mi,stations,events,flags=continuous_roll(v["right"],src["right"],ar["right"],local["right"][ticks],R["right"],ticks,
        FLOOR_TOL_L*d["lengths"]["right"])
    if flags or goal is None or [a["scalar"]["frames"] for a in events]!=[[3198,3199],[3223,3224]]:
        raise RetargetError("previous actual uncorrected roll stations changed")
    G={"left":src["left"].copy(),"right":goal}
    for i in ticks:decode_semantic_angles("hips",pelvis_local[i-w["frames"][0]],asset["rig"]["rom"])
    cand,rom=_fit_lists(d,asset,{s:(G[s],R[s]) for s in SIDES},ticks)
    if any(not c for s in SIDES for c in cand[s]):raise RetargetError("previous fully rated stance did not reproduce")
    seq={s:choose_continuous(cand[s],clip.frame_time_s) for s in SIDES}
    tn=d["tn"];pa=asset["joint_parent"];bind=d["bind"];j=np.flatnonzero(pa>=0);lens=np.linalg.norm(bind[j]-bind[pa[j]],axis=1)
    frames={s:[] for s in SIDES};feet={s:[] for s in SIDES};ank={s:[] for s in SIDES};bod=[];bone=0.
    for q,i in enumerate(ticks):
        wp,wr,cor=_partial_pose_frame(d,asset,seq,q,int(i))
        for s in SIDES:
            foot,toe=[tn[s+"_"+j] for j in ("foot","toe_base")];wr[toe]=wr[foot]@local[s][i]
            ank[s].append(wp[foot])
        bone=max(bone,float(np.max(np.abs(np.linalg.norm(wp[j]-wp[pa[j]],axis=1)-lens))))
        skin=linear_blend_skin(apply_morphs(asset,{},cor),asset["joint_bind"],asset["skin_index"],asset["skin_weight"],
                            wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(skin).all():raise RetargetError("nonfinite actual skin")
        bod.append(float(skin[:,1].min()-FLOOR))
        for s in SIDES:
            q=skin[masks[s]].astype(float);feet[s].append(q)
            frames[s].append(finite_region_measure(parts[s],q,FLOOR,FLOOR_TOL_L*d["lengths"][s]))
    prev_source=source_geometry(clip,cal,d,p,r,asset,raw,g,parts,model)
    phase={"whole":np.ones(len(ticks),bool),"exclusive_heel":ticks<l,"both_markers":(ticks>=l)&(ticks<=k),"exclusive_toe":ticks>k}
    out={"accepted":False,"no_orientation_shape_solver_changes":True,"source_id":"004","source_frames":[h,m],
         "source_marker_observations":explicit_marker_states(votes,h,m),"source_audit":audit,
         "world_placement":placement,"source_to_target_neutral_correspondence":prev_source,
         "source_footwear_or_true_pressure_not_established_by_BVH":True,"actual_full_skin_samples":len(ticks),
         "pelvis_root_bones_ROM_fixed":True,"all_parent_bone_error_m":bone,"whole_skin_min_floor_m":min(bod),
         "same_old_source_ankle_and_point_roll":True,"left_support_not_inferred":True,"sides":{}}
    for s in SIDES:
        part=parts[s];tol=FLOOR_TOL_L*d["lengths"][s];fs=frames[s];pp=np.array(feet[s])
        observed={}
        for side_marker in ("Heel","Toe"):
            pos=d["source_world"][ticks,names[s.capitalize()+"Sole"+side_marker+"_Estimated"]]
            speed=np.linalg.norm(np.diff(pos,axis=0),axis=1)/clip.frame_time_s
            observed[side_marker]={"source_height_above_declared_floor_m":ranges(pos[:,1]-FLOOR),
                "source_estimated_marker_speed_m_s":ranges(speed),"source_marker_no_force_contact_claim":True}
        old=ankle_derivatives(src[s],clip.frame_time_s);new=ankle_derivatives(np.array(ank[s]),clip.frame_time_s)
        areas=[];zero=[]
        for i in range(len(fs)-1):
            c,n=common_material(part,fs[i:i+2],tol);areas.append(c)
            if n==0:zero.append([int(ticks[i]),int(ticks[i+1])])
        ar2=np.asarray(areas)
        # Fixed raw vs existing neutral plantar shape measurements at
        # its own min plane. This is not a contact pose.
        neutral0=finite_region_measure(part,raw[g[s].ids],float(raw[g[s].ids,1].min()),tol)
        neutral1=finite_region_measure(part,base[g[s].ids],float(base[g[s].ids,1].min()),tol)
        row={"source_estimated_markers":observed,"source_material_partition_area_conservation_error_m2":part["raw_neutral_area_conservation_m2"],
             "raw_neutral_region_gaps_m":neutral0["region_gap"].tolist(),"runtime_neutral_region_gaps_m":neutral1["region_gap"].tolist(),
             "material_region_order":list(REGIONS),
             "actual_whole_foot_floor_gap_m":ranges([f["whole_min_y"]-FLOOR for f in fs]),
             "actual_foot_ankle_source_relative_jerk_ratio":new[2]/old[2],
             "all_adjacent_pairs_same_material_band_area_neutral_m2":ranges(np.sum(ar2,axis=1)),
             "adjacent_tick_pairs_with_no_shared_positive_material_band":zero,
             "adjacent_common_region_area_range_neutral_m2":{n:ranges(ar2[:,j]) for j,n in enumerate(REGIONS)},
             "actual_discrete_closed_floor_area_all_ticks_m2":ranges([f["exact_area"].sum() for f in fs]),
             "phases":{n:phase_measure(fs,x,tol,part,ticks) for n,x in phase.items()}}
        if s=="right":
            row["previous_fixed_station_anchor_errors_m"]=[float(np.linalg.norm(pp[a:b,j]-Q,axis=1).max()) for a,b,j,Q in stations]
            if abs(row["actual_foot_ankle_source_relative_jerk_ratio"]-1.7127192433604121)>1e-7:
                raise RetargetError("prior uncorrected actual ankle trace changed")
        out["sides"][s]=row
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source004",type=Path)
    p.add_argument("verified_gnm_pack",type=Path);p.add_argument("official_weights",type=Path);a=p.parse_args()
    size=HOLD_REFERENCES["004"][0]
    if a.source004.stat().st_size!=size:p.error("wrong source size")
    with a.source004.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    with a.official_weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("wrong official source")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(a.official_weights))
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack),model),indent=2,allow_nan=False))
if __name__=="__main__":main()
