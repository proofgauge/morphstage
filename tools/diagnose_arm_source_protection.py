"""Read-only arm source preservation experiment, independent of motion changes."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools")]
from lib.gnm_io import load_gnm_asset,apply_morphs,BIPOLAR
from lib.lbs import recompute_normals
from lib.scene import load_scene
from export_gnm import _load_gnm,_eval,morph_identity,MORPH_NAMES
from arm_source_contact import strict_skin_pairs,face_categories

def arm_weight(model, asset):
    names=list(map(str,model.joint_names))
    ids=[i for i,k in enumerate(names) if any(k.startswith(side+"_hand") or k in (side+"_arm",side+"_elbow") for side in ("left","right"))]
    w=np.asarray(model.skinning_weights,dtype=np.float32).T[:,ids].sum(1)
    x=np.clip((w-.20)/(.85-.20),0,1)
    alpha=(x*x*(3-2*x)).astype(np.float32)
    alpha[~asset["masks"]["skin"]|asset["masks"]["head"]]=0.
    core=np.asarray(model.vertex_group_mask("left_hand")|model.vertex_group_mask("right_hand")|
                    model.vertex_group_mask("left_forearm")|model.vertex_group_mask("right_forearm"),bool)
    if not np.all(alpha[core]==1.):raise ValueError("Official hand/forearm source group must be fully protected")
    if np.any(alpha[asset["masks"]["head"]]):raise ValueError("Arm mask leaks into protected head")
    return alpha,core

def rigid_slouch(vertices):
    result=vertices.copy();y=vertices[:,1]-1.05;z=vertices[:,2]
    c,s=np.cos(.28),np.sin(.28)
    result[:,1]=1.05+y*c-z*s;result[:,2]=y*s+z*c
    return result

def protected(old,target,weight):
    out=old.copy();transition=(weight>0)&(weight<1);core=weight==1
    out[core]=target[core]
    out[transition]=old[transition]+(target[transition]-old[transition])*weight[transition,None]
    if not np.array_equal(out[weight==0],old[weight==0]):raise ValueError("Non-arm bytes changed")
    return out

def prepare_candidates(model,asset):
    alpha,core=arm_weight(model,asset)
    raw0=_eval(model,identity=np.zeros(model.identity_dim,np.float32))
    basis=protected(asset["positions"],raw0,alpha)
    normals=protected(asset["normals"],recompute_normals(basis,asset["indices"]),np.where(alpha>0,1.,0.))
    raw_delta={}
    for name in MORPH_NAMES:
        ident,expr=morph_identity(model,name,1.)
        ev=_eval(model,identity=ident,expression=expr)
        raw_delta[name]=(ev-raw0).astype(np.float32)
    A={}
    for name in MORPH_NAMES:
        A[name]=asset["morphs"][name] if name=="posture_slouch" else protected(asset["morphs"][name],raw_delta[name],alpha)
    B={**A,"posture_slouch":protected(asset["morphs"]["posture_slouch"],rigid_slouch(raw0)-raw0,alpha)}
    a={**asset,"positions":basis,"normals":normals,"morphs":A}
    b={**asset,"positions":basis,"normals":normals,"morphs":B}
    for item in (a,b):
        assert item["correctives"] is asset["correctives"] and item["anatomy"] is asset["anatomy"]
        assert item["joint_bind"] is asset["joint_bind"] and item["parts"] is asset["parts"]
        for key in ("positions","normals"):assert np.array_equal(item[key][alpha==0],asset[key][alpha==0])
        for name in MORPH_NAMES:assert np.array_equal(item["morphs"][name][alpha==0],asset["morphs"][name][alpha==0])
    print("ARM source alpha support",int(np.count_nonzero(alpha)),"full",int(np.count_nonzero(alpha==1)),"transition",int(np.count_nonzero((alpha>0)&(alpha<1))),
          "official hand+forearm fully protected",int(np.count_nonzero(core)),"outside bytes exact on base/normal/all20 morphs/10 correctives",flush=True)
    return a,b,alpha

def prepare_poisson_candidate(model, asset, band_m=.09):
    """Return the C view: raw-frame harmonic residual on fixed source topology.

    Exactly the same linear local smoothing operator is applied to neutral
    positions and every morph endpoint, NOT fitted separately per character
    or pose. The mask's non-arm support is never expanded. No runtime bones,
    correctives, anatomy, or topology are changed.
    """
    import heapq

    if not .02 <= band_m <= .15:
        raise ValueError("Use only an explicitly bounded shoulder transition")
    alpha, official_core = arm_weight(model, asset)
    active = alpha > 0
    raw = _eval(model, identity=np.zeros(model.identity_dim, np.float32))
    tri = asset["parts"]["skin"].reshape(-1, 3)
    edges = np.unique(np.sort(np.concatenate((tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]])), axis=1), axis=0)
    distance = np.full(len(active), np.inf)
    adj = [[] for _ in active]
    weighted_adj = [[] for _ in active]
    queue = []
    for i, j in edges:
        length = float(np.linalg.norm(raw[i] - raw[j]))
        weight = 1. / max(length, 1e-6)
        weighted_adj[i].append((int(j), weight))
        weighted_adj[j].append((int(i), weight))
        if active[i] and active[j]:
            adj[i].append((int(j), length))
            adj[j].append((int(i), length))
        elif active[i] and not active[j] and length < distance[i]:
            distance[i] = length
            heapq.heappush(queue, (length, int(i)))
        elif active[j] and not active[i] and length < distance[j]:
            distance[j] = length
            heapq.heappush(queue, (length, int(j)))
    while queue:
        dist, i = heapq.heappop(queue)
        if dist != distance[i]:
            continue
        for j, length in adj[i]:
            value = dist + length
            if value < distance[j]:
                distance[j] = value
                heapq.heappush(queue, (value, j))
    if not np.isfinite(distance[active]).all() or np.min(distance[official_core]) < band_m:
        raise ValueError("Source transition is not separated from official hand/forearm")
    fixed = active & (distance >= band_m)
    transition = active & ~fixed
    unknown = np.flatnonzero(transition)
    capacity = max(len(weighted_adj[i]) for i in unknown)
    neighbors = np.zeros((len(unknown), capacity), dtype=int)
    weights = np.zeros((len(unknown), capacity), dtype=np.float64)
    for row, i in enumerate(unknown):
        for column, (j, weight) in enumerate(weighted_adj[i]):
            neighbors[row, column] = j
            weights[row, column] = weight
    weights /= weights.sum(axis=1, keepdims=True)
    ramp = np.clip(distance[unknown] / band_m, 0., 1.)
    ramp = ramp * ramp * (3. - 2. * ramp)

    def solve(old, target):
        # Raw source's shape coordinates are the reference. Smooth only the
        # old-minus-raw residual between fixed raw interior and exact old
        # exterior. Fixed iteration count keeps this a linear operator.
        delta = np.zeros_like(old, dtype=np.float64)
        delta[~active] = np.asarray(old[~active], dtype=np.float64) - target[~active]
        delta[unknown] = (np.asarray(old[unknown], dtype=np.float64) - target[unknown]) * (1. - ramp[:, None])
        for _ in range(320):
            avg = np.einsum("ij,ijk->ik", weights, delta[neighbors])
            delta[unknown] = .15 * delta[unknown] + .85 * avg
        out = old.copy()
        out[fixed] = target[fixed]
        out[unknown] = np.asarray(target[unknown], dtype=np.float64) + delta[unknown]
        if not np.array_equal(out[~active], old[~active]) or not np.array_equal(out[official_core], target[official_core]):
            raise ValueError("Arm source Dirichlet constraints changed")
        return out

    basis = solve(asset["positions"], raw)
    normals = protected(asset["normals"], recompute_normals(basis, asset["indices"]), active.astype(np.float32))
    morphs = {}
    for name in MORPH_NAMES:
        identity, expression = morph_identity(model, name, 1.)
        actual = _eval(model, identity=identity, expression=expression)
        if name == "posture_slouch":
            actual = rigid_slouch(raw)
        morphs[name] = solve(asset["morphs"][name], (actual - raw).astype(np.float32))
    view = {**asset, "positions": basis, "normals": normals, "morphs": morphs}
    print("Poisson source-only endpoint view", "band m", band_m, "mask", int(active.sum()),
          "raw core", int(fixed.sum()), "transition", int(transition.sum()),
          "official hand/forearm", int(official_core.sum()), "all exterior arrays exact", flush=True)
    return view, active, distance


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--weights",required=True,type=Path);ap.add_argument("--asset-dir",type=Path);ap.add_argument("--full-skin",action="store_true")
    ap.add_argument("--variant", choices=("all","poisson"), default="all")
    args=ap.parse_args()
    model=_load_gnm(args.weights);asset=load_gnm_asset(args.asset_dir)
    alpha,_=arm_weight(model,asset)
    C,_,_=prepare_poisson_candidate(model,asset)
    variants=[("raw Poisson 9cm endpoint", C)]
    if args.variant=="all":
        A,B,alpha=prepare_candidates(model,asset)
        variants=[("raw non-slouch",A),("raw+whole-arm rigid slouch",B),*variants]
    tri=asset["parts"]["skin"].reshape(-1,3)
    chosen=tri if args.full_skin else tri[(alpha[tri]>0).any(1)]
    labels=face_categories(asset,chosen)
    edges=np.unique(np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1),axis=0)
    seam=edges[(alpha[edges].min(1)==0)&(alpha[edges].max(1)>0)]
    transition=edges[(alpha[edges].min(1)<1)&(alpha[edges].max(1)>0)]
    assert len(seam)>0
    from collections import Counter
    def classify(pairs):return dict(Counter(tuple(sorted((labels[i],labels[j]))) for i,j in pairs))
    scene=load_scene(ROOT/"presets/athletic_walk.json");w=scene["character"]["morphs"]
    profiles={"neutral":{},"athletic":w,"tall":{**w,"height":1.,"limb_length":1.},"heavy":{**w,"weight":.85,"belly":.65}}
    for label,state in profiles.items():
        ref=apply_morphs(asset,state);old=strict_skin_pairs(ref,chosen)
        print(label,"legacy pairs",len(old),classify(old),flush=True)
        for name,candidate in variants:
            pos=apply_morphs(candidate,state)
            assert np.array_equal(pos[alpha==0],ref[alpha==0])
            pairs=strict_skin_pairs(pos,chosen)
            seam_old=np.linalg.norm(ref[seam[:,0]]-ref[seam[:,1]],axis=1)
            seam_new=np.linalg.norm(pos[seam[:,0]]-pos[seam[:,1]],axis=1)
            ratio=seam_new/np.maximum(seam_old,1e-8)
            stretch=np.linalg.norm(pos[transition[:,0]]-pos[transition[:,1]],axis=1)/np.maximum(np.linalg.norm(ref[transition[:,0]]-ref[transition[:,1]],axis=1),1e-8)
            print(label,name,"pairs",len(pairs),classify(pairs),"new",len(pairs-old),"removed",len(old-pairs),
                "seam edge count",len(seam),"ratio min/p95/max",np.round([ratio.min(),np.percentile(ratio,95),ratio.max()],3).tolist(),
                "transition ratio min/max",np.round([stretch.min(),stretch.max()],3).tolist(),flush=True)
    print("HOLD: body source experiment only; no production motion or garment changed.")

if __name__=="__main__":main()
