"""Actual authorized local Body 4.0 source; aggregate migration proof only.

No scene render, native hair curves, contact check, raw pose or geometry output.
Run with the exact combined research runtime and official local NPZ.
"""
from dataclasses import replace
from pathlib import Path
import argparse
import json
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_io import load_gnm_asset
from lib.hair_strands import prepare_scalp_binding
from lib import native_ear_migration_research as migration
from lib import character
from lib.scene import load_scene,validate_scene_dict


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("runtime_pack",type=Path)
    p.add_argument("official_weights",type=Path)
    args=p.parse_args()
    a=load_gnm_asset(args.runtime_pack)
    full,report=migration.prepare_ear_migration(a,args.official_weights,1.)
    half,half_report=migration.prepare_ear_migration(a,args.official_weights,.5)
    b=migration.checked_binding(a,full)
    h=migration.checked_binding(a,half)
    assert len(h.strand_ids)==60000
    for k in ("cap","faces","neighbour","front","rear","edge"):
        assert getattr(b,k).tobytes()==getattr(h,k).tobytes()
    for k in ("strand_ids","root_faces","barycentric","radius"):
        assert getattr(b,k)[:len(h.strand_ids)].tobytes()==getattr(h,k).tobytes()
    old=prepare_scalp_binding(a,1.)
    ear=migration.verified_ears(args.official_weights)
    before=migration.root_source_triangles(old)
    after=migration.root_source_triangles(b)
    stable=~ear[before].any(1)
    assert int(stable.sum())==115445
    assert int(np.any(before!=after,axis=1).sum())==4555
    assert b.strand_ids.tobytes()==old.strand_ids.tobytes()
    assert b.barycentric.tobytes()==old.barycentric.tobytes()
    assert b.radius.tobytes()==old.radius.tobytes()
    migration.preserved_root_bits(old,b,stable,a["positions"])

    # Re-evaluate only the actual body at one fixed source scene.
    character._ASSET=a
    s=load_scene(ROOT/"presets"/"athletic_walk.json")
    s["animation"].update(clip="idle")
    s["character"].update(hair_present=False)
    e=character.evaluate_character(validate_scene_dict(s),0.)
    migration.preserved_root_bits(old,b,stable,e["body"])
    rejected=[]
    def reject(label,fn):
        try:
            fn()
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("Unexpected stale reuse: "+label)

    reject("legacy bare binding",lambda:migration.checked_binding(a,old))
    reject("wrong migration policy",lambda:migration.checked_binding(a,replace(full,policy="old")))
    reject("wrong requested policy",lambda:migration.checked_binding(a,full,expected_policy="old"))
    clone=dict(a,positions=a["positions"].copy())
    reject("same bytes different source instance",lambda:migration.checked_binding(clone,full))
    actor=dict(a,joint_bind=a["joint_bind"].copy())
    actor["joint_bind"][0,0]+=np.float32(.001)
    reject("non-neutral actor view",lambda:migration.checked_binding(actor,full))
    # Same positions instance; actual weights changed with sum preserved.
    weights=a["skin_weight"].copy()
    ix=np.flatnonzero((weights[:,0]>.01)&(weights[:,1]>.01))[0]
    weights[ix,0]-=np.float32(.001)
    weights[ix,1]+=np.float32(.001)
    changed=dict(a,skin_weight=weights)
    reject("different neutral source with same positions pointer",lambda:migration.checked_binding(changed,full))
    rf=b.root_faces.copy()
    rf[0]=(int(rf[0])+1)%len(b.faces)
    reject("tampered binding content",lambda:migration.checked_binding(a,replace(full,binding=replace(b,root_faces=rf))))
    print(json.dumps(dict(full=report,half=half_report,half_prefix_bits=True,
                           posed_material_roots_bits=True,stale_rejected=rejected),
                     indent=2,allow_nan=False))


if __name__=="__main__":
    main()
