"""Read-only linear blink failure audit on the actor-matched ocular bind.

Compares the existing baked blink and one previously studied *unamplified*
official symmetric WINK semantic sample. No change to runtime, assets, eye
movement, any geometry outside actual source support, or production timing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from collections import Counter

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / p) for p in ("tools", "blender", "tests")]
from export_gnm import _load_gnm
from lib.gnm_io import load_gnm_asset, actor_eye_asset, apply_morphs
from lib.motion import evaluate_animation, solve_pose, blink_amount
from lib.lbs import linear_blend_skin
from lib.scene import load_scene
from test_face_relief import _perspective, _depth_region, projected_aperture
from gnm.shape import semantic_sampler


def load_semantic(model, decoder):
    if hashlib.sha256(decoder.read_bytes()).hexdigest() != "c49f8c409bb179ead7765aaea1606eaf3b7d2220064f8bdfe3db4a1b833eec4a":
        raise ValueError("Use verified official GNM semantic decoder")
    sampler = semantic_sampler.ExpressionSampler.from_custom_file(decoder)
    left = sampler.sample_expression(semantic_sampler.Expression.WINK_LEFT, 96,
                                    rng=np.random.default_rng(63019))[:, :100]
    right = sampler.sample_expression(semantic_sampler.Expression.WINK_RIGHT, 96,
                                     rng=np.random.default_rng(63019))[:, 100:200]
    # Prior diagnostic index 138 = average sample index 42 on both eyes.
    coeff = ((left + right) * .5)[42].astype(np.float64)
    assert np.isfinite(coeff).all() and np.max(np.abs(coeff)) <= 3.
    basis = np.asarray(model.expression_basis[:200])
    delta = (coeff @ (basis[:100] + basis[100:]).reshape(100, -1)).reshape(-1, 3)
    print("official WINK unscaled sample 138", "PC1", float(coeff[1]),
          "max_abs", float(np.max(np.abs(coeff))))
    return delta.astype(np.float32), np.any(basis != 0, axis=(0, 2))


def ratios(base, g, edges, faces):
    edges0 = base[edges[:, 1]] - base[edges[:, 0]]
    edges1 = g[edges[:, 1]] - g[edges[:, 0]]
    length0 = np.linalg.norm(edges0, axis=1)
    lens = np.linalg.norm(edges1, axis=1) / length0
    def area(p):
        t = p[faces].astype(np.float64)
        return np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    areas = area(g) / area(base)
    return lens, areas


def continuous_edge_counterexample(base, peak, edges, sockets, outside):
    """Analytic minimum of ||e_0 + w(e_1-e_0)|| over w in [0,1].

    Any continuous scalar schedule traversing 0 -> 1 traverses these
    collapsed edge configurations, including one not found at frame knots.
    Float64 chord is a diagnostic; actual float32 FK tested at samples.
    """
    e0 = base[edges[:, 1]].astype(np.float64) - base[edges[:, 0]]
    e1 = peak[edges[:, 1]].astype(np.float64) - peak[edges[:, 0]]
    d = e1 - e0
    den = np.einsum("ij,ij->i", d, d)
    w = np.clip(np.divide(-np.einsum("ij,ij->i", e0, d), den,
                          out=np.zeros_like(den), where=den > 0), 0, 1)
    ratio = np.linalg.norm(e0 + d*w[:, None], axis=1) / np.linalg.norm(e0, axis=1)
    bad = ratio < .25
    interior = bad & (w > 0) & (w < 1)
    endpoint = np.linalg.norm(e1, axis=1) / np.linalg.norm(e0, axis=1)
    hidden = interior & (endpoint >= .25)
    label = np.where(sockets[edges].any(1), "socket-touch",
                     np.where(outside[edges].all(1), "outer-only", "other"))
    k = int(np.argmin(ratio))
    witness = (float(w[k]), float(ratio[k]), edges[k])
    return dict(min_ratio=float(ratio.min()), all_bad=int(bad.sum()),
                bad_internal_phase=int(interior.sum()), internal_not_at_peak=int(hidden.sum()),
                groups=dict(Counter(label[bad])),
                worst_phase=float(w[k]), worst_open_edge_mm=float(np.linalg.norm(e0[k])*1000),
                worst_min_edge_mm=float(np.linalg.norm(e0[k])*ratio[k]*1000)), witness


def radial_clearance(g, shell, ids):
    """Actual cornea triangle ray intersections, no sphere approximation to skin."""
    vs = g[shell].astype(np.float64)
    vertices = g[np.unique(shell)].astype(np.float64)
    mean=vertices.mean(0); q=vertices-mean
    center = mean + np.linalg.lstsq(2*q, np.sum(q*q, axis=1)-np.mean(np.sum(q*q, axis=1)), rcond=None)[0]
    e1, e2=vs[:,1]-vs[:,0], vs[:,2]-vs[:,0]
    ray = g[ids].astype(np.float64)-center
    lengths=np.linalg.norm(ray,axis=1); direction=ray/lengths[:,None]
    hx=np.cross(direction[:,None,:],e2[None,:,:]); det=np.einsum("fj,nfj->nf",e1,hx)
    inv=np.divide(1,det,out=np.zeros_like(det),where=np.abs(det)>1e-12)
    tv=center-vs[:,0]; u=np.einsum("fj,nfj->nf",tv,hx)*inv; qv=np.cross(tv,e1)
    v=np.einsum("nj,fj->nf",direction,qv)*inv; t=np.sum(e2*qv,axis=1)[None,:]*inv
    ok=(np.abs(det)>1e-12)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>0)
    rr=np.min(np.where(ok,t,np.inf),axis=1)
    assert np.isfinite(rr).all()
    return lengths-rr, center


def visible_shell(asset, g, base, yaw, factor=2):
    xy,z=_perspective(g,asset["masks"]["head"],yaw,base);xy=xy*factor
    shell=asset["parts"]["cornea"].reshape(-1,3)
    raw=asset["positions"]
    skin=asset["parts"]["skin"].reshape(-1,3)
    result=[]
    for side in (1,-1):
        sh=shell[(raw[shell,0]*side>0).all(1)]
        outline=xy[np.unique(sh)]
        low=np.floor(outline.min(0)-4).astype(int); high=np.ceil(outline.max(0)+4).astype(int)
        width,height=high-low+1
        sd=_depth_region(xy,z,skin,low,int(width),int(height))
        cd=_depth_region(xy,z,sh,low,int(width),int(height))
        visible=cd<sd
        result.append((visible,low))
    return result


def aperture_comparison(ref, now):
    """Image-coordinate upper/lower silhouette motion in shared columns.

    Does not pretend occluded (fully closed) margins can be recovered from
    absent rays. Uses exterior silhouette, not internal socket ring points.
    """
    result=[]
    for (open_mask, origin),(mask, origin2) in zip(ref,now,strict=True):
        np.testing.assert_array_equal(origin, origin2)
        assert open_mask.shape == mask.shape and open_mask.any()
        occupied=np.flatnonzero(open_mask.any(0))
        lo,hi=np.quantile(occupied,[.30,.70])
        central=[x for x in occupied if lo <= x <= hi]
        shift=[]
        for col in central:
            ys0=np.flatnonzero(open_mask[:,col]);ys=np.flatnonzero(mask[:,col])
            # Preserve multiple-run cases as visibility but don't describe
            # their silhouette as a single simple moving margin.
            if not len(ys) or np.any(np.diff(ys)!=1) or np.any(np.diff(ys0)!=1):
                continue
            shift.append((float(ys[0]-ys0[0]),float(ys0[-1]-ys[-1])))
        if shift:
            down, rise=np.median(shift,axis=0)
            motion=[round(float(down),4),round(float(rise),4)]
        else: motion=None
        result.append(dict(visible=int(mask.sum()),
                           fraction=round(float(mask.sum()/open_mask.sum()),6),
                           usable_central_columns=f"{len(shift)}/{len(central)}",
                           upper_down_lower_up_px=motion))
    return result


def strict_local_pairs(g, tri, active, threshold=1e-12):
    """Exact strict nonadjacent segment/interior surface intersections.

    Includes all skin triangles with an active triangle in each pair.
    Closed AABB rejection only. Same strict condition as prior source
    blink self-contact diagnostic; excludes shared-edge/vertex pairs.
    No coplanar or continuous swept collision claim.
    """
    q=g[tri].astype(np.float64)-g[0]
    low,high=q.min(1),q.max(1); ids=np.flatnonzero(active)
    nearby=np.flatnonzero(((low<=high[ids].max(0))&(high>=low[ids].min(0))).all(1))
    pairs=[]
    for i in range(0,len(ids),96):
        aa=ids[i:i+96]
        valid=((low[aa,None]<=high[nearby])&(high[aa,None]>=low[nearby])).all(2)
        ia,ib=np.where(valid)
        ia=aa[ia];ib=nearby[ib]
        keep=(ia!=ib)&(~active[ib]|(ia<ib))
        ia,ib=ia[keep],ib[keep]
        keep=~(tri[ia,:,None]==tri[ib,None,:]).any((1,2))
        ia,ib=ia[keep],ib[keep]
        p,t=q[ia],q[ib]
        def intersect(start,end,target):
            e1,e2=target[:,1]-target[:,0],target[:,2]-target[:,0]
            d=end-start;cross=np.cross(d,e2);det=np.einsum("ij,ij->i",e1,cross)
            valid=np.abs(det)>threshold
            inv=np.divide(1.,det,out=np.zeros_like(det),where=valid)
            off=start-target[:,0];u=np.einsum("ij,ij->i",off,cross)*inv
            cross2=np.cross(off,e1);v=np.einsum("ij,ij->i",d,cross2)*inv
            distance=np.einsum("ij,ij->i",e2,cross2)*inv
            eps=1e-6
            return valid&(u>eps)&(v>eps)&(u+v<1-eps)&(distance>eps)&(distance<1-eps)
        found=np.zeros(len(ia),bool)
        for a,b in ((0,1),(1,2),(2,0)):
            found|=intersect(p[:,a],p[:,b],t)
            found|=intersect(t[:,a],t[:,b],p)
        pairs.extend(zip(np.minimum(ia[found],ib[found]).tolist(),np.maximum(ia[found],ib[found]).tolist()))
    return set(pairs)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--weights",type=Path,required=True)
    ap.add_argument("--decoder",type=Path,required=True)
    ap.add_argument("--asset-dir",type=Path,required=True)
    ap.add_argument("--actor",choices=("neutral","athletic","tall","heavy"),default="athletic")
    ap.add_argument("--gaze",nargs=2,type=float,default=(0.,0.))
    args=ap.parse_args()
    if not all(np.isfinite(x) and abs(x)<=8 for x in args.gaze):
        raise ValueError("Bounded diagnostic gaze only")
    expected={"body.bin":"5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7",
              "body.json":"f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b",
              "rig.json":"2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017",
              "parts.bin":"bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4"}
    for filename, digest in expected.items():
        if hashlib.sha256((args.asset_dir/filename).read_bytes()).hexdigest()!=digest:
            raise ValueError("Use exact verified ocular-pivot pack for this comparison: " + filename)
    source=load_gnm_asset(args.asset_dir)
    assert source["eye_bind"] is not None
    model=_load_gnm(args.weights)
    official, support=load_semantic(model,args.decoder)
    old=source["correctives"]["blink"]
    if np.any(np.any(old!=0,axis=1)&~support):
        raise ValueError("Baked blink leaks outside original official ocular expression support")
    assert np.all(source["masks"]["skin"][support]) and np.all(source["masks"]["head"][support])
    assert not np.any(support&(source["masks"]["eye"]|source["masks"]["cornea"]))
    scene=load_scene(ROOT/"presets"/"athletic_walk.json")
    ch=scene["character"]; state=ch["morphs"].copy()
    if args.actor=="neutral":state={}
    if args.actor=="tall":state.update(height=1.,limb_length=1.)
    if args.actor=="heavy":state.update(weight=.8,belly=.65)
    a=actor_eye_asset(source,state)
    anim={**scene["animation"],"clip":"idle","posture":ch.get("posture"),"gait":ch.get("gait"),"pose":ch.get("pose")}
    pose=evaluate_animation(anim,0.,motion_root=ROOT)
    for name in ("left_eye","right_eye"):
        pose.joint(name).yaw,pose.joint(name).flex=args.gaze
    j,r,local,corr=solve_pose(a,pose)
    assert corr["blink"]==0.
    print("actor",args.actor,"gaze",args.gaze,"actual local euler",
          [local[a["manifest"]["jointNames"].index(n)].tolist() for n in ("left_eye","right_eye")],
          "source support",int(support.sum()),flush=True)
    rest=apply_morphs(a,state,corr)
    def body(p): return linear_blend_skin(p,a["joint_bind"],a["skin_index"],a["skin_weight"],j,r)
    base=body(rest)
    tri=a["parts"]["skin"].reshape(-1,3)
    active=support[tri].any(1); faces=tri[active]
    edges=np.unique(np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1),axis=0)
    sockets=np.asarray(model.vertex_group_mask("eye_sockets"),bool)
    outside=np.asarray(model.vertex_group_mask("skin_exterior"),bool)
    orbital=np.asarray(model.vertex_group_mask("left_orbital_region")|model.vertex_group_mask("right_orbital_region"),bool)
    cornea=a["parts"]["cornea"].reshape(-1,3)
    contacts=[]
    for side in (1,-1):
        shell=cornea[(a["positions"][cornea,0]*side>0).all(1)]
        vv=base[np.unique(shell)]; extent=np.ptp(vv,axis=0); mid=(vv.max(0)+vv.min(0))*.5
        ring=np.flatnonzero(sockets&support&(a["positions"][:,0]*side>0))
        _,center=radial_clearance(base,shell,ring)
        ext=np.flatnonzero(outside&orbital&~sockets&support&(a["positions"][:,0]*side>0)&
                           (np.abs(base[:,0]-mid[0])<extent[0]*.6)&
                           (np.abs(base[:,1]-mid[1])<extent[1]*.6)&(base[:,2]>center[2]))
        # Separate inner source socket geometry from actual exterior.
        ids=np.unique(np.concatenate([ring,ext]))
        clr,_=radial_clearance(base,shell,ids)
        contacts.append((shell,ids,np.minimum(clr,0.)))
    open_vis={angle:visible_shell(a,base,base,angle) for angle in (-15.,0.,15.)}
    open_pair=strict_local_pairs(base,tri,active)
    print("baseline", "skin pairs",len(open_pair),"contact ids",[len(x[1]) for x in contacts],
          "frontal shell", [int(x[0].sum()) for x in open_vis[0.]],
          "affected faces/edges",len(faces),len(edges),flush=True)
    for method,d in (("runtime_baked",old),("official_138_unscaled",official)):
        peak=body(rest+d)
        assert np.array_equal(peak[~support],base[~support])
        analytic,witness=continuous_edge_counterexample(base,peak,edges,sockets,outside)
        w,expected_ratio,wedge=witness
        actual_w=body(rest+d*np.float32(w))
        actual_ratio=np.linalg.norm(actual_w[wedge[1]]-actual_w[wedge[0]])/np.linalg.norm(base[wedge[1]]-base[wedge[0]])
        assert abs(float(actual_ratio)-expected_ratio)<.002
        analytic["actual_float32_witness_ratio"]=float(actual_ratio)
        print(method,"CONTINUOUS_EDGE",json.dumps(analytic,sort_keys=True),flush=True)
        for w in (.25,.5,.75,1.):
            g=body(rest+d*np.float32(w))
            assert np.array_equal(g[~support],base[~support])
            lens,areas=ratios(base,g,edges,faces)
            marks=[]
            for shell,ids,floor in contacts:
                clearance,_=radial_clearance(g,shell,ids); deficit=floor-clearance
                ext=~sockets[ids]
                marks.append(dict(new_deficit_over_point2mm=int((deficit>.0002).sum()),
                                  exterior_new_deficit_over_point2mm=int(((deficit>.0002)&ext).sum()),
                                  max_deficit_mm=round(float(np.maximum(deficit,0).max()*1000),6)))
            vis=aperture_comparison(open_vis[0.],visible_shell(a,g,base,0.))
            result=dict(phase=w,edge_min=float(lens.min()),edge_below_quarter=int((lens<.25).sum()),
                        edge_above_two=int((lens>2).sum()),area_min=float(areas.min()),
                        area_below_point15=int((areas<.15).sum()),area_above_three=int((areas>3).sum()),
                        cornea_contact=marks,frontal_shell=vis)
            if w in (.5,1.):
                current=strict_local_pairs(g,tri,active)
                result["new_strict_skin_pairs"]=len(current-open_pair)
                result["strict_skin_pairs"]=len(current)
            if w==1.:
                result["peak_views"]={str(aa):aperture_comparison(open_vis[aa],visible_shell(a,g,base,aa))
                                      for aa in (-15.,15.)}
                result["peak_real_iris_sclera"]=projected_aperture(a,g,0.,reference=base)
            print(method,json.dumps(result,sort_keys=True),flush=True)
    # Inspect existing scalar time function without changing it.
    t=np.linspace(3.22,3.4,1801)
    y=np.array([blink_amount(x) for x in t]); im=int(np.argmax(y))
    print("runtime scalar close/open ms",round(1000*(t[im]-t[0]),6),
          round(1000*(t[-1]-t[im]),6),"samples at amount >= .999",int((y>=.999).sum()))
    print("HOLD: no anatomy or runtime changes; timing retiming cannot remove linear geometry collapse.")


if __name__=="__main__":
    main()
