"""One local tangential slide feasibility probe for three worst prior faces.
Grid evaluates only angular point feasibility, then exactly ONE actual mesh.
No radial gain, eye/target changes, shape or contact threshold relaxation.
"""
from __future__ import annotations
from heapq import heappush,heappop
import hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
from observe_gaze_two_shell import setup,fixture,roles,topology,radial,TANGENT_BOUND_M,blob

PATCH_M=.002  # ours, local support radius
BOUNDARY_FEATHER_M=.001 # ours, protected old source support boundary
STEP_M=.00005 # fixed sampled point feasibility spacing (50um)
SHAPE_DRIVER_BLOB="a72dcbc661157e1ac4acee71393b01e0f26059ec"

def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)

def dijkstra(adj,seeds,n):
    d=np.full(n,np.inf);h=[]
    for k in seeds:d[k]=0.;heappush(h,(0.,int(k)))
    while h:
        g,k=heappop(h)
        if g!=d[k]:continue
        for j,w in adj[k]:
            u=g+w
            if u<d[j]:d[j]=u;heappush(h,(u,j))
    return d

def patch_support(c,D):
    n=len(D["ref"]);sk=c["sk"];rest=c["rest"].astype(np.float64)
    side=c["xyz"][:,0]<0;elig=(D["weights"]==1.)&side
    seeds=np.unique(sk[D["chosen"]])
    assert np.all(elig[seeds])
    edges=np.unique(np.sort(np.concatenate([sk[:,[0,1]],sk[:,[1,2]],sk[:,[2,0]]]),axis=1),axis=0)
    e=edges[elig[edges].all(1)];adj={int(i):[] for i in np.flatnonzero(elig)}
    for i,j in e:
        l=float(np.linalg.norm(rest[i]-rest[j]))
        if l<=0:raise ValueError("Degenerate local edge")
        adj[int(i)].append((int(j),l));adj[int(j)].append((int(i),l))
    mix=elig[sk].any(1)&~elig[sk].all(1);bound=np.unique(sk[mix][elig[sk[mix]]])
    ds=dijkstra(adj,seeds,n);db=dijkstra(adj,bound,n)
    w=np.zeros(n,np.float64);w[elig]=smooth(1.-ds[elig]/PATCH_M)*smooth(db[elig]/BOUNDARY_FEATHER_M)
    assert np.all(w[~elig]==0) and np.all(w[bound]==0)
    ids=np.flatnonzero(w>0)
    if not len(ids):raise ValueError("No permissible local slide support")
    return ids,seeds,w

def basis(D,c,ids):
    q=D["passive"][ids].astype(np.float64)-D["c1"];r=np.linalg.norm(q,axis=1);n=q/r[:,None]
    R=D["Rh"][c["head"]].astype(np.float64);u=R[:,0]-n*(n@R[:,0])[:,None]
    l=np.linalg.norm(u,axis=1)
    if np.any(l<.1):raise ValueError("Degenerate local tangent direction")
    u/=l[:,None];v=np.cross(n,u)
    assert np.all((v@R[:,1])>0)
    return r,n,u,v

def directions(coords,w,grid):
    r,n,u,v=coords;a=grid[:,0,None,None];b=grid[:,1,None,None]
    delta=(a*u[None]+b*v[None])*w[None,:,None]
    z=n[None]+delta/r[None,:,None]
    return z/np.linalg.norm(z,axis=-1,keepdims=True)

def sample_feasibility(c,D,seeds,w):
    co=basis(D,c,seeds)
    # Desired signed original cornea offset fixed; the prior candidate
    # already preserves it at these full-weight vertices.
    old_outer=radial(D["oo0"],D["c0"],D["ref"][seeds])
    old_inner=radial(D["io0"],D["c0"],D["ref"][seeds])
    floor=np.minimum(old_inner,0.) # don't require fixing previously embedded
    # Grid samples tangent *coordinates* only, not edited meshes, and no
    # measured human dynamic claim. One resulting vector will be applied.
    ticks=np.arange(-10,11,dtype=np.float64)*STEP_M
    grid=np.array([(x,y) for x in ticks for y in ticks if math.hypot(x,y)<=TANGENT_BOUND_M+1e-12])
    U=directions(co,w[seeds],grid)
    r0=D["oo1"].radii(U.reshape(-1,3)).reshape(U.shape[:2]);r1=D["io1"].radii(U.reshape(-1,3)).reshape(U.shape[:2])
    valid=np.isfinite(r0)&np.isfinite(r1)
    gap=r0-r1+old_outer[None,:] # radial first-hit surrogate ONLY for open inner
    gap=np.where(valid,gap,-np.inf)
    deficit=np.maximum(0,floor[None,:]-gap)
    finite=np.isfinite(deficit).all(1)
    if not np.any(finite):raise ValueError("No finite sampled local direction")
    worst=np.max(deficit,axis=1);total=np.sum(deficit,axis=1);norm=np.linalg.norm(grid,axis=1)
    # One deterministic minimum-violation, then minimum shift solution.
    order=np.lexsort((grid[:,1],grid[:,0],norm,total,worst))
    idx=int(order[0])
    near0=np.flatnonzero(norm==0);assert len(near0)==1
    j=int(near0[0])
    result=dict(grid_points=len(grid),finite_points=int(finite.sum()),selected_vertices=len(seeds),
       old_inner_min_mm=float(old_inner.min()*1000),old_desired_outer_min_mm=float(old_outer.min()*1000),
       original_passive_worst_radial_inner_deficit_mm=float(worst[j]*1000),
       best_sampled_worst_radial_inner_deficit_mm=float(worst[idx]*1000),
       sampled_joint_zero_deficit=int(np.sum(worst==0)),individual_sample_feasible=int(np.sum(np.max(gap,axis=0)>=floor)),
       selected_slide_mm=(grid[idx]*1000).tolist(),selected_slide_norm_mm=float(norm[idx]*1000),
       selected_weights=w[seeds].tolist(),one_actual_mesh_only=True,
       baseline_seed_clearance_mm=(gap[j]*1000).tolist(),selected_seed_clearance_mm=(gap[idx]*1000).tolist())
    print("TWO_SHELL_POINT_FEASIBILITY",json.dumps(result,sort_keys=True),flush=True)
    return grid[idx],result

def apply_one(c,D,ids,w,shift):
    # Only surface sliding on the already evaluated outer signed offset.
    g=D["passive"];old=radial(D["oo0"],D["c0"],D["ref"][ids])
    rd=basis(D,c,ids);d=directions(rd,w[ids],shift[None])[0]
    dr=D["oo1"].radii(d)
    if not np.isfinite(dr).all():raise ValueError("Missing actual outer shell")
    q=g.copy()
    rr=old+dr
    if np.any(rr<=0):raise ValueError("Invalid requested outer standoff")
    q[ids]=(D["c1"]+rr[:,None]*d).astype(np.float32)
    # Tangential command is bounded at every vertex. The radial motion
    # caused by following the measured surface is separate, not a gain.
    m=np.zeros(len(g),bool);m[ids]=True
    assert np.array_equal(q[~m],g[~m]) and np.array_equal(q[~c["nonocular"]],D["original"][~c["nonocular"]])
    err=np.abs(radial(D["oo1"],D["c1"],q[ids])-old)
    tang=rd[0]*np.linalg.norm(d-rd[1],axis=1)
    assert tang.max()<=TANGENT_BOUND_M+1e-10
    return q,m,dict(max_outer_standoff_error_mm=float(err.max()*1000),
        max_tangent_command_realized_mm=float(tang.max()*1000),
        max_euclidean_motion_mm=float(np.linalg.norm(q[ids].astype(np.float64)-g[ids],axis=1).max()*1000))

def main():
    st=time.perf_counter();args,c,S,movable,deform=setup();D=fixture(c,S,deform)
    # Source boundary of open optical interior, no invented posterior anatomy.
    for side,(_,f) in enumerate(c["subsets"]):
        e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);u,n=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
        b=np.unique(u[n==1]);r=D["original"][b].astype(np.float64)-c["fit_center"](D["original"][np.unique(c["subsets"][side][0])])
        # world Z at this almost-neutral head pose, no anatomical boundary assignment.
        print("TWO_SHELL_INNER_BOUNDARY",side,json.dumps(dict(vertices=len(b),sclera_vertices=int(c["mask"]("scleras")[b].sum()),
            iris_vertices=int(c["mask"]("irises")[b].sum()),pupil_vertices=int(c["mask"]("pupils")[b].sum()),
            relative_world_z_range_mm=[float(r[:,2].min()*1000),float(r[:,2].max()*1000)]),sort_keys=True),flush=True)
    ids,seeds,w=patch_support(c,D)
    print("TWO_SHELL_PATCH",json.dumps(dict(selected_face_ids=D["chosen"].tolist(),seed_vertices=len(seeds),
        patch_vertices=len(ids),seed_pos_weight=int((w[seeds]>0).sum()),outside_prior_full_weight=0,bound_mm=TANGENT_BOUND_M*1000,
        patch_radius_mm=PATCH_M*1000,grid_step_mm=STEP_M*1000),sort_keys=True),flush=True)
    shift,feas=sample_feasibility(c,D,seeds,w)
    g,local,motion=apply_one(c,D,ids,w,shift)
    # Exact pre-existing shape and finite skin-self-contact predicates.
    p=args.lid_context.parent/"check_gaze_lid_follow.py"
    if blob(p.read_bytes())!=SHAPE_DRIVER_BLOB:raise ValueError("Unexpected prior lid shape test source")
    from check_gaze_lid_follow import shape,selfpairs,summarize
    # Source-only old predicate references, no contact thresholds changed.
    old=summarize(c,D["P"],D["Q"],D["P0"],D["clear"],D["refclear"],D["initialclear"])
    P,clear=c["contacts"](g);new=summarize(c,P,D["Q"],D["P0"],clear,D["refclear"],D["initialclear"])
    side=D["side"];hit=c["hitset"](P[side][1][0]);base0=c["hitset"](D["Q"][side][1][0]);base1=c["hitset"](D["P0"][side][1][0])
    remains=(hit-base0)|(hit-base1)
    oldself=selfpairs(c,D["passive"],local[c["sk"]].any(1))
    newself=selfpairs(c,g,local[c["sk"]].any(1))
    self_delta=[len(x-y) for x,y in zip(newself,oldself)]
    localshape=shape(c,D["passive"],g,local);globalshape=shape(c,D["original"],g,movable)
    irmin=1.;pmin=1.;scl=[]
    for yaw in (0.,-15.,15.):
        v=c["vis"]["projected_aperture"](c["a"],g,yaw,g)
        pp=c["pupil_visibility"](g,yaw);irmin=min(irmin,v["left_fraction"],v["right_fraction"])
        pmin=min(pmin,*pp);scl.append(v["sclera"])
    def sm(x):return {k:v for k,v in x.items() if k!="metrics"}
    print("TWO_SHELL_ONE_MESH_RESULT",json.dumps(dict(**motion,original_passive=sm(old),local_candidate=sm(new),
        selected_before=3,selected_after=int(np.isin(D["chosen"],list(remains)).sum()),
        other_new_inner_faces=int(len(remains-set(D["chosen"].tolist()))),new_self_pairs_strict_sensitive=self_delta,
        local_shape=localshape,global_prior_shape=globalshape,iris_fraction_min=irmin,pupil_fraction_min=pmin,sclera_pixels_min=min(scl),
        ocular_and_all_other_patch_vertices_bytes_exact=True,
        full_gaze_acceptance=False,one_pose_local_only=True,elapsed_s=time.perf_counter()-st),sort_keys=True),flush=True)
if __name__=="__main__":main()
