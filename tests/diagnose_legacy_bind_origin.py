"""Read-only provenance reconstruction of the exact legacy neutral bind.

No edited morph, alternative shape or candidate geometry. The caller
provides the known legacy exporter source (pinned Git blob).
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import types
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"blender")]
from lib.gnm_io import load_gnm_asset
from export_gnm import _load_gnm

LEGACY_EXPORTER_BLOB="7a6d54d98547dea51de1dbf3cb168c3bfdb780e9"
LEGACY_EXPORTER_COMMIT="bd97aae1537e3a8d0f2148bd6bfaa051378fae8f"


def read_known_exporter(path):
    p=Path(path);raw=p.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=LEGACY_EXPORTER_BLOB:
        raise ValueError("legacy exporter is not exact known repository blob")
    module=types.ModuleType("legacy_exporter");module.__file__=str(p.resolve())
    exec(compile(raw,module.__file__,"exec"),module.__dict__)
    return module


def audit(asset,source,legacy):
    # Exact existing legacy export() basis construction; no export/writes.
    zero={name:0. for name in legacy.MORPH_NAMES}
    for name in legacy.TORSO_BIPOLAR:zero[name]=.5
    base_ident,base_expr=legacy.morph_identity(source,"weight",0.)
    raw0=legacy._eval(source,identity=np.zeros(source.identity_dim,np.float32),expression=base_expr)
    raw_bind=source.vertex_positions_bind_pose(np.zeros(source.identity_dim,np.float32),np.zeros(source.expression_dim,np.float32))
    joint_map={str(n):np.asarray(source.template_joint_positions[i],dtype=np.float32) for i,n in enumerate(source.joint_names)}
    basis=legacy.apply_proportion_warp(raw0,zero,joint_map)
    if basis.tobytes()!=asset["positions"].tobytes():
        raise ValueError("exact existing legacy neutral body basis not reconstructed")
    w=source.skinning_weights
    names=np.array(source.joint_names)
    dom=names[np.argmax(w,axis=0)]
    y=raw0[:,1]
    hip_band=legacy._smoothstep(.82,.90,y)*(1.-legacy._smoothstep(1.,1.08,y))
    shoulder_band=legacy._smoothstep(1.22,1.34,y)*(1.-legacy._smoothstep(1.40,1.48,y))
    waist_band=legacy._smoothstep(1.,1.08,y)*(1.-legacy._smoothstep(1.18,1.26,y))
    d=basis-raw0
    out={"legacy_exporter_blob":LEGACY_EXPORTER_BLOB,"legacy_exporter_commit":LEGACY_EXPORTER_COMMIT,
         "exact_existing_neutral_basis_bytes":True,"native_zero_pose_vs_bind_max_abs_m":float(np.abs(raw0-raw_bind).max()),
         "legacy_default_warp_settings":{"shoulder":zero["shoulder"],"hip":zero["hip"],"gender":zero["gender"]},
         "arm_and_hand_regions":{}}
    for s in ("left","right"):
        for name,mask in ((s+"_hand",np.char.startswith(dom,s+"_hand")),
                          (s+"_upperarm",dom==s+"_arm"),
                          (s+"_forearm",dom==s+"_elbow"),
                          (s+"_clavicle",dom==s+"_shoulder")):
            ids=np.flatnonzero(mask)
            if len(ids)==0:raise ValueError("missing official neutral anatomical region")
            m=int(ids[np.argmax(np.linalg.norm(d[ids],axis=1))])
            out["arm_and_hand_regions"][name]={"dominant_source_vertices":int(mask.sum()),
                "vertices_in_legacy_hip_y_band":int((mask&(hip_band>0.)).sum()),
                "vertices_in_legacy_shoulder_y_band":int((mask&(shoulder_band>0.)).sum()),
                "vertices_in_legacy_waist_y_band":int((mask&(waist_band>0.)).sum()),
                "old_warp_changed_rows":int((mask&(np.linalg.norm(d,axis=1)>0.)).sum()),
                "max_abs_coordinate_delta_m":np.max(np.abs(d[ids]),axis=0).tolist(),
                "max_vector_delta_m":float(np.linalg.norm(d[m])),
                "max_displacement_vertex_hip_band":float(hip_band[m]),
                "max_displacement_vertex_shoulder_band":float(shoulder_band[m]),
                "max_displacement_vertex_waist_band":float(waist_band[m])}
    out["no_new_shape_or_pose_candidate"]=True
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_old_runtime",type=Path)
    p.add_argument("official_weights",type=Path)
    p.add_argument("exact_legacy_exporter",type=Path)
    a=p.parse_args()
    print(json.dumps(audit(load_gnm_asset(a.verified_old_runtime),_load_gnm(a.official_weights),
                           read_known_exporter(a.exact_legacy_exporter)),indent=2,allow_nan=False))


if __name__=="__main__":main()
