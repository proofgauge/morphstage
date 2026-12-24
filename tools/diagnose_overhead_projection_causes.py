"""Source-only trace of three actual raised-sleeve edge amplification witnesses.

No candidate displacement, changed body, tolerance or solver. The
same C/B/D fixture, exact old projection functions, both old point
gates and independent finite skin distance witnesses are retained.
"""
from pathlib import Path
import argparse,sys,json
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_overhead_local_material as M
import diagnose_actual_overhead_reach as H
from lib import character,collide
from lib.gnm_io import load_gnm_asset
from export_gnm import _load_gnm

BODY=.008
EPS=1e-5
def capture(source,D,ep,scene,state,raised):
    records=[]
    context={}
    resolver=character.resolve_garment_collisions
    orig_source=collide.project_against_sources
    orig_near=collide.project_outside
    orig_outer=collide.enforce_outer_shell
    def resolve(body,normal,mask,layers,*args):
        top=next(l for l in layers if l["name"]=="top");ids=top["sources"]
        context.update(body=body.copy(),normal=normal.copy(),mask=np.asarray(mask).copy(),ids=ids.copy(),T=top["indices"].reshape(-1,3).copy())
        def save(name,before,after,detail=None):
            records.append(dict(name=name,before=before.copy(),after=after.copy(),detail=detail))
        def s(cloth,body,normal,sources,clearance):
            out=orig_source(cloth,body,normal,sources,clearance)
            if np.array_equal(sources,ids):save("source",cloth,out,{"clearance":float(clearance)})
            return out
        def p(cloth,surface,clearance,iterations=2):
            out=orig_near(cloth,surface,clearance,iterations)
            if len(cloth)==len(ids):save("nearest",cloth,out,{"surface":surface,"clearance":float(clearance),"iterations":iterations})
            return out
        def o(outer,outer_sources,inner,inner_sources,body,normals,clearance):
            out=orig_outer(outer,outer_sources,inner,inner_sources,body,normals,clearance)
            if np.array_equal(outer_sources,ids):save("layer",outer,out,{"clearance":float(clearance),"inner_sources":inner_sources.copy(),"inner_gap":collide.source_gaps(inner,body,normals,inner_sources)})
            return out
        with patch.object(collide,"project_against_sources",s),patch.object(collide,"project_outside",p),patch.object(collide,"enforce_outer_shell",o):
            out=resolver(body,normal,mask,layers,*args)
        context["input"]=top["posed"].copy()
        context["final"]=next(l for l in out if l["name"]=="top")["posed"].copy()
        return out
    with patch.object(character,"resolve_garment_collisions",resolve):
        ev=M.evaluate(source,D,ep,scene,state,raised)
    assert records and all(np.array_equal(a["after"],b["before"]) for a,b in zip(records,records[1:]))
    assert np.array_equal(context["input"],records[0]["before"])
    assert np.array_equal(context["final"],records[-1]["after"])
    assert np.array_equal(context["final"],M.top(ev)["posed"])
    return ev,records,context

def point_query(surface,x,clearance,ids,n_source=None):
    hit=surface.nearest(x,collide.SEARCH_RADIUS)
    if hit is None:return None
    idx,dist=hit
    n=np.asarray([surface.nx[idx],surface.ny[idx],surface.nz[idx]])
    b=np.asarray([surface.px[idx],surface.py[idx],surface.pz[idx]])
    signed=float((float(x[0])-surface.px[idx])*surface.nx[idx]+(float(x[1])-surface.py[idx])*surface.ny[idx]+(float(x[2])-surface.pz[idx])*surface.nz[idx])
    row=dict(skin_index=int(idx),body_id=int(ids[idx]),distance_mm=float(dist*1000),signed_mm=signed*1000,push_mm=max(0.,clearance-signed)*1000)
    if n_source is not None:row["nearest_vs_source_normal_dot"]=float(n@n_source)
    return row,n,b

def exact_endpoint_trace(surface,start,expected,clearance,iterations,ids,n_source):
    x=start.copy();out=[]
    for k in range(max(0,iterations)+4):
        hit=point_query(surface,x,clearance,ids,n_source)
        if hit is None:break
        values,n,b=hit;values["pass"]=k
        out.append(values)
        # Match actual old float32 scalar in-place operations exactly.
        signed=((float(x[0])-float(b[0]))*float(n[0])+(float(x[1])-float(b[1]))*float(n[1])+(float(x[2])-float(b[2]))*float(n[2]))
        if signed>=clearance:break
        push=clearance-signed
        x[0]+=float(n[0])*push;x[1]+=float(n[1])*push;x[2]+=float(n[2])*push
    assert np.array_equal(x,expected)
    return out

def gap_segment(a,b,body_tri):
    # Actual finite edge-to-triangle distance; candidate subset is AABBs
    # expanded by the body threshold. Strict hits are counted, not hidden.
    lo,hi=body_tri.min(1),body_tri.max(1)
    keep=(lo<=np.maximum(a,b)+BODY+1e-9).all(1)&(hi>=np.minimum(a,b)-BODY-1e-9).all(1)
    Q=body_tri[keep];A=np.broadcast_to(a,Q[:,0].shape);B=np.broadcast_to(b,Q[:,0].shape)
    if not len(Q):return dict(near_faces=0,strict_hits=0,deficits=0,min_mm=None)
    v=[M._point_triangle2(A,Q),M._point_triangle2(B,Q)]
    v.extend(M._segments2(A,B,Q[:,k],Q[:,(k+1)%3]) for k in range(3))
    d=np.sqrt(np.maximum(0,np.minimum.reduce(v)));h=M.segment_hit(A,B,Q);d[h]=0.
    return dict(near_faces=len(Q),strict_hits=int(h.sum()),deficits=int((d<BODY-EPS).sum()),min_mm=float(d.min()*1000))

def distance(A,E):return M.lengths(A,np.asarray(E,dtype=int))

def shortest_joint_push(point,planes):
    """2 fixed body-normal halfspaces, Euclidean minimum displacement.
    Independent active-set solutions (0, 1, 2 binding normals).
    This is a mathematical necessary correction under *frozen*
    nearest IDs, not actual solver or contact approval. If no feasible
    point, report the frozen-halfspace restriction only.
    """
    n=np.asarray([p[0] for p in planes],float)
    b=np.asarray([p[1] for p in planes],float)-n@point.astype(float)
    def feasible(d):return bool((n@d>=b-1e-10).all())
    candidates=[]
    if feasible(np.zeros(3)):candidates.append(np.zeros(3))
    for k in range(len(n)):
        x=n[k]*max(0.,b[k])/(n[k]@n[k])
        if feasible(x):candidates.append(x)
    G=n@n.T
    if np.linalg.matrix_rank(G,tol=1e-12)==len(n):
        lam=np.linalg.solve(G,b)
        if (lam>=-1e-10).all() and feasible(n.T@lam):candidates.append(n.T@lam)
    if not candidates:return None
    return min(candidates,key=lambda d:float(d@d))

def switch_witness(surface,a,b,mask_ids,clearance):
    """Find a first true nearest-ID switch along actual edge before
    the old nearest projection. Submicron two-sided displacement
    and simultaneous frozen-plane necessary correction.
    """
    q=lambda t:(a.astype(float)+(b.astype(float)-a.astype(float))*t).astype(np.float32)
    def probe(t):return point_query(surface,q(t),clearance,mask_ids)
    hs=[probe(t) for t in np.linspace(0.,1.,17)]
    idx=next((i for i in range(16) if hs[i] is not None and hs[i+1] is not None and hs[i][0]["body_id"]!=hs[i+1][0]["body_id"]),None)
    if idx is None:return None
    low,high=idx/16.,(idx+1)/16.;base=hs[idx][0]["body_id"]
    for _ in range(32):
        mid=(low+high)/2.;hit=probe(mid)
        if hit is None:return None
        if hit[0]["body_id"]==base:low=mid
        else:high=mid
        if np.linalg.norm(q(high).astype(float)-q(low).astype(float))<1e-6:break
    l,r=probe(low),probe(high)
    if l is None or r is None or l[0]["body_id"]==r[0]["body_id"]:return None
    L,Nl,Bl=l;R,Nr,Br=r;qa,qb=q(low),q(high)
    dl=Nl*L["push_mm"]/1000;dr=Nr*R["push_mm"]/1000
    point=.5*(qa.astype(float)+qb.astype(float))
    joint=shortest_joint_push(point,[(Nl,float(Nl@Bl)+clearance),(Nr,float(Nr@Br)+clearance)])
    # Does the exact same normal shift satisfy the two frozen point
    # constraints at the switch? No contact is deleted or blended.
    return dict(lambda_bracket=[low,high],distance_between_queries_mm=float(np.linalg.norm(qa.astype(float)-qb.astype(float))*1000),
         left=L,right=R,normal_dot=float(Nl@Nr),one_sided_correction_jump_mm=float(np.linalg.norm(dr-dl)*1000),
         simultaneous_frozen_planes_min_push_mm=None if joint is None else float(np.linalg.norm(joint)*1000),
         frozen_planes_feasible=joint is not None,not_global_necessity=True)

def necessary_fixed_neighbor(source_bound,nearest_plane,neighbor,rest_length,low_length):
    """Each point halfspace alone supplies a conservative lower bound
    on the length to an independently fixed neighbor. No claim that
    freeing both points or using finite cloth is impossible."""
    def one(plane):
        if plane is None:return None
        n,h=plane
        return float(max(0.,(h-n@neighbor)/np.linalg.norm(n))*1000)
    lo,hi=one(source_bound),one(nearest_plane)
    bound=max(lo,hi if hi is not None else 0.)
    return dict(source_plane_lower_bound_mm=lo,nearest_plane_lower_bound_mm=hi,necessary_min_edge_mm=bound,
                exact_rest_length_incompatible=bool(bound>rest_length*1000+1e-6),
                lower_reference_edge_length_incompatible=bool(bound>low_length*1000+1e-6))

def inspect(source,D,ep,scene,state):
    lower=M.evaluate(source,D,ep,scene,state,False)
    raised,st,c=capture(source,D,ep,scene,state,True)
    plain=M.evaluate(source,D,ep,scene,state,True)
    lo,hi=M.top(lower),M.top(raised)
    for k in ("sources","indices","positions","skin_index","skin_weight"):assert np.array_equal(lo[k],hi[k])
    assert np.array_equal(M.top(plain)["posed"],hi["posed"])
    assert np.array_equal(plain["body"],raised["body"]) and np.array_equal(plain["joints"],raised["joints"])
    sel,progress,tracks,E,free=M.material_selection(source,hi)
    rs=distance(hi["positions"],E);old=distance(c["input"],E);last=distance(c["final"],E);lowlen=distance(lo["posed"],E)
    assert np.isfinite(rs).all() and (rs>0).all()
    chosen=[]
    for label,metric in (("max_final_ratio",last/rs),("max_new_ratio_contribution",(last-old)/rs),("max_new_absolute_extension",last-old)):
        order=np.argsort(-metric,kind="stable")
        i=next(j for j in order if j not in [v[1] for v in chosen]);chosen.append((label,int(i),float(metric[i])))
    body_tri=c["body"][source["parts"]["skin"].reshape(-1,3)].astype(float)
    midx=np.flatnonzero(c["mask"]);S=c["ids"];Bn=c["normal"];B=c["body"]
    near=next(r for r in st if r["name"]=="nearest")
    surface=near["detail"]["surface"]
    batch={"phase":"trace_scope","scope":"athletic actual same 135°, no geometry modification","top_rows":len(S),
           "right_source_edge_count":len(E),"exact_instrumentation_parity":True,
           "parent_body_gate":M.assert_gate(raised),"stages":[r["name"] for r in st],
           "maximum_final_ratio":float(max(last/rs)),"maximum_collision_delta_ratio":float(max((last-old)/rs))}
    print(json.dumps(batch,allow_nan=False),flush=True)
    for label,i,objective in chosen:
        e=E[i];ids=S[e];R=hi["positions"]
        out=dict(selection=label,selected_value=objective,material_edge=[int(x) for x in e],source_ids=[int(x) for x in ids],rest_mm=float(rs[i]*1000),lower_mm=float(lowlen[i]*1000),
                 pre_collision_mm=float(old[i]*1000),final_mm=float(last[i]*1000),
                 final_ratio=float(last[i]/rs[i]),source_body_edge_mm=float(np.linalg.norm(B[ids[0]].astype(float)-B[ids[1]].astype(float))*1000),
                 source_normals_dot=float(Bn[ids[0]]@Bn[ids[1]]),stages=[])
        for k,row in enumerate(st):
            pre,post=row["before"][e],row["after"][e]
            pre_mm=float(np.linalg.norm(pre[1].astype(float)-pre[0].astype(float))*1000)
            post_mm=float(np.linalg.norm(post[1].astype(float)-post[0].astype(float))*1000)
            record=dict(stage=k,name=row["name"],pre_mm=pre_mm,post_mm=post_mm,change_mm=post_mm-pre_mm,
                        point_move_mm=(np.linalg.norm(post.astype(float)-pre.astype(float),axis=1)*1000).tolist(),
                        source_gap_before_mm=(np.einsum("ij,ij->i",pre-B[ids],Bn[ids])*1000).tolist(),
                        source_gap_after_mm=(np.einsum("ij,ij->i",post-B[ids],Bn[ids])*1000).tolist(),
                        finite_edge_body_after=gap_segment(post[0],post[1],body_tri))
            if row["name"]=="nearest":
                de=row["detail"]
                record["actual_nearest_endpoint_steps"]=[exact_endpoint_trace(surface,pre[j],post[j],de["clearance"],de["iterations"],midx,Bn[ids[j]]) for j in range(2)]
                record["nearest_switch_witness"]=switch_witness(surface,pre[0],pre[1],midx,de["clearance"])
            if row["name"]=="layer":
                record["shared_source_with_inner"]=[int(y) in set(row["detail"]["inner_sources"].tolist()) for y in ids]
            out["stages"].append(record)
        out["pre_finite_edge_body"]=gap_segment(c["input"][e[0]],c["input"][e[1]],body_tri)
        final=c["final"][e];out["final_nearest"]=[];out["fixed_neighbour_necessary"]=[]
        for k in range(2):
            src=ids[k];n=Bn[src].astype(float);src_plane=(n,float(n@B[src])+BODY)
            hit=point_query(surface,final[k],BODY,midx,n)
            near_plane=None if hit is None else (hit[1],float(hit[1]@hit[2])+BODY)
            out["final_nearest"].append(None if hit is None else hit[0])
            out["fixed_neighbour_necessary"].append(necessary_fixed_neighbor(src_plane,near_plane,final[1-k].astype(float),rs[i],lowlen[i]))
        print(json.dumps({"phase":"witness","result":out},allow_nan=False),flush=True)
    print(json.dumps({"phase":"limit","no_candidate_solver":True,"no_geometry_change":True,"old_gate_unchanged":True,"three_witnesses":3,"finite_distance_limited_to_edges":True}),flush=True)

def math_controls():
    z=np.zeros(3);ex=np.eye(3)[0];ey=np.eye(3)[1]
    v=shortest_joint_push(z,[(ex,.008),(ey,.008)])
    assert np.allclose(v,[.008,.008,0.],atol=1e-12) and abs(np.linalg.norm(v)-np.sqrt(2)*.008)<1e-12
    assert shortest_joint_push(z,[(ex,.008),(-ex,.008)]) is None
    r=necessary_fixed_neighbor((ex,.008),None,np.array([-.012,0.,0.]),.001,.002)
    assert r["necessary_min_edge_mm"]==20 and r["exact_rest_length_incompatible"] and r["lower_reference_edge_length_incompatible"]
    print(json.dumps({"phase":"math_controls","orthogonal_minimum":True,"contradictory_planes":True,"fixed_neighbor_20mm_lower_bound":True}),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True);p.add_argument("--numeric-only",action="store_true");args=p.parse_args()
    M.controls();math_controls()
    if args.numeric_only:return
    old=load_gnm_asset(args.asset_dir);model=_load_gnm(args.weights)
    source,_,_=H.prepare_poisson_candidate(model,old);D,_,meta=H.prepare_raise_arm_candidate(model,source)
    print(json.dumps({"phase":"source","D_sha256":meta["sha256_le_f32"]}),flush=True)
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    inspect(source,D,ep,scene,profiles["athletic"])

if __name__=="__main__":main()
