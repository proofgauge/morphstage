"""One coherent two-eye tangent-field candidate at the observed worst key.
Point/face-probe grids are a diagnosis, not multiple mesh acceptance trials.
Exactly one complete mesh is then evaluated by the previous finite gates.
"""
from __future__ import annotations
from pathlib import Path
from unittest.mock import patch
from heapq import heappush,heappop
import hashlib,json,math,time
import numpy as np
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
OBS_BLOB="244424c303a982cf67dccd09693f03f365611d64"
EARLIER_BLOB="50bc05b97c79e846804110d5b3b26206c94c71a2"
BOUND=.0005
STEP=.00005
PATCH=.002
def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
def local_weights(c,D,S,side):
    n=len(D["passive"]);sk=c["sk"];w0=np.zeros(n);w0[S[side]["ids"]]=S[side]["w"];elig=w0>0
    faces=np.array(sorted(set().union(*(D["sets"][side,s,k] for s in (0,1) for k in (0,1)))),int)
    seeds=np.unique(sk[faces]);active=seeds[elig[seeds]]
    if not len(active):raise ValueError("No movable seed corners")
    e=np.unique(np.sort(np.concatenate([sk[:,[0,1]],sk[:,[1,2]],sk[:,[2,0]]]),axis=1),axis=0)
    e=e[elig[e].all(1)];rest=c["rest"].astype(np.float64)
    adj={int(i):[] for i in np.flatnonzero(elig)}
    for i,j in e:
        l=float(np.linalg.norm(rest[i]-rest[j]));assert l>0
        adj[int(i)].append((int(j),l));adj[int(j)].append((int(i),l))
    d=np.full(n,np.inf);h=[]
    for i in active:d[i]=0.;heappush(h,(0.,int(i)))
    while h:
        u,k=heappop(h)
        if u!=d[k]:continue
        for j,l in adj[k]:
            v=u+l
            if v<d[j]:d[j]=v;heappush(h,(v,j))
    # Keep the old 2mm boundary and canthal feather exactly; use the
    # additional 2mm geodesic local extent for the joint residual patches.
    w=w0*smooth(1.-d/PATCH)
    assert np.all(w[~elig]==0) and not np.any(w[S[side]["anchors"]]) and not np.any(w[S[side]["bound"]])
    return w,seeds,np.flatnonzero(w>0),faces
def basis(c,D,ids,ctr):
    q=D["passive"][ids].astype(np.float64)-ctr;r=np.linalg.norm(q,axis=1);n=q/r[:,None]
    frame=D["Rh"][c["head"]].astype(np.float64);u=frame[:,0]-n*(n@frame[:,0])[:,None]
    l=np.linalg.norm(u,axis=1)
    if np.any(l<.1):raise ValueError("Unexpected degenerate tangent basis")
    u/=l[:,None];v=np.cross(n,u);assert np.all((v@frame[:,1])>0)
    return r,n,u,v
def positions(c,D,ids,ctr,ray,w,grid):
    from observe_gaze_two_shell import radial
    r,n,u,v=basis(c,D,ids,ctr);old=radial(ray,ctr,D["passive"][ids])
    delta=(grid[:,0,None,None]*u[None]+grid[:,1,None,None]*v[None])*w[ids][None,:,None]
    q=n[None]+delta/r[None,:,None];q/=np.linalg.norm(q,axis=-1,keepdims=True)
    rr=ray.radii(q.reshape(-1,3)).reshape(q.shape[:2])+old[None]
    if not np.isfinite(rr).all() or (rr<=0).any():raise ValueError("Missing outer shell first hit")
    res=ctr+rr[:,:,None]*q
    # Exact fixed anchors even during numerical probe.
    res[:,w[ids]==0]=D["passive"][ids[w[ids]==0]].astype(np.float64)
    tangent=r[None]*np.linalg.norm(q-n[None],axis=2)
    assert tangent.max()<=BOUND+1e-10
    return res,tangent
def select_field(c,D,S,side,g0):
    from observe_gaze_two_shell import BARY,radial
    sk=c["sk"];w,seeds,ids,faces=local_weights(c,D,S,side)
    outer=c["subsets"][side][0];ctr=c["fit_center"](D["original"][np.unique(outer)])
    ctr0=c["fit_center"](D["ref"][np.unique(outer)]);ctri=c["fit_center"](g0[np.unique(outer)])
    ray=c["ray"](ctr,D["original"][outer])
    ticks=np.arange(-10,11,dtype=np.float64)*STEP
    grid=np.array([(x,y) for x in ticks for y in ticks if math.hypot(x,y)<=BOUND+1e-12])
    res,tangent=positions(c,D,seeds,ctr,ray,w,grid)
    all_def=[];per_seed_def=np.zeros((len(grid),len(seeds)));per_shell=[]
    for shell,eye_faces in enumerate(c["subsets"][side]):
        residual=np.array(sorted(D["sets"][side,shell,0]|D["sets"][side,shell,1]),int)
        if not len(residual):continue
        fs=sk[residual];ii=np.searchsorted(seeds,fs);assert np.array_equal(seeds[ii],fs)
        prior=c["ray"](ctr0,D["ref"][eye_faces]);initial=c["ray"](ctri,g0[eye_faces])
        act=c["ray"](ctr,D["original"][eye_faces])
        p0=np.einsum("ij,fjk->fik",BARY,D["ref"][fs].astype(np.float64))
        pi=np.einsum("ij,fjk->fik",BARY,g0[fs].astype(np.float64))
        # Keep both old geometric reference floors. This is a radial
        # constraint surrogate on seven probes, not a volumetric claim
        # for the open optical interior, nor the finite acceptance test.
        floor=np.maximum(np.minimum(radial(prior,ctr0,p0),0.),np.minimum(radial(initial,ctri,pi),0.))
        pp=np.einsum("ij,gfjk->gfik",BARY,res[:,ii,:])
        vv=(pp-ctr).reshape(-1,3)
        r=act.radii(vv).reshape(pp.shape[:-1]);ds=np.linalg.norm(pp-ctr,axis=-1)-r
        df=np.maximum(0.,floor[None]-ds)
        if not np.isfinite(df).all():raise ValueError("Missing finite inner coverage at a tested point")
        for f in range(len(ii)):
            for corner,k in enumerate(ii[f]):
                per_seed_def[:,k]=np.maximum(per_seed_def[:,k],df[:,f,corner])
        all_def.append(df.reshape(len(grid),-1))
        per_shell.append(dict(shell=shell,faces=len(fs),point_count=7*len(fs),worst_zero_grid_mm=float(df[np.argmin(np.linalg.norm(grid,axis=1))].max()*1000),
            independent_sampled_probes_feasible=int((df.min(0)==0).sum())))
    df=np.concatenate(all_def,axis=1);worst=df.max(1);total=df.sum(1);norm=np.linalg.norm(grid,axis=1)
    z=int(np.argmin(norm));ranks=np.lexsort((grid[:,1],grid[:,0],norm,total,worst));k=int(ranks[0])
    # Pure point/grid feasibility, a common tangent vector needs to satisfy
    # all seeds/probes. Independent vertex feasibility is necessary but
    # not sufficient for a compatible connected finite mesh.
    print("JOINT_LID_POINT_AND_FACE_PROBES",json.dumps(dict(side=side,all_residual_faces=len(faces),unique_seed_vertices=len(seeds),
        positive_seed_vertices=int((w[seeds]>0).sum()),all_candidate_vertices=len(ids),grid_count=len(grid),
        independently_feasible_vertices=int((per_seed_def.min(0)==0).sum()),
        independently_infeasible_vertices=int((per_seed_def.min(0)>0).sum()),
        independent_worst_vertex_deficit_after_grid_mm=float(per_seed_def.min(0).max()*1000),
        common_vertex_zero_deficit_samples=int((per_seed_def.max(1)==0).sum()),
        all_face_probe_zero_deficit_samples=int((worst==0).sum()),
        worst_zero_grid_mm=float(worst[z]*1000),best_joint_deficit_mm=float(worst[k]*1000),
        selected_common_vector_mm=(grid[k]*1000).tolist(),selected_common_norm_mm=float(norm[k]*1000),
        sampled_probes=len(df[z]),per_shell=per_shell,not_continuous_proof=True,one_mesh_later=True),sort_keys=True),flush=True)
    # One field will be reconstructed on the actual source patch. No
    # second mesh if point or exact finite checks fail.
    return ids,w,ctr,ray,grid[k],dict(joint_zero=int((worst==0).sum()),corner_zero=int((per_seed_def.max(1)==0).sum()))
def fixed_shape_violations(c,D,allpatch):
    sk=c["sk"];e=np.unique(np.sort(np.concatenate([sk[:,[0,1]],sk[:,[1,2]],sk[:,[2,0]]]),axis=1),axis=0)
    orig=D["original"].astype(np.float64);base=D["passive"].astype(np.float64)
    z=np.linalg.norm(orig[e[:,1]]-orig[e[:,0]],axis=1)
    zz=np.linalg.norm(base[e[:,1]]-base[e[:,0]],axis=1);valid=z>0
    ratio=np.divide(zz,z,out=np.ones_like(z),where=valid)
    bad=valid&((ratio<.8)|(ratio>1.25))
    immutable=bad&~allpatch[e].any(1)
    print("JOINT_LID_TIGHT_EDGE_SUPPORT",json.dumps(dict(prior_tight_edge_violations=int(bad.sum()),
        immutable_tight_edge_violations=int(immutable.sum()),immutable_ratios=ratio[immutable].tolist(),
        immutable_source_edges=e[immutable].tolist(),strict_existing_gate_unchanged=True),sort_keys=True),flush=True)
def main():
    st=time.perf_counter()
    if blob((Path(__file__).parent/"observe_joint_lid_constraints.py").read_bytes())!=OBS_BLOB:raise ValueError("Unexpected prior nine-key observer")
    if blob((Path(__file__).parent/"observe_gaze_two_shell.py").read_bytes())!=EARLIER_BLOB:raise ValueError("Unexpected exact shell helper")
    from observe_joint_lid_constraints import main as observe,newfaces
    args,c,S,movable,deform,worst,D=observe()
    assert abs(worst["t"]-.147)<1e-9 and worst["residual_face_shell_union"]==19
    if worst["fully_fixed"] or worst["immutable_strict_edges"] or worst["closed_mixed_sign_faces"]:
        raise ValueError("Fixed-support necessary condition already falsified; do not try a mesh")
    from check_gaze_lid_follow import shape,selfpairs,summarize
    from observe_gaze_two_shell import radial
    _,j0,R0,_,_,_=c["full"][min(c["full"])];g0=c["skinning"](j0,R0)
    fields=[select_field(c,D,S,i,g0) for i in (0,1)]
    allpatch=np.zeros(len(g0),bool);new=D["passive"].copy();motion=[]
    for i,(ids,w,ctr,ray,vec,result) in enumerate(fields):
        assert not allpatch[ids].any();allpatch[ids]=True
        q,tangent=positions(c,D,ids,ctr,ray,w,vec[None])
        new[ids]=q[0].astype(np.float32)
        st0=radial(ray,ctr,D["passive"][ids]);st1=radial(ray,ctr,new[ids])
        motion.append(dict(side=i,max_outer_standoff_error_mm=float(np.abs(st0-st1).max()*1000),
            max_tangent_mm=float(tangent.max()*1000),max_euclidean_mm=float(np.linalg.norm(new[ids].astype(np.float64)-D["passive"][ids],axis=1).max()*1000)))
    assert np.array_equal(new[~allpatch],D["passive"][~allpatch]) and np.array_equal(new[~movable],D["original"][~movable])
    assert np.array_equal(new[~c["nonocular"]],D["original"][~c["nonocular"]])
    fixed_shape_violations(c,D,allpatch)
    P,clear=c["contacts"](new);Q=D["Q"];P0=D["P0"];sets=[]
    for side in (0,1):
        for shell in (0,1):
            for sens in (0,1):
                old=D["sets"][side,shell,sens];cur=newfaces(c,P,Q,P0,side,shell,sens)
                sets.append(dict(side=side,shell=shell,sensitivity=sens,old=len(old),new=len(cur),removed=len(old-cur),added=len(cur-old),remain=len(cur&old)))
    oldS=summarize(c,D["P"],Q,P0,D["clear"],D["refclear"],D["initialclear"])
    newS=summarize(c,P,Q,P0,clear,D["refclear"],D["initialclear"])
    simple=lambda x:{k:v for k,v in x.items() if k!="metrics"}
    localshape=shape(c,D["passive"],new,allpatch);globalshape=shape(c,D["original"],new,movable)
    pair0=selfpairs(c,D["original"],movable[c["sk"]].any(1));pair1=selfpairs(c,new,movable[c["sk"]].any(1))
    selfdelta=[len(b-a) for a,b in zip(pair0,pair1)]
    character=c["character"];plant=c["plant"]
    with patch.object(character,"get_asset",lambda:c["a0"]),patch.object(character,"evaluate_animation",lambda *aa,**kk:c["clone_pose"](D["p"])),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
        e=character.evaluate_character(c["s"],D["key"])
    assert np.array_equal(e["body"],D["original"]) and np.array_equal(e["joints"],D["j"])
    irmin=1.;pmin=1.;scl=[];ap=True
    for yaw in (0.,-15.,15.):
        v=c["vis"]["projected_aperture"](c["a"],new,yaw,new);pp=c["pupil_visibility"](new,yaw)
        irmin=min(irmin,v["left_fraction"],v["right_fraction"]);pmin=min(pmin,*pp);scl.append(v["sclera"])
        ap=ap and min(v["left_fraction"],v["right_fraction"])>.45 and v["sclera"]>100 and min(pp)>.5
    print("JOINT_LID_ONE_ACTUAL_MESH",json.dumps(dict(t=D["key"],old=simple(oldS),new=simple(newS),exact_identity_sets=sets,
        movement=motion,localshape=localshape,globalshape=globalshape,skin_new_self_pairs_strict_sensitive=selfdelta,
        old_aperture_gate=ap,iris_fraction_min=irmin,pupil_fraction_min=pmin,sclera_pixels_min=min(scl),
        ocular_and_all_other_vertices_exact=True,new_shape_patch_only=True,actual_runtime_readback=True,
        full_acceptance=False,single_complete_mesh_evaluated=True,elapsed_s=time.perf_counter()-st),sort_keys=True),flush=True)
if __name__=="__main__":main()
