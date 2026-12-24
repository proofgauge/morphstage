"""Bounded one-vertex necessary-condition diagnostic, not a cloth solve.

Select a newly crossed & reversed face of the already rejected first-average
study. Freeze its old fixed-reference one-ring boundary. Inspect exact
finite body triangle distances, old material edge/area budgets, and face
orientation. An empty local model proves no global cloth impossibility.
No shape is modified; no collision response or rendering is proposed.
"""
from pathlib import Path
import argparse,json,sys,math,itertools
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
import diagnose_chiton_collision_instability as I
import probe_chiton_fixed_slot_projection as P
from diagnose_sport_continuous_hem import _point_triangle2,_segments2
m=I.m;q=I.q;d=I.d;c=I.c
EPS=1e-5
BODY=.008
def edges(T):
    return np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1),axis=0)
def normals(X,T):
    return np.cross(X[T[:,1]].astype(float)-X[T[:,0]].astype(float),X[T[:,2]].astype(float)-X[T[:,0]].astype(float))
def interior_segment_hits(a,b,Q):
    a,b=np.broadcast_to(a,Q[:,0].shape),np.broadcast_to(b,Q[:,0].shape)
    t1=Q[:,1]-Q[:,0];t2=Q[:,2]-Q[:,0];v=b-a
    dot=lambda x,y:np.einsum("ij,ij->i",x,y)
    p=np.cross(v,t2);det=dot(t1,p);ok=abs(det)>1e-12
    inv=np.divide(1.,det,out=np.zeros_like(det),where=ok)
    s=a-Q[:,0];u=dot(s,p)*inv;w=np.cross(s,t1);vv=dot(v,w)*inv;tt=dot(t2,w)*inv
    eps=1e-6
    return ok&(u>eps)&(vv>eps)&(u+vv<1-eps)&(tt>eps)&(tt<1-eps)
def segment_gaps(a,b,Q):
    # A segment wholly belongs to each incident cloth triangle,
    # independently of the third free vertex.
    Q=np.asarray(Q,float);a=np.broadcast_to(a,Q[:,0].shape);b=np.broadcast_to(b,Q[:,0].shape)
    vals=[_point_triangle2(a,Q),_point_triangle2(b,Q)]
    vals += [_segments2(a,b,Q[:,k],Q[:,(k+1)%3]) for k in range(3)]
    result=np.sqrt(np.maximum(0.,np.minimum.reduce(vals)))
    hit=interior_segment_hits(a,b,Q);result[hit]=0.
    return result,hit
def crossing_witness(a,b,tri):
    # Independent plane-line + least-squares barycentric witness for
    # each strictly intersected finite face. Remains coordinate-free
    # in published evidence.
    a,b,tri=np.asarray(a,float),np.asarray(b,float),np.asarray(tri,float)
    e=tri[1:]-tri[0];n=np.cross(e[0],e[1]);den=float(n@(b-a))
    t=float(n@(tri[0]-a)/den);p=a+t*(b-a)
    uv=np.linalg.lstsq(e.T,p-tri[0],rcond=None)[0];v=np.array([1.-uv.sum(),*uv])
    residual=float(np.linalg.norm(tri[0]+uv@e-p))
    assert min(v)>1e-6 and 1e-6<t<1-1e-6 and residual<1e-10
    return dict(segment_fraction=t,minimum_barycentric=float(v.min()),residual_mm=residual*1000)

def boundary_checks(X,segments,obstacles,clear):
    lo,hi=obstacles.min(1),obstacles.max(1);result=[]
    for i,j in segments:
        a,b=X[[i,j]].astype(float)
        p=np.flatnonzero((lo<=np.maximum(a,b)+clear+1e-9).all(1)&(hi>=np.minimum(a,b)-clear-1e-9).all(1))
        if not len(p):
            result.append(dict(edge=[int(i),int(j)],near_pairs=0,below=len(p),strict_crossings=0,min_if_near_mm=clear*1000,body_face=None));continue
        g,hit=segment_gaps(a,b,obstacles[p]);idx=int(np.argmin(g))
        assert np.array_equal(hit,m._segment_hits(a,b,obstacles[p].astype(float)))
        proof=[dict(body_face=int(face),**crossing_witness(a,b,obstacles[face])) for face in p[hit]]
        result.append(dict(edge=[int(i),int(j)],near_pairs=len(p),below=int((g<clear-EPS).sum()),
                           strict_crossings=int(hit.sum()),strict_crossing_witnesses=proof,min_if_near_mm=float(min(clear,g[idx])*1000),body_face=int(p[idx]) if g[idx]<clear else None))
    return result

def allowance(base,rest,affected):
    ratio=np.abs(np.log(base/rest))
    limit=float(ratio.max()+EPS);p95=float(np.quantile(ratio,.95)+EPS)
    needed=max(0,int(math.floor((len(ratio)-1)*.95))+1-int((ratio[~affected]<=p95).sum()))
    lo=rest[affected]*math.exp(-limit);hi=rest[affected]*math.exp(limit)
    p_lo=rest[affected]*math.exp(-p95);p_hi=rest[affected]*math.exp(p95)
    return dict(limit=limit,p95=p95,baseline_max=float(ratio.max()),baseline_p95=float(np.quantile(ratio,.95)),
                need=needed,lo=lo,hi=hi,p_lo=p_lo,p_hi=p_hi)

def chart(X,R,T,center):
    X=np.asarray(X,float);R=np.asarray(R,float)
    E=edges(T);affected_e=np.any(E==center,1);affected_f=np.any(T==center,1)
    faces=T[affected_f];face_ids=np.flatnonzero(affected_f)
    pairs=E[affected_e];neighbors=np.array([j if int(i)==center else i for i,j in pairs],np.int32)
    boundary=np.array([f[f!=center] for f in faces],np.int32)
    boundary=np.unique(np.sort(boundary,axis=1),axis=0)
    lengths=lambda A:np.linalg.norm(A[E[:,1]]-A[E[:,0]],axis=1)
    ar=lambda A:np.linalg.norm(normals(A,T),axis=1)
    budget=allowance(lengths(X),lengths(R),affected_e);areas=allowance(ar(X),ar(R),affected_f)
    oldN=normals(X,faces);assert np.all(np.linalg.norm(oldN,axis=1)>1e-12)
    unit=oldN/np.linalg.norm(oldN,axis=1)[:,None]
    # Relative orientation of each one-free-vertex face is affine in x.
    # Relax strict positive orientation to >=0 for interval necessity.
    def n_at(v):
        Z=X.copy();Z[center]=v;return normals(Z,faces)
    offset=n_at(np.zeros(3));coeff=np.stack([n_at(e)-offset for e in np.eye(3)],axis=2)
    or0=np.einsum("ij,ij->i",unit,offset);orC=np.einsum("ij,ijk->ik",unit,coeff)
    # Double-area vector varies with free vertex by base-edge length times
    # the displacement; triangle area bounds are a necessary relaxation.
    e0=np.array([np.linalg.norm(X[z[0]]-X[z[1]]) for z in (f[f!=center] for f in faces)])
    edges_old=lengths(X)[affected_e]
    data=dict(center=center,X=X,R=R,T=T,face_ids=face_ids,faces=faces,neighbors=neighbors,boundary=boundary,
              material=budget,areas=areas,offset=offset,coeff=coeff,or0=or0,orC=orC,e0=e0,
              old_edge_lengths=edges_old,old_area=ar(X)[affected_f])
    # Axis-aligned conservative box enclosing the intersection of all
    # admissible edge balls from the actually fixed neighboring vertices.
    data["lo"]=np.max(X[neighbors]-budget["hi"][:,None],axis=0)
    data["hi"]=np.min(X[neighbors]+budget["hi"][:,None],axis=0)
    return data
def fits_interval(lo,hi,v):
    # overlap of possible length/area interval with allowable interval
    return (lo<=v["hi"]+1e-12)&(hi>=v["lo"]-1e-12)
def p95_possible(lo,hi,v):
    return int(((lo<=v["p_hi"]+1e-12)&(hi>=v["p_lo"]-1e-12)).sum())>=v["need"]
def box_reject(G,lo,hi,pairs,body,clear):
    if np.any(lo>hi):return "edge_ball_box"
    ctr=.5*(lo+hi);half=.5*(hi-lo);rho=float(np.linalg.norm(half))
    fixed=G["X"][G["neighbors"]]
    dl=np.linalg.norm(np.maximum(0,np.maximum(lo-fixed,fixed-hi)),axis=1)
    dh=np.linalg.norm(np.maximum(abs(lo-fixed),abs(hi-fixed)),axis=1)
    if not fits_interval(dl,dh,G["material"]).all():return "edge_max"
    if not p95_possible(dl,dh,G["material"]):return "edge_p95_necessary"
    omax=G["or0"]+G["orC"]@ctr+abs(G["orC"])@half
    if np.any(omax< -1e-12):return "face_orientation"
    nv=G["offset"]+np.einsum("ijk,k->ij",G["coeff"],ctr)
    area=np.linalg.norm(nv,axis=1);al=np.maximum(0,area-G["e0"]*rho);ah=area+G["e0"]*rho
    if not fits_interval(al,ah,G["areas"]).all():return "area_max"
    if not p95_possible(al,ah,G["areas"]):return "area_p95_necessary"
    # Finite distance between a closed triangle and a fixed obstacle is
    # 1-Lipschitz in the sole moving vertex under barycentric transport.
    # A distance + box radius strictly below existing clearance excludes
    # the whole box. No normal/support-plane extrapolation.
    if pairs and rho<clear:
        Z=G["X"].copy();Z[G["center"]]=ctr
        for i,j in pairs:
            g,_,_,_=m.contact_pairs(Z[G["T"][i]][None],body[j][None],False,clear)
            if g+rho<clear-EPS:return "finite_triangle_clearance"
    return None
def bounded_boxes(G,pairs,body,clear,max_boxes=2048):
    stack=[(G["lo"],G["hi"])];reason={};checked=0;leaves=0;max_unresolved_diameter=0.
    while stack and checked<max_boxes:
        lo,hi=stack.pop();checked+=1;k=box_reject(G,lo,hi,pairs,body,clear)
        if k:
            reason[k]=reason.get(k,0)+1;continue
        span=hi-lo;axis=int(np.argmax(span))
        if span[axis]<=.001:
            leaves+=1;max_unresolved_diameter=max(max_unresolved_diameter,float(np.linalg.norm(span))*1000)
            continue
        cut=.5*(lo[axis]+hi[axis]);a=hi.copy();a[axis]=cut;b=lo.copy();b[axis]=cut
        stack.append((b,hi));stack.append((lo,a))
    return dict(checked=checked,rejected_by=reason,unresolved_small=leaves,unresolved_pending=len(stack),
                max_unresolved_small_diameter_mm=max_unresolved_diameter,necessary_relaxation_exhausted=bool(not stack and not leaves),
                exact_finite_pair_subset_count=len(pairs))
def oracles():
    # Positive actual finite-triangle control. Same material/rest,
    # orientation and clearance. Old x is a known admissible witness.
    T=np.array([[0,1,2]],np.int32);X=np.array([[0.,0,.025],[.1,0,.025],[0,.1,.025]])
    body=np.array([[[-.1,-.1,0],[.3,-.1,0],[-.1,.3,0]]])
    G=chart(X,X,T,0);g=boundary_checks(X,G["boundary"],body,BODY)
    assert all(x["below"]==0 for x in g)
    assert box_reject(G,X[0],X[0],[(0,0)],body,BODY) is None
    gap,_,h,_=m.contact_pairs(X[T],body,True,BODY)
    assert abs(gap-.025)<1e-9 and not h
    # Negative fixed edge penetrates a finite obstacle. No position of
    # the third vertex can remove this segment; not a normal halfspace.
    XX=np.array([[0.,0,.025],[.03,.03,-.02],[.03,.03,.02]])
    b=boundary_checks(XX,np.array([[1,2]]),body,BODY)[0]
    assert b["strict_crossings"]==1 and b["min_if_near_mm"]==0
    # Negative independent reversed face: same edge lengths, but the
    # mirror free vertex is on the wrong halfspace of the fixed edge.
    flipped=np.array([.1,.1,.025])
    assert box_reject(G,flipped,flipped,[],body,BODY)=="face_orientation"
    # Closed point box where original rest and edge budgets agree but
    # a triangle sits within clearance of a finite obstacle.
    close_body=body.copy();close_body[:,:,2]=.021
    assert box_reject(G,X[0],X[0],[(0,0)],close_body,BODY)=="finite_triangle_clearance"
    print(json.dumps(dict(phase="oracles",positive_full_gap_mm=gap*1000,negative_edge_interior_hit=b["strict_crossings"],
                        mirrored_same_edges_orientation_rejected=True,finite_distance_box_rejected=True)),flush=True)

def replay_previous(asset,scene):
    # Reconstruct the previously tested *rejected* model only:
    # target rank path proved identical to full actual target before.
    # No new solver or displacement prescription is made here.
    A=I.run_case(asset,scene,False,True)
    stage=A["trace"][2];_,events,starts=I.replay(stage)
    X,actual,mean,mat,b,_,_,_=P.frozen_system(events,starts,stage["surface"])
    step,log=P.project(mat,b,mean)
    proj=(X.astype(float)+step.reshape(-1,3)).astype(np.float32)
    residual,count=P.max_violation(mat,b,(proj.astype(float)-X.astype(float)).reshape(-1))
    assert count==0 and residual<=EPS
    # Reproduce the previously observed first-slot candidate; this is
    # evidence extraction from a rejected result, never a new solve.
    result=I.downstream(asset,A,proj)
    return A,result

def actual():
    asset=d.load_gnm_asset();assert asset["joint_morphs"]
    scene=m.make_scene("athletic",asset,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    A,bad=replay_previous(asset,scene)
    X=A["final"];R=A["material"];T=A["indices"];body=A["body"][asset["parts"]["skin"].reshape(-1,3)]
    before=q.pairs(X[T],body,BODY);after=q.pairs(bad[T],body,BODY)
    new=after[2]-before[2]
    assert (len(before[2]),len(after[2]),len(new))==(80,76,73)
    reverse=np.einsum("ij,ij->i",normals(X,T),normals(bad,T))<=0
    assert int(reverse.sum())==7
    counts={f:sum(i==f for i,j in new) for f in set(i for i,j in new)}
    common=sorted(f for f in counts if reverse[f])
    # Predeclared deterministic selection of the largest overlap; tie
    # smallest material face index. Otherwise select highest new count.
    candidates=common or sorted(counts)
    face=min(candidates,key=lambda f:(-counts[f],f))
    move=np.linalg.norm(bad[T[face]].astype(float)-X[T[face]].astype(float),axis=1)
    center=min((int(v) for v,val in zip(T[face],move) if abs(val-move.max())<1e-12))
    G=chart(X,R,T,center)
    P0=G["material"];P1=G["areas"]
    old_faces=set(G["face_ids"].tolist())
    pairs=sorted((i,j) for i,j in new if i in old_faces)
    bcheck=boundary_checks(X,G["boundary"],body,BODY)
    print(json.dumps(dict(phase="actual_previous_witness",old_crossings=len(before[2]),new_crossings=len(after[2]),
        new_crossing_pairs=len(new),introduced_8mm=len(after[1]-before[1]),reversed_faces=int(reverse.sum()),reversed_face_ids=np.flatnonzero(reverse).tolist(),
        overlap_faces=common,chosen_face=int(face),chosen_face_new_pairs=counts[face],chosen_face_reversed=bool(reverse[face]),
        one_free_material_vertex=center,chosen_vertex_candidate_displacement_mm=float(move.max()*1000),
        fixed_boundary_ids=G["neighbors"].tolist(),incident_faces=G["face_ids"].tolist(),incident_reversed_faces=[int(i) for i in G["face_ids"] if reverse[i]],one_vertex_incident_new_crossing_pairs=len(pairs),
        material_rest_hash=q.hash_value(R),body_clearance_mm=BODY*1000,other_layer_clearance_mm=6.,source_shell_gap_mm=14.,
        target_is_source_shell=bool("sources" in A["target_input"] and A["target_input"]["sources"] is not None))),flush=True)
    old_n=normals(X,G["faces"]);orig_dot=np.einsum("ij,ij->i",old_n,old_n)
    edge_pairs=edges(T);edge_pairs=edge_pairs[np.any(edge_pairs==center,1)]
    ratio=lambda V:np.linalg.norm(V[edge_pairs[:,1]].astype(float)-V[edge_pairs[:,0]].astype(float),axis=1)
    bad_local_edge_max=float(np.max(abs(np.log(ratio(bad)/ratio(R)))))
    bad_local_area_max=float(np.max(abs(np.log(np.linalg.norm(normals(bad,G["faces"]),axis=1)/np.linalg.norm(normals(R,G["faces"]),axis=1)))))
    print(json.dumps(dict(phase="fixed_material_required_bounds",edge_count=len(G["neighbors"]),face_count=len(G["faces"]),
        edge_max_log=P0["limit"],edge_p95_log=P0["p95"],at_least_incident_within_p95=P0["need"],
        edge_lower_mm_min=float(P0["lo"].min()*1000),edge_upper_mm_max=float(P0["hi"].max()*1000),
        double_area_log_max=P1["limit"],double_area_p95_log=P1["p95"],at_least_incident_area_within_p95=P1["need"],
        existing_old_center_satisfies_material_and_orientation=bool((G["old_edge_lengths"]>=P0["lo"]).all() and (G["old_edge_lengths"]<=P0["hi"]).all() and (G["old_area"]>=P1["lo"]).all() and (G["old_area"]<=P1["hi"]).all() and (orig_dot>0).all()),
        rejected_candidate_incident_edge_max_log=bad_local_edge_max,rejected_candidate_incident_area_max_log=bad_local_area_max,
        old_center_in_box=bool(((X[center]>=G["lo"])&(X[center]<=G["hi"])).all()),
        initial_box_width_mm=((G["hi"]-G["lo"])*1000).tolist(),
        # Existing global max+p95 are used, not a fabricated physical
        # fabric strain range. p95 counting is a necessary relaxation.
        baseline_already_failed_absolute_cloth=True)),flush=True)
    print(json.dumps(dict(phase="fixed_boundary_finite_body",segments=bcheck,any_fixed_edge_below_8mm=bool(any(x["below"] for x in bcheck)),
         body_triangle_count=len(body),existing_body_pair_numeric_margin_mm=EPS*1000,
         distinct_boundary_deficient_edges=sum(x["below"]>0 for x in bcheck),strict_edge_interior_hits=sum(x["strict_crossings"] for x in bcheck))),flush=True)
    if any(x["below"] for x in bcheck):
        bad_edges=[set(x["edge"]) for x in bcheck if x["below"]]
        nodes=sorted(set.union(*bad_edges));minimum=[]
        for k in range(1,len(nodes)+1):
            minimum=[list(C) for C in itertools.combinations(nodes,k) if all(set(C)&e for e in bad_edges)]
            if minimum:break
        all_minimal=[]
        for k in range(1,len(nodes)+1):
            for C in itertools.combinations(nodes,k):
                if all(set(C)&e for e in bad_edges) and not any(set(z)<=set(C) for z in all_minimal):all_minimal.append(list(C))
        print(json.dumps(dict(phase="necessary_decision",result="EMPTY_LOCAL_ABSOLUTE_CLEARANCE_MODEL",
             reason="fixed edge is part of every incident finite triangle and already lies below 8 mm independently of free vertex",
             necessary_box_search_needed=False,at_least_additional_boundary_vertex_count=len(minimum[0]),minimal_cardinality_release_sets=minimum,
             inclusion_minimal_release_sets=all_minimal,release_necessary_not_sufficient=True,only_one_vertex_fixed_boundary_model=True,other_layers_not_recomputed=True,
             source_shell_14mm_not_applicable_to_this_layer=True,layer6_and_other_shell14_remain_requirements=True,
             global_cloth_impossibility_not_inferred=True,no_new_displacement_or_runtime_solver=True)),flush=True)
    else:
        # A subset of real finite obstacle pairs suffices for rejection;
        # surviving boxes are only necessary, never a solution.
        out=bounded_boxes(G,pairs[:32],body,BODY)
        print(json.dumps(dict(phase="necessary_decision",result="EMPTY_LOCAL_NECESSARY_RELAXATION" if out["necessary_relaxation_exhausted"] else "UNRESOLVED_LOCAL_REGION",
            **out,only_one_vertex_fixed_boundary_model=True,other_layers_not_recomputed=True,
            layer6_and_other_shell14_remain_requirements=True,global_cloth_impossibility_not_inferred=True,
            no_new_displacement_or_runtime_solver=True)),flush=True)

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--accelerated-nearest",action="store_true");a.add_argument("--numeric-only",action="store_true");args=a.parse_args()
    oracles()
    if args.numeric_only:return
    if args.accelerated_nearest:m.use_diagnostic_acceleration()
    actual()

if __name__=="__main__":main()
