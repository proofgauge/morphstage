"""GAUGE satin textile-bending offline measured-data intake and scoring.
No external executable code loaded; no material fitting, simulation or data writing.
Use --manifest and --trajectory paths containing author-released JSON files.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

REVISION="033bbe0ecc5283128cae590c447875066847f298"
SOURCE="https://huggingface.co/datasets/InternRobotics/GAUGE-Dataset"
META_SHA256="05821bc1321455b2799759ab2dce54756c956c2c916a87a4414cf8986073fea5"
TRIAL_SHA256={1:"9dd93c34b5fa8453fda4c3d060fc640087244e45df462da0ad645c606ecf4c2d",2:"1d9d9edb1919b8e0e63d96c464e1144fe9c34abc784e1a9d12ed80d471c5f727",3:"2dda28b6248b5f9ba3ec83cea52eb914bff93b9c2edd17d62f576b55759ace71"}
IDENTITY="GAUGE / textile bending / satin"
MAX_RECORD_BYTES=600000
MARKERS=14

def read_json(raw:bytes,cap:int,digest:str|None=None):
    if len(raw)>cap or len(raw)<2:raise ValueError("input size")
    sha=hashlib.sha256(raw).hexdigest()
    if digest is not None and sha!=digest:raise ValueError("source digest mismatch")
    def reject(c):raise ValueError("non-finite JSON literal")
    obj=json.loads(raw,parse_constant=reject)
    if not isinstance(obj,dict):raise ValueError("expected JSON object")
    return obj,sha

def read_manifest(raw):
    obj,sha=read_json(raw,20000,META_SHA256)
    support=obj["tasks"]["default"]
    if support["record"]["fps"]!=30 or support["record"]["dim"]!=["x","y","z"]:raise ValueError("unexpected measurement convention")
    q=obj["assets"]["textile"]["material"]["satin"]
    # These values are used as source identity/provenance, not converted to
    # another engine's coefficients. In particular bend value is source K_theta.
    expect={"mass":.0113936,"density":.07121,"thickness":.00014,
            "stretch stiffness":77.15638,"bend stiffness":1.47498e-6,"shear stiffness":1.00797,
            "friction":.476749,"restitution":.22468}
    if q!=expect:raise ValueError("unexpected satin material")
    np.testing.assert_allclose(q["mass"],q["density"]*.40*.40,rtol=1e-12)
    rest=np.asarray(obj["markers"]["translation"],dtype=float)
    if rest.shape!=(MARKERS,3) or not np.isfinite(rest).all():raise ValueError("nominal marker geometry")
    chain_idx=np.arange(MARKERS).reshape(7,2).T
    np.testing.assert_allclose(np.linalg.norm(np.diff(rest[chain_idx],axis=1),axis=-1),.05,atol=1e-9)
    return obj,sha,rest,chain_idx

def channels(v,keys):
    a=np.column_stack([v[k] for k in keys]).astype(float)
    if a.ndim!=2 or a.shape[0]<3 or not np.isfinite(a).all():raise ValueError("missing data or non-finite channel")
    return a

def read_trial(raw,trial,nominal):
    if trial not in TRIAL_SHA256:raise ValueError("unpinned trial; no automatic acceptance")
    obj,sha=read_json(raw,MAX_RECORD_BYTES,TRIAL_SHA256[trial])
    if obj["FPS"]!=30 or obj["translation unit"]!="mm" or obj["euler order"]!="ZYX":
        raise ValueError("unexpected trajectory time/frame/units")
    fields=[f"marker-{i:02d}" for i in range(1,MARKERS+1)]
    if set(obj["textile"])!=set(fields):raise ValueError("marker ID set")
    xyz=lambda v:channels(v,["x","y","z"])*.001
    native=np.stack([xyz(obj["textile"][i]) for i in fields],axis=1)
    rods=np.stack([xyz(obj["rod_fixed"]),xyz(obj["rod_move"])],axis=1)
    quats=np.stack([channels(obj[x],["qx","qy","qz","qw"]) for x in ("rod_fixed","rod_move")],axis=1)
    if len(rods)!=len(native) or len(quats)!=len(native):raise ValueError("channel time axes differ")
    if np.max(np.abs(np.linalg.norm(quats,axis=2)-1.))>.005:raise ValueError("rod quaternion not unit")
    # Source raw numbering is a serpent, unlike nominal paired row layout.
    # Determine labels in the initial x/y plane only, not by fitting later motion.
    dist=np.linalg.norm(nominal[:,None,:2]-native[None,0,:,:2],axis=2)
    pair=np.argmin(dist,axis=1)
    rank=np.sort(dist,axis=1)
    if len(set(pair))!=MARKERS or rank[:,0].max()>.025 or (rank[:,1]-rank[:,0]).min()<.010:
        raise ValueError("ambiguous initial marker assignment; no auto repair")
    return {"sha":sha,"raw_bytes":len(raw),"trial":trial,"markers":native[:,pair],"rods":rods,"quats":quats,
            "marker_key_order":[fields[i] for i in pair],"pair_max_xy_m":float(rank[:,0].max()),
            "pair_min_assignment_margin_m":float((rank[:,1]-rank[:,0]).min())}

def curvature(p,chains):
    # Source-paper three-point circumcircle for cylindrical bending, units m^-1.
    q=p[:,chains,:]
    a=q[:,:,1:-1]-q[:,:,:-2];b=q[:,:,2:]-q[:,:,1:-1];c=a+b
    d=np.linalg.norm(a,axis=-1)*np.linalg.norm(b,axis=-1)*np.linalg.norm(c,axis=-1)
    if (d<=1e-15).any():raise ValueError("collapsed marker triple")
    core=2*np.linalg.norm(np.cross(a,b),axis=-1)/d
    out=np.zeros(q.shape[:-1])
    out[:,:,1:-1]=core
    return out

def summary(tr,nominal,chains):
    p=tr["markers"];rod=tr["rods"];q=tr["quats"]
    chain=p[:,chains,:]
    seg=np.linalg.norm(np.diff(chain,axis=2),axis=-1)
    chord=np.linalg.norm(chain[:,:,-1]-chain[:,:,0],axis=-1)
    sag=.5*(chain[:,:,0,2]+chain[:,:,-1,2])-chain[:,:,3,2]
    curv=curvature(p,chains)
    speed=np.linalg.norm(np.diff(p,axis=0),axis=-1)*30
    rodshift=np.linalg.norm(rod-rod[0],axis=-1)
    separation=np.linalg.norm(rod[:,0]-rod[:,1],axis=-1)
    return dict(trial=tr["trial"],trajectory_sha256=tr["sha"],bytes=tr["raw_bytes"],
               frames=len(p),fps=30,duration_between_samples_s=(len(p)-1)/30,
               marker_key_order=tr["marker_key_order"],max_initial_xy_mismatch_mm=tr["pair_max_xy_m"]*1000,
               min_initial_assignment_margin_mm=tr["pair_min_assignment_margin_m"]*1000,
               expected_source_markers=MARKERS,all_finite=True,
               initial_marker_chord_ratios=np.asarray(seg[0]/.05).round(8).tolist(),
               observed_chord_length_ratio_minmax=[float(seg.min()/.05),float(seg.max()/.05)],
               initial_rod_separation_mm=float(separation[0]*1000),
               final_rod_separation_mm=float(separation[-1]*1000),
               min_rod_separation_mm=float(separation.min()*1000),
               fixed_rod_max_travel_mm=float(rodshift[:,0].max()*1000),
               moving_rod_max_travel_mm=float(rodshift[:,1].max()*1000),
               max_marker_speed_mps=float(speed.max()),
               initial_midpoint_down_from_endpoint_mean_mm=(sag[0]*1000).tolist(),
               max_midpoint_down_from_endpoint_mean_mm=float(sag.max()*1000),
               last_midpoint_down_from_endpoint_mean_mm=(sag[-1]*1000).tolist(),
               peak_three_point_curvature_per_m=float(curv.max()),p95_three_point_curvature_per_m=float(np.quantile(curv[:,:,1:-1],.95)),
               metadata_density_mass_closure=True,whole_surface_contact_gate="not observable from sparse measured markers")

def score(tr,chains,pred):
    # No per-frame alignment, retiming, rigid-fit or replacement of unobserved
    # coordinates. Require output on measured sample grid in source frame.
    if pred["FPS"]!=30 or pred["translation unit"]!="m":raise ValueError("prediction frame/units")
    if pred["marker_key_order"]!=tr["marker_key_order"]:raise ValueError("prediction labels")
    p=np.asarray(pred["markers"],float);r=np.asarray(pred["rods"],float);q=np.asarray(pred["rod_quaternions_xyzw"],float)
    truth=tr["markers"]
    if p.shape!=truth.shape or r.shape!=tr["rods"].shape or q.shape!=tr["quats"].shape:raise ValueError("prediction frame count")
    if not np.isfinite(p).all() or not np.isfinite(r).all() or not np.isfinite(q).all():raise ValueError("prediction nonfinite")
    if np.max(np.abs(r-tr["rods"]))>1e-6:raise ValueError("boundary translation mismatch")
    quat_error=np.minimum(np.linalg.norm(q-tr["quats"],axis=-1),np.linalg.norm(q+tr["quats"],axis=-1))
    if np.max(quat_error)>1e-6:raise ValueError("boundary rotation mismatch")
    diff=p-truth;dist=np.linalg.norm(diff,axis=-1)
    c=curvature(p,chains);ref=curvature(truth,chains)
    return dict(marker_rmse_mm=float(np.sqrt(np.mean(dist*dist))*1000),
                marker_p95_error_mm=float(np.quantile(dist,.95)*1000),
                vertical_rmse_mm=float(np.sqrt(np.mean(diff[:,:,2]**2))*1000),
                paper_like_curvature_vector_rmse_per_m=float(np.sqrt(np.mean(np.sum((c-ref)**2,axis=(1,2))))),
                frames=len(p),global_space_and_time_alignment="none",
                actual_cloth_quality_pass=False,metric_threshold="not established; separate physical validation required")

def score_control(tr,chains):
    packet={"FPS":30,"translation unit":"m","marker_key_order":tr["marker_key_order"],
            "markers":tr["markers"].copy(),"rods":tr["rods"],"rod_quaternions_xyzw":tr["quats"]}
    same=score(tr,chains,packet)
    packet["markers"][:,:,2]+=.001
    moved=score(tr,chains,packet)
    assert same["marker_rmse_mm"]==0 and same["paper_like_curvature_vector_rmse_per_m"]==0
    np.testing.assert_allclose([moved["marker_rmse_mm"],moved["vertical_rmse_mm"]],[1.,1.],atol=1e-8)
    assert moved["paper_like_curvature_vector_rmse_per_m"]<1e-8
    return {"self_metric_zero":True,"offset_control_mm":1.,"offset_marker_rmse_mm":moved["marker_rmse_mm"],"offset_vertical_rmse_mm":moved["vertical_rmse_mm"],"offset_curvature_rmse_per_m":moved["paper_like_curvature_vector_rmse_per_m"],"source_data_replay_not_simulation":True}

def analyze(meta_raw,track,trid,pred=None):
    _,msha,nominal,chains=read_manifest(meta_raw)
    tr=read_trial(track,trid,nominal)
    return dict(status="REAL_MEASURED_TRAJECTORY_AUDIT_ONLY",material_identity=IDENTITY,source_revision=REVISION,
                metadata_sha256=msha,trajectory=summary(tr,nominal,chains),metric_controls=score_control(tr,chains),
                prediction=None if pred is None else score(tr,chains,pred),cloth_simulated=False)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest",type=Path,required=True)
    ap.add_argument("--trajectory",type=Path,required=True)
    ap.add_argument("--trial",type=int,required=True,choices=tuple(TRIAL_SHA256))
    ap.add_argument("--prediction",type=Path)
    a=ap.parse_args()
    def bounded(path,cap):
        with path.open("rb") as f:data=f.read(cap+1)
        if len(data)>cap:raise ValueError("input exceeds bound")
        return data
    p=None if a.prediction is None else read_json(bounded(a.prediction,2000000),2000000)[0]
    print(json.dumps(analyze(bounded(a.manifest,20000),bounded(a.trajectory,MAX_RECORD_BYTES),a.trial,p),allow_nan=False,indent=2))
if __name__=="__main__":main()
