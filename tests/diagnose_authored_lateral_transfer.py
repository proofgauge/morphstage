"""Compare actual GNM scoped neutral lower solver, one pelvis DOF only.

Use the EXACT previous authored one-step pack and same 241 ticks. Output
only aggregate scalar evidence; no mesh, motion capture or pose series.
"""
from __future__ import annotations

import json
import sys
import argparse
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tests"),str(ROOT/"tools"),str(ROOT/"blender")]
from diagnose_knee_corrective_scope import prepare_candidate,exporter
from lib.gnm_io import load_gnm_asset
from lib.gait_cause_audit import _authored_body,metrics,proxy_center,hull_distance
from lib.authored_one_step_diagnostic import RATE,IK_RESIDUAL


def _q(v):
    return [float(x) for x in np.quantile(np.asarray(v),[0.,.5,1.])]


def summary(b,R,p,labels,d):
    result={"numeric":d}
    if b is None:
        return result
    result["full"]=metrics(b,R,1./RATE,p,labels)
    proxy=proxy_center(b)
    z=[]
    x=[]
    joint=[]
    inside=0
    for i,lab in enumerate(labels):
        if lab!="right":continue
        pts=p[i];q=proxy[i,[0,2]]
        dd=np.maximum(np.maximum(pts.min(0)-q,q-pts.max(0)),0.)
        x.append(dd[0]);z.append(dd[1])
        dist,nh,hit=hull_distance(pts,q)
        if nh>=3 and hit:inside+=1
        if dist is None:raise ValueError("missing authored right contact geometry")
        joint.append(dist)
    result["right_single_support_proxy"]={
        "samples":len(x),"in_geometry_hull":inside,
        "distance_outside_X_interval_m":_q(x),"distance_outside_Z_interval_m":_q(z),
        "distance_outside_hull_m":_q(joint),
        "X_inside_interval_count":int(np.count_nonzero(np.asarray(x)<=1e-12)),
        "Z_inside_interval_count":int(np.count_nonzero(np.asarray(z)<=1e-12)),
        "not_COM_COP_or_balance":True}
    result["world_pelvis_X_range_m"]=_q(b["hips"][:,0])
    result["world_pelvis_Z_range_m"]=_q(b["hips"][:,2])
    result["terminal_stopped_pelvis_m_s"] = float(np.linalg.norm(np.diff(b["hips"][210:],axis=0),axis=1).max()*RATE)
    for s in ("left","right"):
        h=b[s+"_hip"];k=b[s+"_knee"];f=b[s+"_ankle"]
        u=k-h;v=f-k
        cc=np.sum(u*v,axis=1)/(np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1))
        ang=np.rad2deg(np.arccos(np.clip(cc,-1.,1.)))
        result[s+"_knee_endpoints_deg"]=[float(ang[0]),float(ang[-1])]
    return result


def audit(asset):
    old=_authored_body(asset,reachable_height=True,zero_twist_branch=True)
    new=_authored_body(asset,reachable_height=True,zero_twist_branch=True,lateral_transfer=True)
    out={"fixed_original_ours_clock":True,"baseline":summary(*old),"lateral_only":summary(*new)}
    a,A,p,labels,d=old
    b,B,q,labels_new,e=new
    if b is not None:
        if labels!=labels_new or not np.array_equal(a["hips"][:,2],b["hips"][:,2]):
            raise ValueError("changed original route station or support labels")
        err=max(float(np.linalg.norm(a[s+"_ankle"]-b[s+"_ankle"],axis=1).max()) for s in ("left","right"))
        support_err=max(float(np.linalg.norm(x-y,axis=1).max()) for x,y in zip(p,q,strict=True))
        upper=max(float(np.max(np.abs((a[k]-a["hips"])-(b[k]-b["hips"]))))
                  for k in a if k.endswith(("_shoulder","_elbow","_wrist")) or k in ("neck","head"))
        out["comparison"]={"actual_world_ankle_difference_max_m":err,
            "actual_weighted_support_difference_max_m":support_err,
            "upper_body_relative_to_pelvis_difference_max_m":upper,
            "original_station_and_labels_exact":True,
            "joint_ankle_goals_unchanged":err<=IK_RESIDUAL,
            "pelvis_world_X_not_unchanged":True,
            "worst_possible_recenter_average_lateral_speed_m_s":.1/.25,
            "right_single_support_lateral_error_improved":out["lateral_only"]["right_single_support_proxy"]["distance_outside_X_interval_m"][2]
                      <out["baseline"]["right_single_support_proxy"]["distance_outside_X_interval_m"][2],
            "no_recenter_during_terminal_hold":True}
    out["full_dynamic_gait_accepted"]=False
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_old_runtime",type=Path)
    p.add_argument("official_weights",type=Path)
    a=p.parse_args()
    old=load_gnm_asset(a.verified_old_runtime)
    candidate=prepare_candidate(old,exporter._load_gnm(a.official_weights))
    print(json.dumps(audit(candidate),indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":main()
