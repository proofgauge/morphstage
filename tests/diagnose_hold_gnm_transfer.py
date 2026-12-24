"""Explicit local-only authentic HOLD -> verified GNM joint metadata diagnostic.

No network, body surface read, motion output, target LBS, or actor state.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hold_bvh_intake import MAX_BYTES, parse_hold_reference  # noqa: E402
from lib.hold_gnm_transfer_diagnostic import diagnose_transfer  # noqa: E402

GNM_SHA="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"


def _metadata_json(path):
    with path.open("rb") as f:
        raw=f.read(1_000_001)
    if len(raw)>1_000_000:
        raise ValueError("joint metadata too large")
    return json.loads(raw)


def load_target_joint_metadata(directory: Path):
    manifest=_metadata_json(directory/"body.json")
    rig=_metadata_json(directory/"rig.json")
    if (manifest.get("schema")!="morphstage.gnm.v1" or manifest.get("sourceWeightsSha256")!=GNM_SHA
            or manifest.get("jointCount")!=64 or manifest.get("up")!="Y" or manifest.get("forward")!="+Z"
            or manifest.get("jointNames")!=rig.get("jointNames")):
        raise ValueError("not expected verified GNM runtime metadata")
    path=directory/"body.bin";size=path.stat().st_size
    def chunk(key,dtype,name,shape):
        spec=manifest["chunks"][key]
        offset,n=spec["offset"],spec["bytes"]
        typ=np.dtype(dtype)
        if (spec["dtype"]!=name or tuple(spec["shape"])!=shape or type(offset) is not int
                or type(n) is not int or n!=int(np.prod(shape))*typ.itemsize
                or offset<0 or offset%typ.itemsize or offset+n>size):
            raise ValueError("invalid target joint chunk")
        with path.open("rb") as f:
            f.seek(offset);raw=f.read(n)
        if len(raw)!=n:
            raise ValueError("truncated target joint chunk")
        return np.frombuffer(raw,dtype=typ).reshape(shape).copy()
    bind=chunk("jointBind","<f4","float32",(64,3))
    parents=chunk("jointParent","<i2","int16",(64,))
    orientation=chunk("boneOrient","<f4","float32",(64,3,3))
    if parents.tolist()!=rig["parents"]:
        raise ValueError("target parent metadata mismatch")
    return rig,bind,orientation


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("local_bvh",type=Path)
    parser.add_argument("verified_local_gnm_pack",type=Path)
    args=parser.parse_args()
    with args.local_bvh.open("rb") as f:
        clip=parse_hold_reference(f.read(MAX_BYTES+1))
    rig,bind,orient=load_target_joint_metadata(args.verified_local_gnm_pack)
    print(json.dumps(diagnose_transfer(clip,rig,bind,orient),indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
