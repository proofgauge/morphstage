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

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--weights",required=True,type=Path);ap.add_argument("--asset-dir",type=Path);ap.add_argument("--full-skin",action="store_true")
    args=ap.parse_args()
    model=_load_gnm(args.weights);asset=load_gnm_asset(args.asset_dir)
    A,B,alpha=prepare_candidates(model,asset)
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
        for name,candidate in (("raw non-slouch",A),("raw+whole-arm rigid slouch",B)):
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
