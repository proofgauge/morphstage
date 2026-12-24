"""One-pose, one-patch feasibility trial: actual Greek chiton right knee.
Research-only. No runtime changes, force tuning, asset writes, or new
cloth properties. SciPy is used only if already installed for the local
numerical optimizer; no project dependency.
"""
from __future__ import annotations
from pathlib import Path
import argparse, heapq, json, sys, time
from unittest.mock import patch
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_knee_hem as m
d=m.d

EPS_LOG=1e-5
CLEARANCE=.008
LAYER_GAP=.006

def get_actual(asset):
    scene=m.make_scene("athletic",asset,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    winds,plants={},{}
    # This is the exact ordered condition in ea376, not a fresh seek.
    for i in range(3):
        with patch.object(d.character,"get_asset",lambda:asset),patch.object(d.character,"_WIND_STATE",winds),patch.object(d.plant,"_STATE",plants):
            e=d.character.evaluate_character(scene,i/24)
        print(json.dumps({"actual_ordered_frame":i}),flush=True)
    return e

def affected_patch(v,tri,knee):
    _,near,cross,_=m.contact_pairs(knee,v[tri],True,CLEARANCE)
    assert len(cross)==63,"Wrong input pose/pack or pre-existing physical result changed"
    faces=np.array(sorted({j for i,j in near+cross}),int)
    core=np.unique(tri[faces])
    # One ring around all genuinely contacting material triangles. Lock
    # every other row and every existing body/garment surface.
    active=np.unique(tri[np.isin(tri,core).any(1)])
    local=np.isin(tri,active).any(1)
    return active,local,faces,near,cross

def path_upper_bound(n,start,active,edge,upper,v):
    # Necessary geometric bound: with fixed exterior vertices, the projected
    # reach of the support half-space through ANY allowed-edge path is bounded
    # by the sum of its maximum edge lengths plus fixed endpoint projection.
    # This is a certificate only for this patch and chosen separator, not all
    # imaginable fabric layouts. Values here are in millimetres.
    adj=[[] for _ in v]
    for (i,j),lim in zip(edge,upper,strict=True):
        adj[i].append((int(j),float(lim)));adj[j].append((int(i),float(lim)))
    dist={int(start):0.};pending=[(0.,int(start))];best=np.inf;winner=None;parent={int(start):None}
    while pending:
        step,i=heapq.heappop(pending)
        if step!=dist[i]:continue
        if i not in active:
            potential=float(v[i]@n)+step
            if potential<best:best=potential;winner=i
            continue
        for j,w in adj[i]:
            nd=step+w
            if nd<dist.get(j,np.inf):
                dist[j]=nd;parent[j]=i;heapq.heappush(pending,(nd,j))
    chain=[];at=winner
    while at is not None:chain.append(at);at=parent[at]
    assert winner is not None
    return best,dict(fixed_row=winner,path_rows=list(reversed(chain)),allowed_path_upper_mm=dist[winner],fixed_projection_mm=float(v[winner]@n))

def solve(e,asset):
    from scipy.optimize import minimize, LinearConstraint, NonlinearConstraint
    layer=m.extract_layer(e,"chiton_lower")
    rest=np.asarray(layer["positions"],float);old=np.asarray(layer["posed"],float)
    tri=np.asarray(layer["indices"],int).reshape(-1,3)
    body=np.asarray(e["body"],float);skin=np.asarray(asset["parts"]["skin"],int).reshape(-1,3)
    ktri,_,_=m.knee_material(asset)["right"]
    knee=body[ktri]
    active,affected,targets,near,cross=affected_patch(old,tri,knee)
    fitfaces=tri[affected]
    all_edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    emask=np.isin(all_edges,active).any(1);edges=all_edges[emask]
    r=rest*1000;v=old*1000;knee_mm=knee*1000
    N=len(active);row=np.full(len(old),-1,int);row[active]=np.arange(N)
    geom=d.recompute_normals(e["body"],asset["indices"]).astype(float)
    geom_norm=np.cross(knee[:,1]-knee[:,0],knee[:,2]-knee[:,0]);area=np.linalg.norm(geom_norm,axis=1)
    normal=geom_norm/np.maximum(area[:,None],1e-15)
    # A triangle-facing support plane for every actual near-contact cloth
    # face. All 3 vertices must satisfy the same half-space, hence the
    # ENTIRE cloth face is separated by 8 mm from the original witnessed
    # body faces. Whole-surface exact verification still follows.
    A=[];B=[];witnesses=[];path=[]
    edge_lengths=lambda z:np.linalg.norm(z[edges[:,0]]-z[edges[:,1]],axis=1)
    L=edge_lengths(r);L0=edge_lengths(v);log0=np.log(L0/L)
    bound=np.abs(log0)+EPS_LOG
    for fi in targets:
        touched=np.array(sorted({i for i,j in near+cross if j==fi}),int)
        assert len(touched)
        normals=normal[touched]
        # Existing exact oriented-face sign criterion. A damaged/ambiguous
        # oriented patch is not silently converted to an arbitrary push.
        good=np.einsum("ij,ij->i",normals,geom[ktri[touched]].mean(1))>0
        direction=np.sum(geom_norm[touched],axis=0)
        if not np.all(good) or np.linalg.norm(direction)<1e-12:
            raise RuntimeError("NO-GO: ambiguous orientation on real touching knee triangles")
        n=direction/np.linalg.norm(direction)
        support=float((knee_mm[touched]@n).max())+CLEARANCE*1000
        for vertex in tri[fi]:
            a=np.zeros(3*N+1);idx=row[vertex]
            assert idx>=0
            a[3*idx:3*idx+3]=n;a[-1]=1
            b=support-v[vertex]@n
            A.append(a);B.append(b)
            upper,certificate=path_upper_bound(n,int(vertex),set(active),edges,L*np.exp(bound),v)
            path.append(dict(face=int(fi),vertex=int(vertex),path_upper_projection_mm=float(upper),
                             impossible_margin_mm=float(support-upper),required_reach_from_fixed_mm=float(support-certificate["fixed_projection_mm"]),
                             allowed_path_upper_mm=certificate["allowed_path_upper_mm"],fixed_row=certificate["fixed_row"],path_rows=certificate["path_rows"]))
        witnesses.append(dict(cloth_face=int(fi),body_triangle_count=len(touched),
                              minimum_original_signed_support_margin_mm=float((v[tri[fi]]@n-support+8).min())))
    A=np.asarray(A);B=np.asarray(B)
    def points(z):
        q=v.copy();q[active]+=z[:-1].reshape(N,3)
        return q
    def edge_log(z):
        return np.log(np.maximum(edge_lengths(points(z)),1e-12)/L)
    rarea=np.linalg.norm(np.cross(r[fitfaces[:,1]]-r[fitfaces[:,0]],r[fitfaces[:,2]]-r[fitfaces[:,0]]),axis=1)
    def area_log(z):
        q=points(z)
        area=np.linalg.norm(np.cross(q[fitfaces[:,1]]-q[fitfaces[:,0]],q[fitfaces[:,2]]-q[fitfaces[:,0]]),axis=1)
        return np.log(np.maximum(area,1e-18)/rarea)
    z=np.zeros(3*N+1);z[-1]=max(0,float(B.max()))+.001
    al0=area_log(z);abound=np.abs(al0)+EPS_LOG
    # One deterministic phase-I solve: edge/area log strain stay hard
    # constraints; minimize maximum unmet support distance. Initial state
    # is feasible with explicit slack, so nonzero optimum is visible.
    # No cloth stiffness coefficient is fabricated.
    def objective(z):return float(z[-1]+1e-9*np.dot(z[:-1],z[:-1]))
    def grad(z):
        g=2e-9*z.copy();g[-1]=1.;return g
    cons=[LinearConstraint(A,B,np.inf),NonlinearConstraint(edge_log,-bound,bound),
          NonlinearConstraint(area_log,-abound,abound)]
    start=time.monotonic()
    result=minimize(objective,z,jac=grad,constraints=cons,
                    bounds=[(None,None)]*(3*N)+[(0,None)],method="SLSQP",
                    options={"maxiter":220,"ftol":1e-9,"disp":False})
    fit=points(result.x)/1000
    # Respect exact old float32 unaffected rows in the real engine.
    fit=fit.astype(layer["posed"].dtype)
    e_log=edge_log(result.x);a_log=area_log(result.x)
    info=dict(active_material_rows=N,protected_material_rows=len(old)-N,target_cloth_faces=len(targets),
              all_changed_face_envelope=int(affected.sum()),incident_edges=len(edges),contact_constraints=len(A),
              existing_right_knee_crossings=len(cross),existing_right_knee_deficits=len(near),
              initial_slack_mm=z[-1],remaining_slack_mm=float(result.x[-1]),
              max_unmet_support_mm=float(np.maximum(0,B-A[:,:-1]@result.x[:-1]).max()),
              numerical_success=bool(result.success),optimizer_message=str(result.message),iterations=int(result.nit),
              solve_seconds=time.monotonic()-start,maximum_vertex_displacement_mm=float(np.linalg.norm(fit-old,axis=1).max()*1000),
              edge_log_excess=float(np.maximum(0,np.abs(e_log)-bound).max()),
              area_log_excess=float(np.maximum(0,np.abs(a_log)-abound).max()),
              local_old_max_edge_ratio=float((L0/L).max()),local_new_max_edge_ratio=float(np.exp(e_log).max()),
              local_old_abs_log_p95=float(np.quantile(abs(log0),.95)),local_new_abs_log_p95=float(np.quantile(abs(e_log),.95)),
              local_old_abs_log_max=float(abs(log0).max()),local_new_abs_log_max=float(abs(e_log).max()),
              local_old_area_log_max=float(abs(al0).max()),local_new_area_log_max=float(abs(a_log).max()),
              path_certificate_max_margin_mm=max(w["impossible_margin_mm"] for w in path),
              path_bound_witness_count=sum(w["impossible_margin_mm"]>0.01 for w in path),
              strongest_path_proof=max(path,key=lambda q:q["impossible_margin_mm"]),
              support_witnesses=witnesses)
    print(json.dumps({"phase_I":info},allow_nan=False),flush=True)
    check(e,layer,old,fit,tri,knee,body,skin,affected,targets,active,info)
    return info

def measure_pairs(A,B,clear,min_query=False):
    g,near,cross,p=m.contact_pairs(A,B,min_query,clear)
    return g,set(near),set(cross),p

def check(e,layer,old,new,tri,knee,body,skin,affected,targets,active,info):
    assert np.array_equal(new[~np.isin(np.arange(len(old)),active)],layer["posed"][~np.isin(np.arange(len(old)),active)])
    # Real exact distances on all affected triangles vs full body and all
    # garment layers, not just the constraints sampled in optimization.
    new=np.asarray(new,np.float64)
    target_before=measure_pairs(old[tri[targets]],knee,CLEARANCE,True)
    target_after=measure_pairs(new[tri[targets]],knee,CLEARANCE,True)
    all_knee_before=measure_pairs(old[tri],knee,CLEARANCE,True)
    all_knee_after=measure_pairs(new[tri],knee,CLEARANCE,True)
    def audit(other,clear):
        before=measure_pairs(old[tri[affected]],other,clear)
        after=measure_pairs(new[tri[affected]],other,clear)
        return dict(old_deficits=len(before[1]),new_deficits=len(after[1]),introduced_deficits=len(after[1]-before[1]),
                    old_cross=len(before[2]),new_cross=len(after[2]),introduced_cross=len(after[2]-before[2]),
                    reviewed_pairs_old=before[3],reviewed_pairs_new=after[3])
    body_report=audit(body[skin],CLEARANCE)
    layers={o["name"]:audit(o["posed"][o["indices"].reshape(-1,3)],LAYER_GAP) for o in e["layers"] if o["name"]!=layer["name"]}
    allf=np.ones(len(tri),bool)
    old_self=set(d.strict_crossing_pairs(old,tri,affected,allf));new_self=set(d.strict_crossing_pairs(new,tri,affected,allf))
    n=lambda x:np.cross(x[tri[:,1]]-x[tri[:,0]],x[tri[:,2]]-x[tri[:,0]])
    reverse=int((np.einsum("ij,ij->i",n(old),n(new))[affected]<=0).sum())
    es=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    rest=np.asarray(layer["positions"],float)
    lens=lambda p:np.linalg.norm(p[es[:,1]]-p[es[:,0]],axis=1)
    la=np.abs(np.log(lens(old)/lens(rest)));lb=np.abs(np.log(lens(new)/lens(rest)))
    seg=d.wardrobe.CHITON_LOWER_SPEC["segments"];hem=np.arange(len(old)-seg,len(old))
    per=lambda p:float(np.linalg.norm(p[hem]-np.roll(p[hem],-1,axis=0),axis=1).sum()*1000)
    meridian=lambda p:np.linalg.norm(np.diff(p.reshape(-1,seg,3),axis=0),axis=2).sum(0)
    length0=meridian(old);length1=meridian(new);length_r=meridian(rest)
    ma=np.abs(np.log(length0/length_r));mb=np.abs(np.log(length1/length_r))
    area_r=np.linalg.norm(n(rest),axis=1);area0=np.linalg.norm(n(old),axis=1);area1=np.linalg.norm(n(new),axis=1)
    a0=np.abs(np.log(area0/area_r));a1=np.abs(np.log(area1/area_r))
    b0,s0=d.samples(old,tri,affected);b1,s1=d.samples(new,tri,affected)
    point_gap=d.clearance(b0,b1,body,skin,d.recompute_normals(e["body"],e["asset"]["indices"]),CLEARANCE)
    result=dict(target_min_before_mm=target_before[0]*1000,target_min_after_mm=target_after[0]*1000,
                target_deficits_before=len(target_before[1]),target_deficits_after=len(target_after[1]),
                target_cross_before=len(target_before[2]),target_cross_after=len(target_after[2]),
                target_new_deficits=len(target_after[1]-target_before[1]),target_new_cross=len(target_after[2]-target_before[2]),
                full_right_knee_clearance_before_mm=all_knee_before[0]*1000,full_right_knee_clearance_after_mm=all_knee_after[0]*1000,
                full_right_knee_deficits_before=len(all_knee_before[1]),full_right_knee_deficits_after=len(all_knee_after[1]),
                full_right_knee_cross_before=len(all_knee_before[2]),full_right_knee_cross_after=len(all_knee_after[2]),
                global_body_on_affected_faces=body_report,other_layers=layers,signed_body_sample_gate=point_gap,
                strict_self_before=len(old_self),strict_self_after=len(new_self),introduced_self=len(new_self-old_self),
                reversed=reverse,max_original_rest_edge_ratio=float((lens(old)/lens(rest)).max()),
                max_candidate_rest_edge_ratio=float((lens(new)/lens(rest)).max()),
                global_strain_p95_old=float(np.quantile(la,.95)),global_strain_p95_new=float(np.quantile(lb,.95)),
                global_strain_max_old=float(la.max()),global_strain_max_new=float(lb.max()),
                hem_perimeter_before_mm=per(old),hem_perimeter_after_mm=per(new),
                max_rest_edge_log_increase=float(np.max(lb-la)),max_triangle_area_log_increase=float(np.max(a1-a0)),
                max_meridian_absolute_length_change_mm=float(np.abs(length1-length0).max()*1000),
                max_meridian_rest_log_increase=float(np.max(mb-ma)))
    print(json.dumps({"exact_pair_check":result},allow_nan=False),flush=True)
    # Existing aggregate no-regression gates plus stronger individual
    # material edge/area checks remain hard; no invented 8% softening.
    passes=(not target_after[1] and not target_after[2] and info["max_unmet_support_mm"]<=.01
            and info["edge_log_excess"]<=1e-7 and info["area_log_excess"]<=1e-7
            and not body_report["introduced_cross"] and not body_report["introduced_deficits"]
            and not any(o["introduced_cross"] or o["introduced_deficits"] for o in layers.values())
            and not (new_self-old_self) and not reverse
            and not any(point_gap[k] for k in ("introduced_inside","introduced_deficit","missing"))
            and np.quantile(lb,.95)<=np.quantile(la,.95)+EPS_LOG and lb.max()<=la.max()+EPS_LOG
            and np.max(lb-la)<=EPS_LOG and np.max(a1-a0)<=EPS_LOG and np.max(mb-ma)<=EPS_LOG
            and not all_knee_after[1] and not all_knee_after[2] and abs(per(new)-per(old))<=.005*per(old))
    if not passes:raise SystemExit("HOLD: fixed-material contact feasibility not demonstrated")
    print("LOCAL PREFLIGHT ONLY; no dynamics or production adoption",flush=True)

def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    asset=d.load_gnm_asset()
    if not asset["joint_morphs"]:raise SystemExit("Verified morph-aware pack required")
    m.use_diagnostic_acceleration()
    e=get_actual(asset)
    solve(e,asset)

if __name__=="__main__":main()
