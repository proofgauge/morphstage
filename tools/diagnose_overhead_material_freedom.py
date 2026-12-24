"""One material-graph proximal sleeve freedom probe on the actual held 135° pose.

Do not alter body, pose, source pattern or old collision solver. The
already pinned five material paths, cuff and external boundary are fixed.
This regularizes garment-only residual about a rigid arm frame BEFORE
collision; no contact-derived target, friction or claimed cloth physics.
"""
from pathlib import Path
import argparse,sys,json,base64,hashlib,time
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_overhead_local_material as M
import diagnose_actual_overhead_reach as H
import diagnose_finite_triangle_contact as F
import diagnose_finite_triangle_fast as Q
from lib import character,collide
from lib.gnm_io import load_gnm_asset
from export_gnm import _load_gnm

ITERATIONS=64  # ours, numerical geometric probe only

def material_freedom(layer,original,bind,joints,rotations,source):
    """Harmonic residual in fixed material topology relative to one
    actual rigid upper arm transform. No skin source surface is consulted
    after computing the normal legacy LBS reference. Positional boundary
    values and five material-path rows remain exactly original.
    """
    t={**layer,"rest":layer["positions"],"final":original,"positions_by_id":{int(v):i for i,v in enumerate(layer["sources"])}}
    selection,progress,tracks,Er,free=M.material_selection(source,t)
    T=layer["indices"].reshape(-1,3).astype(int);E=M.edges(T);rest=layer["positions"].astype(float)
    arm=source["manifest"]["jointNames"].index("right_arm")
    # One bone transform, exact rigid rotation of the existing pattern;
    # the body and all original weight rows remain byte-identical.
    rigid=(rest-bind[arm].astype(float))@rotations[arm].astype(float).T+joints[arm].astype(float)
    residual=original.astype(float)-rigid
    ids=np.flatnonzero(free);assert len(ids)>0
    L=M.lengths(rest,E);assert (L>0).all()
    # Inverse neutral material edge length, positive graph conductance.
    # Not spatial-nearest and not calibrated fabric energy/stiffness.
    a=np.concatenate([E[:,0],E[:,1]]);b=np.concatenate([E[:,1],E[:,0]])
    ww=np.concatenate([1./L,1./L]);degree=np.bincount(a,weights=ww,minlength=len(rest));assert np.all(degree[ids]>0)
    old=residual.copy();res=old.copy()
    # Fixed 64 Jacobi iterations, same reference for each iteration.
    def update(x):
        acc=np.zeros_like(x);np.add.at(acc,a,ww[:,None]*x[b]);step=x.copy();step[ids]=acc[ids]/degree[ids,None]
        return step
    for _ in range(ITERATIONS):res=update(res)
    still_update=update(res)
    score=lambda V:float(np.sum(np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1)**2/L))
    new=original.copy();new[ids]=(rigid[ids]+res[ids]).astype(np.float32)
    assert np.array_equal(new[~free],original[~free])
    assert all(np.array_equal(new[ii],original[ii]) for ii in tracks.values())
    return new,dict(free=free,track_ids=tracks,eligible=selection,progress=progress,edges=Er,
          material_residual_dirichlet_old=score(old),material_residual_dirichlet_new=score(res),
          remaining_jacobi_update_max_mm=float(np.linalg.norm(still_update-res,axis=1).max()*1000),
          max_preprojection_change_mm=float(np.linalg.norm(new.astype(float)-original.astype(float),axis=1).max()*1000))

def candidate_evaluate(source,D,ep,scene,state):
    old_skin=character.skin_layer;record={}
    def skin(layer,bind,joints,rotations):
        x=old_skin(layer,bind,joints,rotations)
        if layer["name"]!="top":return x
        y,data=material_freedom(layer,x,bind,joints,rotations,source)
        record.update(data);record["old_raw"]=x.copy();record["new_raw"]=y.copy()
        return y
    with patch.object(character,"skin_layer",skin):
        ev=M.evaluate(source,D,ep,scene,state,True)
    return ev,record

def compare_scope(old,new):
    keys=lambda rr,field:{k for k,v in rr.items() if (v["contact"]=="strict_interior_cross" if field=="cross" else v["clearance"]==field)}
    result={}
    for metric in ("cross","deficit","threshold_band","unresolved_contact"):
        a,b=keys(old,metric),keys(new,metric)
        result[metric]=dict(old=len(a),new=len(b),introduced=len(b-a),removed=len(a-b))
    return result

def inspect(source,D,ep,scene,state,draw=False):
    lower=M.evaluate(source,D,ep,scene,state,False)
    old=M.evaluate(source,D,ep,scene,state,True)
    ev,record=candidate_evaluate(source,D,ep,scene,state)
    a,t,z=M.top(lower),M.top(old),M.top(ev)
    for k in ("positions","sources","indices","skin_index","skin_weight"):assert np.array_equal(a[k],t[k]) and np.array_equal(t[k],z[k])
    for k in ("body","joints","rotations","rest"):
        assert np.array_equal(ev[k],old[k]),k
    for aa,bb in zip(old["layers"],ev["layers"]):
        if aa["name"]!="top":
            for k in ("positions","indices","posed","skin_index","skin_weight"):assert np.array_equal(aa[k],bb[k]),(aa["name"],k)
    X,Y=t["posed"],z["posed"];R=t["positions"];T=t["indices"].reshape(-1,3).astype(int);E=M.edges(T)
    free=record["free"];A=free[T].any(1);ae=free[E].any(1)
    # All actually affected faces: the intentionally fixed-path rows
    # were not changed in the skin stage; preserve this in final too.
    assert np.array_equal(X[~free],Y[~free])
    wide_mask=np.zeros(len(X),bool);wide_mask[record["eligible"][record["progress"]<=M.SCOPE]]=True
    wide=np.flatnonzero(wide_mask[T].any(1));assert np.isin(np.flatnonzero(A),wide).all()
    Er=record["edges"]
    metrics={k:record[k] for k in ("material_residual_dirichlet_old","material_residual_dirichlet_new","remaining_jacobi_update_max_mm","max_preprojection_change_mm")}
    metrics.update(free_rows=int(free.sum()),affected_faces=int(A.sum()),whole_proximal_incident_faces=len(wide),unchanged_material_topology=True,
        unchanged_body_bones_and_other_garments=True,unchanged_exterior_final=True,
        material_hash=hashlib.sha256(R.astype("<f4").tobytes()).hexdigest(),iterations_ours=ITERATIONS,
        old_final_hash=hashlib.sha256(X.astype("<f4").tobytes()).hexdigest(),candidate_final_hash=hashlib.sha256(Y.astype("<f4").tobytes()).hexdigest(),
        final_displacement_max_mm=float(np.linalg.norm(Y.astype(float)-X.astype(float),axis=1).max()*1000),
        legacy_old=M.assert_gate(old),legacy_candidate=M.assert_gate(ev),
        all_arm_edges={k:M.ratios(p,R,Er) for k,p in (("lower",a["posed"]),("old_skin",record["old_raw"]),("candidate_skin",record["new_raw"]),("old_final",X),("candidate_final",Y))},
        incident_edge_old=M.ratios(X,R,E[ae]),incident_edge_candidate=M.ratios(Y,R,E[ae]),
        incident_area_old=M.area_ratios(X,R,T[A]),incident_area_candidate=M.area_ratios(Y,R,T[A]),
        opposed_normal_count=int((np.einsum("ij,ij->i",M.normals(X,T[A]),M.normals(Y,T[A]))<=0).sum()),
        track_mm={k:[M.track_mm(v[ii]) for v in (R,a["posed"],X,Y)] for k,ii in record["track_ids"].items()},
        all_tracks_final_byte_exact=all(np.array_equal(X[ii],Y[ii]) for ii in record["track_ids"].values()))
    names=source["manifest"]["jointNames"];metrics["width_mm"]={}
    for k,p,pose in (("lower",a["posed"],lower),("old",X,old),("candidate",Y,ev)):
        chain=M.arm_chain(pose["joints"],names,"right")
        metrics["width_mm"][k]={str(f):M.widths_mm(p[record["eligible"][np.abs(record["progress"]-f)<=M.SECTION_HALF_WIDTH]],chain,f) for f in M.SECTION_TARGETS}
    print(json.dumps({"phase":"material","results":metrics},allow_nan=False),flush=True)
    body=old["body"];skin=source["parts"]["skin"].reshape(-1,3).astype(int)
    u,um=Q.audit(X,T,body,skin,F.BODY_CLEARANCE,selected=wide)
    v,vm=Q.audit(Y,T,body,skin,F.BODY_CLEARANCE,selected=wide)
    metrics["wide_body_finite"]={"old":um,"candidate":vm,"delta":compare_scope(u,v)}
    # Independent previous finite pair probe (strict and 8mm misses),
    # exactly same selected faces. No fast output alone determines rejection.
    wide_faces=np.isin(np.arange(len(T)),wide)
    previous=M.pairs(Y,T,body,skin,wide_faces,F.BODY_CLEARANCE)
    new_strict={k for k,val in v.items() if val["contact"]=="strict_interior_cross"}
    new_def={k for k,val in v.items() if val["clearance"]=="deficit"}
    metrics["independent_candidate_body"]={"strict_count":len(previous["hits"]),"deficit_count":len(previous["short"]),
           "strict_symmetric_difference":len(previous["hits"]^new_strict),"deficit_symmetric_difference":len(previous["short"]^new_def)}
    # Existing all-affected strict nonadjacent self probe, explicitly
    # no claim of adjacent/coplanar/swept contact certification.
    w=M.pairs(X,T,X,T,A,0.,True);wp=M.pairs(Y,T,Y,T,A,0.,True)
    metrics["affected_nonadjacent_self"]=M.contact_compare(w,wp)
    metrics["other_layer6_finite"]={}
    for l in old["layers"]:
        if l["name"]=="top":continue
        L=l["indices"].reshape(-1,3).astype(int);P=l["posed"]
        g,gm=Q.audit(X,T,P,L,F.LAYER_CLEARANCE,selected=wide)
        h,hm=Q.audit(Y,T,P,L,F.LAYER_CLEARANCE,selected=wide)
        metrics["other_layer6_finite"][l["name"]]={"old":gm,"candidate":hm,"delta":compare_scope(g,h)}
    metrics["decision"]="HOLD"
    print(json.dumps({"phase":"finite_result","results":metrics},allow_nan=False),flush=True)
    if draw:
        from test_gnm_visual_diagnostic import _meshes,_project
        from PIL import Image
        from io import BytesIO
        # Identical actual full meshes, same scale, same old diagnostic
        # camera/light. Raised wrist may extend beyond aperture on tall
        # body; measured cuff still fixed. Crop upper sleeve and torso only
        # from the original fixed aperture, not adaptively to each candidate.
        panels=[]
        for e in (old,ev):
            views=[_project(_meshes(e),yaw,width=480,height=560)[:340,:,:] for yaw in (0.,-45.)]
            panels.append(np.concatenate(views,axis=1))
        buffer=BytesIO();Image.fromarray(np.concatenate(panels,axis=0),"RGB").save(buffer,format="JPEG",quality=86,optimize=True)
        jpg=buffer.getvalue()
        print(json.dumps({"phase":"visual","height":680,"width":960,"sha256":hashlib.sha256(jpg).hexdigest(),"jpeg_base64":base64.b64encode(jpg).decode()}),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    old=load_gnm_asset(a.asset_dir);model=_load_gnm(a.weights)
    source,_,_=H.prepare_poisson_candidate(model,old);D,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]=="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    inspect(source,D,ep,scene,profiles["athletic"],a.draw)
if __name__=="__main__":main()
