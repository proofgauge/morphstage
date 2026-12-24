"""Read-only GAUGE satin geometry, stationarity, event, and contact-observability audit.

This is a source-data audit, not a solver. Supply the exact MIT-release files;
no external code or asset loading by a simulator, network, alignment, or fitting.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import numpy as np
from diagnose_gauge_satin_bending import (
    MAX_RECORD_BYTES, TRIAL_SHA256, read_manifest, read_trial, read_json, score, curvature
)

ROD_SHA256="6f5c8ae8f420240c4a0606810e9623805c97d6f858caeb61fbd0c95eab528a23"
TEXTILE_SHA256="cbe1caa4697aaa37f161e9a34cdbbeac2278f3fc65b7cd258f94e296d70d9142"
WINDOW_SAMPLES=61 # endpoints exactly two seconds apart at 30 Hz
POSITION_MM=.2
HALF_MEANS_MM=.05

def bounded(path,limit):
    with Path(path).open("rb") as f: raw=f.read(limit+1)
    if len(raw)>limit: raise ValueError("input too large")
    return raw

def mesh_summary(raw,sha,n,f):
    if len(raw)>1_000_000 or hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError("unexpected measurement asset")
    vertices=[]; triangles=[]
    for line in raw.decode("utf-8").splitlines():
        tok=line.split()
        if not tok: continue
        if tok[0]=="v":
            if len(tok)!=4: raise ValueError("non-XYZ vertex")
            vertices.append([float(s) for s in tok[1:]])
        elif tok[0]=="f":
            if len(tok)!=4: raise ValueError("nontriangle")
            triangles.append([int(s.split("/")[0])-1 for s in tok[1:]])
    p=np.array(vertices,float); tri=np.array(triangles,int)
    if p.shape!=(n,3) or tri.shape!=(f,3) or not np.isfinite(p).all():
        raise ValueError("mesh identity")
    if tri.min()<0 or tri.max()>=n: raise ValueError("face index")
    face=p[tri]
    ar=.5*np.linalg.norm(np.cross(face[:,1]-face[:,0],face[:,2]-face[:,0]),axis=-1)
    if (ar<=0).any(): raise ValueError("zero area triangle")
    edges=Counter(tuple(sorted((a,b))) for row in tri for a,b in zip(row,np.roll(row,-1)))
    if not set(edges.values())<= {1,2}: raise ValueError("non-manifold incidence")
    edge=np.asarray(list(edges),int)
    lengths=np.linalg.norm(p[edge[:,1]]-p[edge[:,0]],axis=1)
    return p,dict(vertices=n,triangles=f,unique_edges=len(edges),boundary_edges=sum(v==1 for v in edges.values()),
                  bounds_m=[p.min(0).tolist(),p.max(0).tolist()],
                  total_triangle_area_m2=float(ar.sum()),
                  rest_edge_min_mean_max_m=[float(lengths.min()),float(lengths.mean()),float(lengths.max())])

def geometry(rod_obj,textile_obj,manifest):
    r,rod=mesh_summary(rod_obj,ROD_SHA256,4482,8960)
    p,cloth=mesh_summary(textile_obj,TEXTILE_SHA256,6561,12800)
    np.testing.assert_allclose(rod["bounds_m"],[[-.002,-.2,-.002],[.002,.2,.002]],atol=1e-10)
    assert rod["boundary_edges"]==0
    radial=np.linalg.norm(r[:,[0,2]],axis=-1)
    assert radial.max()<.002001
    np.testing.assert_allclose(cloth["bounds_m"],[[0,-.2,-.2],[0,.2,.2]],atol=1e-10)
    np.testing.assert_allclose(cloth["total_triangle_area_m2"],.16,rtol=1e-12)
    assert cloth["boundary_edges"]==320
    axes=[np.unique(p[:,i]) for i in (1,2)]
    for a in axes: np.testing.assert_allclose(np.diff(a),.005,atol=1e-10)
    assert all(len(a)==81 for a in axes)
    d=manifest["tasks"]["default"]
    # Metadata's Y+90deg sends local sheet z to world x.
    np.testing.assert_allclose(d["orientation"]["textile"],[0,90,0])
    center=np.asarray(d["translation"]["textile"],float)
    cloth_x=center[0]+np.array([-.2,.2])
    rod_x=np.sort([d["translation"]["rod_move"][0],d["translation"]["rod_fixed"][0]])
    gap=np.abs(cloth_x-rod_x)
    assert np.allclose(gap,.005)
    m=manifest["assets"]["textile"]["material"]["satin"]
    mass=m["mass"]; ks=m["stretch stiffness"]; sh=m["shear stiffness"]
    thick=m["thickness"]; hinge=m["bend stiffness"]
    newton_sh=ks/2.7
    return dict(rod_sha256=ROD_SHA256,textile_sha256=TEXTILE_SHA256,rod=rod,textile=cloth,
                nominal_rod_center_gap_mm=float(np.ptp(rod_x)*1000),
                nominal_sheet_edge_to_rod_axis_mm=(gap*1000).tolist(),
                nominal_sheet_edge_to_rod_surface_gap_mm=((gap-.002)*1000).tolist(),
                same_specimen_mass_closure_kg=mass,
                gravity_load_reference_N=mass*9.80665,gravity_areal_load_reference_N_m2=m["density"]*9.80665,
                gravity_reference="standard terrestrial g=9.80665, not measured site value",
                effective_mappings_not_measurement=dict(
                    E_Pa=ks/thick,isotropic_nu_unclamped=ks/(2*sh)-1,
                    isaac_fallback_nu=.45,isaac_mesh_specific_bend=hinge/(4*thick**3),
                    genesis_stretch_compliance=1/ks,genesis_bend_compliance=1/hinge,
                    newton_shear_prior_N_m=newton_sh,newton_shear_prior_vs_measured=newton_sh/sh,
                    newton_area_coefficient=2*newton_sh*(ks-2*newton_sh)/(4*newton_sh-ks),
                    newton_edge_ke=hinge/cloth["rest_edge_min_mean_max_m"][1]))

def rotate(q,v):
    u=q[...,:3]
    uv=np.cross(u,v)
    return v+2*(q[...,3:]*uv+np.cross(u,uv))

def sag(p,chains):
    c=p[:,chains,:]
    # Mean over the two sampled edge chains, not unobserved sheet center.
    return np.mean(.5*(c[:,:,0,2]+c[:,:,-1,2])-c[:,:,3,2],axis=1)

def signed_cylinder_point_distance(p,rods,q):
    axis=rotate(q,np.array([0.,1.,0.]))
    d=p[:,:,None,:]-rods[:,None,:,:]
    z=np.sum(d*axis[:,None,:,:],axis=-1)
    radial=np.linalg.norm(d-z[...,None]*axis[:,None,:,:],axis=-1)
    pair=np.stack([radial-.002,np.abs(z)-.2],axis=-1)
    return np.linalg.norm(np.maximum(pair,0),axis=-1)+np.minimum(np.max(pair,axis=-1),0)

def event(p,chains):
    z=sag(p,chains)
    k=int(np.argmax(z))
    return dict(peak_mean_edge_sag_mm=float(z[k]*1000),
                first_peak_frame=k,first_peak_source_grid_s=k/30)

def audit(tr,chains,pred=None):
    p=tr["markers"]; r=tr["rods"]; q=tr["quats"]
    q=q/np.linalg.norm(q,axis=-1,keepdims=True)
    s=sag(p,chains)*1000
    # Actual local cylinder geometry. Axis tips capture center and axis
    # motion; four side points also reveal twist about the rod's own axis.
    local=np.array([[0,.2,0],[0,-.2,0],[.002,0,0],[-.002,0,0],[0,0,.002],[0,0,-.002]])
    proxy=r[:,:,None,:]+rotate(q[:,:,None,:],local[None,None,:,:])
    windows=[]
    for i in range(len(p)-WINDOW_SAMPLES+1):
        j=i+WINDOW_SAMPLES
        sg=s[i:j]
        pp=p[i:j];pr=proxy[i:j]
        windows.append((i,float(np.ptp(sg)),float(abs(np.mean(sg[:30])-np.mean(sg[31:]))),
                        float(np.linalg.norm(pp-pp[0],axis=-1).max()*1000),
                        float(np.linalg.norm(pr-pr[0],axis=-1).max()*1000),float(sg.mean())))
    w=np.asarray(windows)
    if not len(w): raise ValueError("record shorter than stationarity window")
    sag_ok=(w[:,1]<POSITION_MM)&(w[:,2]<HALF_MEANS_MM)
    rod_ok=w[:,4]<POSITION_MM
    all_ok=sag_ok&rod_ok&(w[:,3]<POSITION_MM)
    best=w[np.argmin(np.maximum(w[:,3],w[:,4]))]
    dist=signed_cylinder_point_distance(p,r,q)
    # Analytical inside control: exact center of first rod in a single frame.
    inside=signed_cylinder_point_distance(r[:1,:1],r[:1],q[:1])[0,0,0]
    np.testing.assert_allclose(inside,-.002,atol=1e-12)
    tr_event=event(p,chains)
    assert 3<tr_event["first_peak_frame"]<len(p)-4
    # A strictly diagnostic delayed marker signal on the original rod time
    # grid. Never shift actual predictions to improve scores.
    delayed=np.concatenate([np.repeat(p[:1],3,axis=0),p[:-3]],axis=0)
    delayed_event=event(delayed,chains)
    lag=delayed_event["first_peak_source_grid_s"]-tr_event["first_peak_source_grid_s"]
    np.testing.assert_allclose(lag,.1,atol=1e-12)
    c=curvature(p,chains)
    result=dict(trial=tr["trial"],frames=len(p),sha256=tr["sha"],
                observed_event=tr_event,peak_chain_curvature_m_inv=float(c.max()),
                timing_control_delay_frames=3,timing_control_peak_delay_s=lag,
                stationarity=dict(source_table5_proxy_threshold_mm=POSITION_MM,
                    source_table5_half_window_mean_threshold_mm=HALF_MEANS_MM,
                    window_samples=WINDOW_SAMPLES,windows=len(w),
                    mean_edge_sag_proxy_stationary_count=int(sag_ok.sum()),
                    rod_tip_and_sidepoint_stationary_count=int(rod_ok.sum()),
                    all_sampled_points_and_rods_stationary_count=int(all_ok.sum()),
                    best_window_start_frame=int(best[0]),best_window_start_s=float(best[0]/30),
                    best_window_sag_peak_to_peak_mm=float(best[1]),
                    best_window_sag_half_mean_difference_mm=float(best[2]),
                    best_window_max_marker_displacement_from_start_mm=float(best[3]),
                    best_window_max_rod_proxy_displacement_from_start_mm=float(best[4]),
                    best_window_mean_edge_sag_mm=float(best[5])),
                contact_observability=dict(
                    min_measured_marker_to_model_rod_signed_distance_mm=float(dist.min()*1000),
                    by_rod_mm=(dist.min(axis=(0,1))*1000).tolist(),
                    sampled_point_pairs_inside_model_rods=int((dist<0).sum()),
                    inside_control_mm=float(inside*1000),
                    whole_surface_contact="UNOBSERVED",attachment="UNOBSERVED",
                    self_contact="UNOBSERVED"),
                prediction=None,physical_solver="HOLD")
    if pred is not None:
        metrics=score(tr,chains,pred)
        pm=np.asarray(pred["markers"],float)
        pe=event(pm,chains)
        metrics.update(first_peak_event_error_s=pe["first_peak_source_grid_s"]-tr_event["first_peak_source_grid_s"],
                       peak_mean_edge_sag_error_mm=pe["peak_mean_edge_sag_mm"]-tr_event["peak_mean_edge_sag_mm"],
                       sampled_marker_min_model_rod_sdf_mm=float(signed_cylinder_point_distance(pm,r,q).min()*1000),
                       surface_contact_gate="NOT EVALUATED: require candidate full-surface checks",
                       stationary_ground_truth="not established",time_warp="none")
        result["prediction"]=metrics
    return result

def analyze(meta,track,trial,rod,cloth,pred=None):
    manifest,_,nominal,chains=read_manifest(meta)
    return dict(status="MEASURED_GEOMETRY_AND_OBSERVABILITY_ONLY",simulated=False,
                geometry=geometry(rod,cloth,manifest),audit=audit(read_trial(track,trial,nominal),chains,pred))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","trajectory","rod-obj","textile-obj"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--trial",type=int,choices=tuple(TRIAL_SHA256),required=True)
    p.add_argument("--prediction",type=Path)
    a=p.parse_args()
    pred=None if a.prediction is None else read_json(bounded(a.prediction,2_000_000),2_000_000)[0]
    out=analyze(bounded(a.manifest,20000),bounded(a.trajectory,MAX_RECORD_BYTES),a.trial,
                bounded(a.rod_obj,1_000_000),bounded(a.textile_obj,1_000_000),pred)
    print(json.dumps(out,allow_nan=False,indent=2))
if __name__=="__main__":main()
