"""Necessary material graph reach, same rejected knee half-space model.

Read only: no new geometry, optimization, body changes, or rendering.
Use the exact ea376/ebdc condition and constraints. Positive margins
are necessary release/movement bounds, not a sufficient feasible fit.
"""
from pathlib import Path
import argparse,heapq,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_knee_hem as m
import probe_knee_constraint_feasibility as q
d=m.d

def make_graph(size,edges,length):
    adj=[[] for _ in range(size)]
    for (i,j),dist in zip(edges,length,strict=True):
        adj[i].append((int(j),float(dist)))
        adj[j].append((int(i),float(dist)))
    return adj

def dijkstra(adj,seeds):
    N=len(adj);dist=np.full(N,np.inf);parent=np.full(N,-1,int)
    pending=[]
    for seed in sorted(seeds):
        dist[int(seed)]=0.;heapq.heappush(pending,(0.,int(seed)))
    while pending:
        step,i=heapq.heappop(pending)
        if step!=dist[i]:continue
        for j,w in adj[i]:
            v=step+w
            if v<dist[j]:
                dist[j]=v;parent[j]=i;heapq.heappush(pending,(v,j))
    return dist,parent

def path(parent,end):
    p=[];at=end
    while at>=0:
        p.append(int(at));at=parent[at]
    return list(reversed(p))

def measure(e,asset):
    layer=m.extract_layer(e,"chiton_lower")
    old=np.asarray(layer["posed"],float);rest=np.asarray(layer["positions"],float)
    tri=np.asarray(layer["indices"],int).reshape(-1,3);body=np.asarray(e["body"],float)
    ktri,_,_=m.knee_material(asset)["right"];knee=body[ktri]
    active,affected,targets,near,cross=q.affected_patch(old,tri,knee)
    assert len(active)==19 and len(targets)==6
    core=np.unique(tri[targets])
    edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    # EXACT existing bounds from ebdc, extended to every material edge.
    r=rest*1000;v=old*1000;knee_mm=knee*1000
    lens=lambda z:np.linalg.norm(z[edges[:,0]]-z[edges[:,1]],axis=1)
    L=lens(r);L0=lens(v);bound=np.abs(np.log(L0/L))+q.EPS_LOG;upper=L*np.exp(bound)
    full=make_graph(len(old),edges,upper)
    paths={int(start):dijkstra(full,[int(start)]) for start in core}
    # Different support normals may NOT be merged as one source in a
    # weighted graph. Compute each independent plane demand separately.
    geom=d.recompute_normals(e["body"],asset["indices"]).astype(float)
    geom_norm=np.cross(knee[:,1]-knee[:,0],knee[:,2]-knee[:,0])
    normal=geom_norm/np.maximum(np.linalg.norm(geom_norm,axis=1,keepdims=True),1e-15)
    margin=[];witnesses=[]
    for fi in targets:
        touched=np.array(sorted({i for i,j in near+cross if j==fi}),int)
        good=np.einsum("ij,ij->i",normal[touched],geom[ktri[touched]].mean(1))>0
        direction=np.sum(geom_norm[touched],axis=0)
        assert np.all(good) and np.linalg.norm(direction)>=1e-12
        n=direction/np.linalg.norm(direction)
        h=float((knee_mm[touched]@n).max())+q.CLEARANCE*1000
        for vertex in tri[fi]:
            dist,parent=paths[int(vertex)]
            demand=h-v@n-dist
            margin.append(demand)
            witnesses.append(dict(face=int(fi),start=int(vertex),direction=n,h=h,dist=dist,parent=parent))
    margin=np.asarray(margin);best=np.argmax(margin,axis=0);raw=margin[best,np.arange(len(old))]
    # Existing 0.01-mm numeric clearance error: demand must remain
    # positive even after granting exactly that margin. No new allowance.
    required=raw>0.01
    near_tol=(raw>0)&~required
    seg=d.wardrobe.CHITON_LOWER_SPEC["segments"]
    _,_,loops=d._edges_and_loops(tri,len(old))
    waist=max(loops,key=lambda x:float(r[x,1].mean()))
    hem=min(loops,key=lambda x:float(r[x,1].mean()))
    assert set(waist.tolist())==set(range(seg)) and len(hem)==seg
    # Actual waist attachment is the existing top ring. Do not invent
    # extra anchored rows or free any waist vertex to earn a pass.
    fixed_waist=np.zeros(len(old),bool);fixed_waist[waist]=True
    old_patch=np.zeros(len(old),bool);old_patch[active]=True
    # Two legitimate notions of a material-domain radius: unweighted
    # graph hops and authored rest-geodesic mm, both from the fixed core.
    # Neither is the deformed spatial Euclidean distance.
    hop,_=dijkstra(make_graph(len(old),edges,np.ones(len(edges))),core)
    rest_distance,_=dijkstra(make_graph(len(old),edges,L),core)
    assert np.all(np.isfinite(hop)) and np.all(np.isfinite(margin))
    def one(at):
        w=witnesses[best[at]];D=float(w["dist"][at]);proj=float(w["h"]-v[at]@w["direction"])
        return dict(row=int(at),chart_row=int(at)//seg,chart_col=int(at)%seg,face=w["face"],support_start=w["start"],
                    required_reach_mm=proj,path_upper_mm=D,raw_shortfall_mm=proj-D,
                    guaranteed_motion_lower_mm=max(0.,proj-D-.01),path_rows=path(w["parent"],int(at)),core_hops=int(hop[at]),core_rest_graph_mm=float(rest_distance[at]))
    outside=required&~old_patch
    old311=next(i for i,w in enumerate(witnesses) if w["face"]==614 and w["start"]==308)
    original=witnesses[old311]
    raw311=float(margin[old311,311])
    # Full graph shortest upper path is no longer limited to the old
    # one-ring feasible patch, so it can only make the lower bound stronger.
    assert raw311>=82.71388872386896-1e-6
    hmax=int(hop[required].max()) if required.any() else 0
    radmax=float(rest_distance[required].max()) if required.any() else 0.
    # Every connected isotropic hop dilation smaller than hmax omits a
    # necessary free row. An arbitrary noncircular chart may contain
    # fewer rows, so the dilation count is NOT a universal minimum.
    hop_domain=hop<=hmax
    weighted_domain=rest_distance<=radmax+1e-9
    info=dict(material_rows=len(old),material_triangles=len(tri),material_edges=len(edges),contact_core_rows=core.tolist(),
              original_patch_rows=len(active),waist_fixed_ids=sorted(waist.tolist()),hem_open_ids=sorted(hem.tolist()),
              support_constraints=len(witnesses),forced_rows=int(required.sum()),force_outside_original_patch=int(outside.sum()),
              original_patch_union_required_count=int((required|old_patch).sum()),
              uncertain_positive_only=int(near_tol.sum()),forced_row_ids=np.flatnonzero(required).tolist(),
              forced_outside_original_patch_ids=np.flatnonzero(outside).tolist(),
              necessary_max_core_hops=hmax,min_isotropic_hop_dilation_rows=int(hop_domain.sum()),
              necessary_min_rest_radius_mm=radmax,min_isotropic_rest_geodesic_dilation_rows=int(weighted_domain.sum()),
              forced_waist_count=int((required&fixed_waist).sum()),forced_waist_ids=np.flatnonzero(required&fixed_waist).tolist(),
              closest_waist_to_obstruction=one(int(waist[np.argmax(raw[waist])])),
              forced_hem_count=int(required[hem].sum()),forced_by_chart_row=[int(required[i:i+seg].sum()) for i in range(0,len(old),seg)],
              original_witness_308_to_311=dict(face=614,source=308,target=311,
                   prior_restricted_graph_shortfall_mm=82.71388872386896,full_graph_shortfall_mm=raw311,
                   full_graph_path=path(original["parent"],311)),
              strongest_overall=one(int(np.argmax(raw))),
              strongest_outside=one(int(np.argmax(np.where(outside,raw,-np.inf)))) if outside.any() else None,
              farthest_required_hop=one(int(np.argmax(np.where(required,hop,-np.inf)))) if required.any() else None,
              farthest_required_rest=one(int(np.argmax(np.where(required,rest_distance,-np.inf)))) if required.any() else None,
              rows=[one(int(i)) for i in np.flatnonzero(required)])
    print(json.dumps(info,allow_nan=False),flush=True)
    if (required&fixed_waist).any():
        raise SystemExit("HOLD: fixed waist contradicts this global half-space/edge-bound model")
    print("NECESSARY DOMAIN ONLY: absence of a waist contradiction does not imply feasible contact",flush=True)
    return info

def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified pack required")
    m.use_diagnostic_acceleration()
    e=q.get_actual(a);measure(e,a)

if __name__=="__main__":main()
