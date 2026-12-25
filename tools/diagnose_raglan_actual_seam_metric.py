"""Read-only material/seam reachability on the actual athletic right raglan.
No new garment, strain tolerance, material model, support or collision solver.
A graph path is tested only on the frozen source/posed surfaces, not arbitrary
fabric configurations. Numeric equality band is the existing 0.01mm.
"""
from pathlib import Path
from collections import defaultdict
import argparse,heapq,sys,time,json,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_independent_neutral_pattern as N
import diagnose_overhead_local_material as M
import diagnose_actual_overhead_reach as H
import diagnose_finite_triangle_fast as Q
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.wardrobe import build_wardrobe,resolve_wardrobe
from export_gnm import _load_gnm

C_SHA="c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f"
WEIGHTS_SHA="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
D_SHA="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
EPS=N.EPS

def length(X,E):
    return np.linalg.norm(X[E[:,1]]-X[E[:,0]],axis=1)

def split_indices(T,d,n):
    # Same original source edge and same barycentric fraction in both poses;
    # never re-cut a posed body or map by nearest location.
    rec={}
    for f in T:
        for sign in (1.,-1.):
            for i,j in zip(f,np.roll(f,-1)):
                if d[i]*d[j]<0:
                    k=N.U.key(i,j)
                    if k not in rec:
                        rec[k]=(int(i),int(j),float(d[i]/(d[i]-d[j])))
    assert n==int(T.max())+1
    return list(rec.values())

def augment(X,rec):
    X=np.asarray(X,dtype=np.float64)
    a,b,t=map(np.asarray,zip(*rec))
    return np.vstack([X,X[a.astype(int)]*(1-t[:,None])+X[b.astype(int)]*t[:,None]])

def bottleneck(E,err,start,end,allowed):
    # Exact minimax graph edge discrepancy, independent of summed length
    # cancellation. Returning a lower bound is not selecting a new seam.
    adj=defaultdict(list)
    for (i,j),w in zip(E,err):
        adj[int(i)].append((int(j),float(w)));adj[int(j)].append((int(i),float(w)))
    seen={int(start):0.};prev={};q=[(0.,int(start))]
    while q:
        v,i=heapq.heappop(q)
        if v!=seen[i]:continue
        if i==end:break
        for j,w in adj[i]:
            k=max(v,w)
            if k<seen.get(j,float("inf")):seen[j]=k;prev[j]=i;heapq.heappush(q,(k,j))
    reachable={int(start)};stack=[int(start)]
    while stack:
        i=stack.pop()
        for j,w in adj[i]:
            if w<=EPS and j not in reachable:reachable.add(j);stack.append(j)
    cut=[float(w) for (i,j),w in zip(E,err) if (i in reachable)!=(j in reachable)]
    assert end in seen
    path=[int(end)]
    while path[-1]!=start:path.append(prev[path[-1]])
    assert (end in reachable)==(seen[end]<=EPS)
    return dict(allowed_vertices=len(allowed),allowed_edges=len(E),edges_within_numeric_band=int((err<=EPS).sum()),
        reachable_from_neck=len(reachable),axilla_reachable=bool(end in reachable),cut_edges=len(cut),
        cut_min_error_mm=None if not cut else 1000*min(cut),minimax_required_max_discrepancy_mm=1000*seen[int(end)]),path[::-1],reachable

def metrics(r,l):
    diff=l-r;k=int(np.argmax(abs(diff)))
    return dict(length_mm=float(l.sum()*1000),signed_change_mm=float(diff.sum()*1000),
        absolute_change_mm=float(abs(diff).sum()*1000),shortening_mm=float(-diff[diff<0].sum()*1000),
        extension_mm=float(diff[diff>0].sum()*1000),max_edge_discrepancy_mm=float(abs(diff[k])*1000),
        worst_edge_row=k,edges_outside_numeric_band=int((abs(diff)>EPS).sum()),min_ratio=float((l/r).min()),max_ratio=float((l/r).max()))

def contact(X,TT,rows,ev,orig,source,stage):
    if ev is None:
        B=orig[0];bottom=orig[1];Y=bottom["positions"]
    else:
        B=ev["body"];bottom=next(l for l in ev["layers"] if l["name"]=="bottom");Y=bottom["posed"]
    skin=source["parts"]["skin"].reshape(-1,3).astype(int)
    T=bottom["indices"].reshape(-1,3).astype(int)
    out={}
    for name,P,U,margin,same in (("body",B,skin,.008,False),("lower",Y,T,.006,False),("other_top",X,TT,0.,True)):
        rr,s=Q.audit(X,TT,P,U,margin,selected=rows,same_mesh=same)
        s["strict_pair_examples"]=[list(k) for k,v in rr.items() if v["contact"]=="strict_interior_cross"][:12]
        s["strict_pairs_by_topology"]={k:sum(v["contact"]=="strict_interior_cross" and v["topology"]==k for v in rr.values()) for k in sorted(set(v["topology"] for v in rr.values()))}
        s["finite_min_checked_mm"]=None if not rr else min((r["distance_m"]*1000 for r in rr.values() if r["distance_m"] is not None),default=None)
        out[name]=s
    print(json.dumps(dict(phase="contact",stage=stage,summary=out),allow_nan=False),flush=True)
    return out

def controls():
    E=np.array([[0,1],[1,2],[0,3],[3,2]])
    s,_,_=bottleneck(E,np.array([0.,.02,0.,.01]),0,2,range(4))
    assert not s["axilla_reachable"] and abs(s["minimax_required_max_discrepancy_mm"]-10.)<1e-12
    s,_,_=bottleneck(E,np.array([0.,0.,0.,.01]),0,2,range(4))
    assert s["axilla_reachable"] and s["minimax_required_max_discrepancy_mm"]==0.
    v=np.array([[0.,0.,0.],[1.,0.,0.]])
    assert np.array_equal(augment(v,[(0,1,.25)])[-1],[.25,0,0])
    print(json.dumps(dict(phase="controls",positive_and_negative_graph=True,barycentric_exact=True)),flush=True)

def run(source,D,ep,scene,state,draw):
    start=time.process_time()
    rest=apply_morphs(source,state,{})
    wardrobe=resolve_wardrobe({"outfit":"sport_set","wardrobe":{"sleeve_length":1.}})
    layers=build_wardrobe(source,rest,wardrobe)
    top=next(l for l in layers if l["name"]=="top");bottom=next(l for l in layers if l["name"]=="bottom")
    V=top["positions"].astype(float);T=top["indices"].reshape(-1,3).astype(int)
    opening=N.classify_openings(V,T);lab={int(i):k for k,z in opening.items() for i in z}
    a,c=(V[opening[k]].mean(0) for k in ("hem","neck"))
    d=V[:,2]-a[2]-(c[2]-a[2])/(c[1]-a[1])*(V[:,1]-a[1])
    W,sides,lab,_=N.plane_split(V,T,d,lab);patches,rails,raglan=N.cut_layout(W,sides,lab)
    path=np.array(next(r for r in raglan if r["side"]=="r" and r["half"]=="front")["path"],int)
    assert list(path)==[6234,6225,6228,6220,6025,6028,7146,7149,7152,7155,7158,7161,7164,7404,5939,5938,5937,5895,5894,5829,5830,8034]
    rec=split_indices(T,d,len(V));assert np.array_equal(augment(V,rec),W)
    print(json.dumps(dict(phase="layout",actual_material_rows=len(V),actual_triangles=len(T),split_rows=len(W),path=path.tolist(),reference_length_mm=float(np.linalg.norm(np.diff(W[path],axis=0),axis=1).sum()*1000))),flush=True)
    lo=M.evaluate(source,D,ep,scene,state,False);hi=M.evaluate(source,D,ep,scene,state,True)
    low,high=M.top(lo),M.top(hi)
    for k in ("sources","indices"):
        assert np.array_equal(top[k],low[k]) and np.array_equal(low[k],high[k])
    assert np.array_equal(low["positions"],high["positions"])
    A={"neutral":W,"actor_material":augment(low["positions"],rec),"lower_lbs":augment(lo["_diagnostic_top_skinned"],rec),"lower_final":augment(low["posed"],rec),"raised_lbs":augment(hi["_diagnostic_top_skinned"],rec),"raised_final":augment(high["posed"],rec)}
    P=np.column_stack([path[:-1],path[1:]]);ref=length(W,P)
    edge_stats={k:metrics(ref,length(x,P)) for k,x in A.items()}
    for name,a,b in (("material_to_lower_lbs","actor_material","lower_lbs"),("lower_lbs_to_final","lower_lbs","lower_final"),("material_to_raised_lbs","actor_material","raised_lbs"),("raised_lbs_to_final","raised_lbs","raised_final"),("lower_to_raised","lower_final","raised_final")):
        edge_stats[name]=metrics(length(A[a],P),length(A[b],P))
    graph=N.U.mesh_edges(sides[0]);boundary={i for e,ff in graph.items() if len(ff)==1 for i in e}
    allowed=(set(sides[0].ravel())-boundary)|{int(path[0]),int(path[-1])}
    E=np.array(sorted(e for e in graph if set(e)<=allowed),int);l0=length(W,E)
    dif={k:abs(length(x,E)-l0) for k,x in A.items()}
    graph_stats={};reach=None
    for k,e in (("source_material_only",dif["actor_material"]),("lower_lbs_only",dif["lower_lbs"]),("lower_final_only",dif["lower_final"]),("raised_lbs_only",dif["raised_lbs"]),("raised_final_only",dif["raised_final"]),
        ("all_stages",np.maximum.reduce(list(dif.values()))),("both_final",np.maximum(dif["lower_final"],dif["raised_final"]))):
        s,_,r=bottleneck(E,e,path[0],path[-1],allowed)
        graph_stats[k]=s
        if k=="both_final":reach=r
    result=dict(phase="metrics",fixed_path=path.tolist(),fixed_path_edges=edge_stats,graphs=graph_stats,all_material_indices_exact=True,
        reference_stage_is_ours_measurement_not_actual_sewing_pattern=True,legacy_lower=M.assert_gate(lo),legacy_raised=M.assert_gate(hi),
        path_edge_length_mm={k:(length(x,P)*1000).tolist() for k,x in A.items()})
    print(json.dumps(result,allow_nan=False),flush=True)
    TT=np.vstack(sides);gr=N.U.mesh_edges(TT)
    rr=sorted({int(j) for e in P for j in gr[N.U.key(*e)]})
    assert len(rr)>0 and all(len(gr[N.U.key(*e)])==2 for e in P)
    stats={}
    for k,e in (("neutral",None),("lower_final",lo),("raised_final",hi)):
        stats[k]=contact(A[k],TT,np.array(rr,int),e,(rest,bottom),source,k)
    result.update(phase="result",finite_contact=stats,path_incident_faces=rr,computed_cpu_seconds=float(time.process_time()-start),decision="HOLD_FROZEN_SURFACE_ONLY",physical_pass=False)
    print(json.dumps(result,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64
        im=Image.new("RGB",(1260,580),(25,31,41));D=ImageDraw.Draw(im)
        D.text((12,9),"ATHLETIC | ACTUAL FIXED SOURCE RAGLAN / MATERIAL PATH | NO TAILORING OR MOTION PASS",fill="white")
        D.text((12,27),"pink: unchanged neutral neck-to-axilla IDs; yellow: > numeric 0.01 mm; same frozen garment geometry, exposed overlay",fill="white")
        # Actual frozen source geometry frontal x/y; all garment surfaces,
        # depth sorted in front projection; overlay deliberately exposed path.
        # Whole-shirt canvas coordinate extent is common across poses.
        use=np.vstack([A[k][np.unique(TT)] for k in ("neutral","lower_final","raised_final")]);x0,y0=use[:,:2].min(0);x1,y1=use[:,:2].max(0)
        s=min(390/(x1-x0),470/(y1-y0))
        for i,k in enumerate(("neutral","lower_final","raised_final")):
            X=A[k];Z=np.column_stack([420*i+210+(X[:,0]-(x0+x1)/2)*s,54+235-(X[:,1]-(y0+y1)/2)*s])
            order=np.argsort(X[TT,2].mean(1))
            for t in TT[order]:
                n=np.cross(X[t[1]]-X[t[0]],X[t[2]]-X[t[0]]);nn=np.linalg.norm(n);shade=.68+.32*max(0,float(n@np.array([-.24,.40,.885])/nn)) if nn else .68
                D.polygon([tuple(z) for z in Z[t]],fill=tuple(int(v*shade) for v in (139,175,196)))
            diff=abs(length(X,P)-ref); 
            for e,w in zip(P,diff):
                D.line([tuple(z) for z in Z[e]],fill=(255,220,89) if w>EPS else (241,104,195),width=3)
            for v in (path[0],path[-1]): 
                x,y=Z[v];D.ellipse((x-4,y-4,x+4,y+4),fill=(255,255,255))
            D.text((i*420+8,530),f"{k}  | path {edge_stats[k]['length_mm']:.3f} mm",fill="white")
            D.text((i*420+8,549),f"edges outside band: {edge_stats[k]['edges_outside_numeric_band']} / {len(P)}",fill="white")
        buf=BytesIO();im.save(buf,format="JPEG",quality=87,optimize=True);data=buf.getvalue()
        print(json.dumps(dict(phase="visual",sha256=hashlib.sha256(data).hexdigest(),width=im.width,height=im.height,jpeg_base64=base64.b64encode(data).decode())),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--c-pack",type=Path,required=True);p.add_argument("--weights",type=Path,required=True);p.add_argument("--legacy-pack",type=Path);p.add_argument("--draw",action="store_true");a=p.parse_args()
    controls();assert hashlib.sha256((a.c_pack/"body.bin").read_bytes()).hexdigest()==C_SHA
    assert hashlib.sha256(a.weights.read_bytes()).hexdigest()==WEIGHTS_SHA
    source=load_gnm_asset(a.c_pack);model=_load_gnm(a.weights)
    D,_,meta=H.prepare_raise_arm_candidate(model,source)
    if meta["sha256_le_f32"]!=D_SHA:
        if a.legacy_pack is None:raise ValueError("prepacked C yields different exact D; rebuild from verified legacy pack")
        source,_,_=H.prepare_poisson_candidate(model,load_gnm_asset(a.legacy_pack));D,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]==D_SHA
    print(json.dumps(dict(phase="source",C_pack_sha256=C_SHA,weights_sha256=WEIGHTS_SHA,D_sha256=meta["sha256_le_f32"])),flush=True)
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    run(source,D,ep,scene,profiles["athletic"],a.draw)
if __name__=="__main__":main()
