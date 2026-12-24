"""Read-only, limited real GNM stored-frame clearance research.
No raw asset/pose exports, production changes, or continuous motion claim.
Requires an already-local ea376-compatible runtime + authorized GNM pack.
The actual frame interval trajectory is UNKNOWN; only an explicit LINEAR
surrogate of the finite stored endpoints is tested. Physical verdict HOLD.
"""
from __future__ import annotations
import argparse
from fractions import Fraction as Q
import hashlib
import json
import math
from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np
from probe_triangle_linear_clearance import distance2,verify
from probe_swept_aabb_broadphase import broadphase,prepare,brute_candidates

SOURCE_COMMIT="ea376cb346b2c20949462996462a7499c18d5333"
SOURCE_BLOBS={
 "blender/lib/character.py":"130b96517f68de309343208cff1e04e05b79be38",
 "blender/lib/collide.py":"c27ffd707b3e8b830207fd19761dd3486a982b52",
 "blender/lib/chiton_lower.py":"dfee1f46e80f844e08519305af37e84abccfd2c5",
 "blender/lib/wardrobe.py":"ad4b0d24750198b94e51cc44dfe07e3cc7e33d50",
 "blender/lib/gnm_io.py":"a394c15806a16a05baf466c0547df5e07fc686b5",
 "blender/lib/lbs.py":"43e508675bd640c1645156ac80e3928d3a02ea44",
 "blender/lib/motion.py":"7477740a4081f3e826d844fdc31fc969a9ba3827",
 "blender/lib/orient.py":"e321d467ed69b65f028c8f8c7bfc0477cebe0775",
 "blender/lib/sport_waist_ease.py":"8e7a6c61f8563d6be207d121eda515973beb5b39",
 "blender/lib/weather.py":"dde553e77db45d0a6de1d66125e33fb01aa33bf0",
 "blender/lib/wind.py":"a0dd1bb58aba1d1cca036325036728ef10b9565d",
 "blender/lib/plant.py":"22704fb76efd239f50638e6113d1b7f603d96d29",
 "blender/lib/scene.py":"488b8540c72877a52f74be02f7482c4f379c21f6",
 "blender/lib/sport_folded_collar.py":"69a29ce131fc188594b95ee3b86daf613b8549dc",
 "presets/athletic_walk.json":"f498609802e6da1125ec3b54f3d1da30d1e98e64",
 "schema/chiton-lower-experiment.json":"e65e68016d99137e26cce39cc118d0c6ffbcfe75",
}
WEIGHTS_SHA="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
GNM_REV="69a73d4e70c0daacdb2af9e71cc8e52260868781"
BODY_SHA="c1ec9ca8c8fe7735e3b7a1e2b68a61376e4b341823dd3e838e46b638e0cd7fc1"
PARTS_SHA="bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4"
KNEE_FACES=(535,536,537,614,615,616)  # predeclared from old actual failures
HEM_FACES=(880,900,920,940)  # last band material faces, spread around loop
FPS=24
BODY_GAP=8
SMALL_BODY_MAX=8
SELECT_LIMIT=256


def git_blob(p):
    data=p.read_bytes()
    return hashlib.sha1(("blob %d\0"%len(data)).encode()+data).hexdigest()


def sha256(p):
    with p.open("rb") as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
        return h.hexdigest()


def verify_runtime(root):
    for rel,expected in SOURCE_BLOBS.items():
        if git_blob(root/rel)!=expected:
            raise RuntimeError("HOLD: runtime source mismatch "+rel)
    gnm=root/"assets/gnm"
    if sha256(gnm/"body.bin")!=BODY_SHA or sha256(gnm/"parts.bin")!=PARTS_SHA:
        raise RuntimeError("HOLD: runtime pack checksum mismatch")
    meta=json.loads((gnm/"body.json").read_text(encoding="utf-8"))
    if (meta.get("sourceWeightsSha256")!=WEIGHTS_SHA or meta.get("licenseSourceRevision")!=GNM_REV
         or meta.get("licenseStatus")!="upstream-license-verified"
         or not (gnm/"LICENSE.GNM.txt").is_file()):
        raise RuntimeError("HOLD: expected official morph-aware pack provenance unavailable")


def acceleration(collide):
    # Existing read-only diagnostic cKDTree shortcut follows ea376
    # diagnose_knee_hem's nearest tie/radius equivalence, with original
    # grid checks on a deterministic subset; no change to production code.
    from scipy.spatial import cKDTree
    original=collide.SurfaceHash.nearest
    count=[0,0]
    def nearest(self,point,radius):
        if not len(self.points):
            ret=None
        else:
            if not hasattr(self,"_offline_kd"):
                self._offline_kd=cKDTree(np.asarray(self.points,dtype=np.float64))
                self._offline_kd_cache={}
            p=tuple(float(x) for x in point)
            key=p+(float(radius),)
            if key in self._offline_kd_cache:
                ret=self._offline_kd_cache[key]
            else:
                dist,i=self._offline_kd.query(p,k=2,distance_upper_bound=float(radius)+1e-8)
                if not np.isfinite(dist[0]):
                    ret=None
                elif abs(float(dist[0])-float(dist[1]))<1e-8:
                    ret=original(self,point,radius)
                else:
                    i=int(i[0]);dx=self.px[i]-p[0];dy=self.py[i]-p[1];dz=self.pz[i]-p[2]
                    d=dx*dx+dy*dy+dz*dz
                    ret=(i,math.sqrt(d)) if d<radius*radius else None
                self._offline_kd_cache[key]=ret
        count[0]+=1
        if count[0]%257==1:
            if original(self,point,radius)!=ret:
                raise RuntimeError("HOLD: diagnostic acceleration differs from original nearest")
            count[1]+=1
        return ret
    return nearest,count


def actual_right_knee(asset):
    # Exact ea376 neutral-chart selection (not moving spatial samples).
    skin=np.asarray(asset["parts"]["skin"]).reshape(-1,3)
    p=asset["positions"];names=asset["manifest"]["jointNames"]
    bind=asset["joint_bind"][names.index("right_knee")]
    ctr=p[skin].mean(1)
    mask=(ctr[:,0]<-.01)&(abs(ctr[:,1]-bind[1])<=.065)
    if int(mask.sum())!=700:
        raise RuntimeError("HOLD: wrong source knee chart")
    return skin[mask]


def snapshot(root):
    # Runtime is checked before modifying only the current process import
    # path and read-only evaluator state. The 0→1→2 states must be ordered.
    sys.path.insert(0,str(root/"blender"))
    from lib import character,collide,plant
    from lib.gnm_io import load_gnm_asset
    from lib.scene import load_scene
    a=load_gnm_asset(root/"assets/gnm")
    if not a["joint_morphs"] or len(a["positions"])!=37105:
        raise RuntimeError("HOLD: official joint-aware body required")
    knee=actual_right_knee(a)
    scene=load_scene(root/"presets/athletic_walk.json")
    scene["character"]["outfit"]="greek_chiton"
    scene["character"]["wardrobe"]={"modesty_mode":"youtube_safe"}
    scene["character"].pop("placement",None)
    scene["animation"]["clip"]="walk_cycle"
    scene["wind"]=dict(strength=0,gust=0,turbulence=0,direction_deg=40)
    scene["weather"]=dict(rain_intensity=0,wetness=0)
    kd,count=acceleration(collide)
    winds,plants={},{}
    frames=[]
    times=[]
    with patch.object(collide.SurfaceHash,"nearest",kd),patch.object(character,"get_asset",lambda:a),patch.object(character,"_WIND_STATE",winds),patch.object(plant,"_STATE",plants):
        for i in range(3):
            start=time.perf_counter()
            e=character.evaluate_character(scene,i/FPS)
            l=next(x for x in e["layers"] if x["name"]=="chiton_lower")
            indices=np.asarray(l["indices"]).reshape(-1,3)
            if len(l["posed"])!=520 or len(indices)!=960 or abs(float(e["wardrobe"]["hem_length"])-.88)>1e-6:
                raise RuntimeError("HOLD: expected fixed material chart or hem missing")
            if i in (1,2):
                # Private in-memory snapshots only; no coordinates written.
                frames.append((np.asarray(l["posed"]).copy(),np.asarray(e["body"]).copy(),indices.copy()))
            times.append(time.perf_counter()-start)
            print("ordered stored frame",i,"ready",file=sys.stderr,flush=True)
    if not np.array_equal(frames[0][2],frames[1][2]):
        raise RuntimeError("HOLD: material face topology differs across frames")
    return frames,knee,count,times


def exact_stored_triangle(arr,indices):
    # Explicitly certify the INPUT REPRESENTATION, not actual sensor truth:
    # source finite float32/64 value converted losslessly to its exact
    # binary rational (metres) and multiplied by 1000 (millimetres).
    tri=arr[indices]
    if tri.shape!=(3,3) or tri.dtype.kind!="f" or tri.dtype.itemsize not in (4,8) or not np.isfinite(tri).all():
        raise RuntimeError("HOLD: no exact finite stored float32/64 triangle")
    return tuple(tuple(Q.from_float(float(x))*1000 for x in row) for row in tri)


def status_counts():
    return {"CERTIFIED_CLEAR":0,"VIOLATION_WITNESS":0,"HOLD":0}


def query(frames,knee):
    from itertools import product
    (cloth0,body0,tri),(cloth1,body1,_)=frames
    ca=[(f,exact_stored_triangle(cloth0,tri[f]),exact_stored_triangle(cloth1,tri[f]))
        for f in (*KNEE_FACES,*HEM_FACES)]
    cb=[(i,exact_stored_triangle(body0,f),exact_stored_triangle(body1,f))
        for i,f in enumerate(knee)]
    a,_=prepare(ca);b,_=prepare(cb)
    t=time.perf_counter()
    broad=broadphase(ca,cb,BODY_GAP)
    broad_s=time.perf_counter()-t
    if broad["pairs"] is None:
        raise RuntimeError("HOLD: invalid broad input")
    t=time.perf_counter()
    brute=brute_candidates(a,b,Q(BODY_GAP))
    brute_s=time.perf_counter()-t
    if broad["pairs"]!=brute:
        raise RuntimeError("FAIL: candidate-set disagreement")
    full=set(brute)
    # Explicit positive control selection among known failed knee faces:
    # first sorted end-frame exact intersection witnesses, bounded work;
    # plus fixed chart-spread indices. Not a random/statistical sample.
    near=[]
    tries=0
    for i,j in sorted(full):
        if i not in KNEE_FACES or j in near:
            continue
        if tries>=SELECT_LIMIT:
            break
        tries+=1
        if distance2(a[i][1],b[j][1])[0]==0:
            near.append(j)
        if len(near)==4:
            break
    chosen=list(near)
    for j in (0,233,466,699,116,349,582,58,291,524):
        if j not in chosen:
            chosen.append(j)
        if len(chosen)>=SMALL_BODY_MAX:
            break
    assert len(chosen)==SMALL_BODY_MAX
    smallb={j:b[j] for j in sorted(chosen)}
    csmall=[row for row in cb if row[0] in smallb]
    sweep=broadphase(ca,csmall,BODY_GAP)
    naive=brute_candidates(a,smallb,Q(BODY_GAP))
    assert sweep["pairs"] is not None
    if sweep["pairs"]!=naive:
        raise RuntimeError("FAIL: limited chart candidate-set disagreement")
    pairs=set(naive)
    candidate=status_counts();discarded=status_counts()
    endpoint_bad=[0,0];endpoint_cross=[0,0];proxy_only=0;actual_strict_band=Q(799,100)**2
    witnesses={"first_exact_endpoint_intersection_seen":False,"linear_proxy_violation_with_clear_endpoints":0}
    endpoint_beyond_band=[0,0]
    t=time.perf_counter()
    for i,j in product(sorted(a),sorted(smallb)):
        da0=distance2(a[i][0],smallb[j][0])[0]
        da1=distance2(a[i][1],smallb[j][1])[0]
        for k,dv in enumerate((da0,da1)):
            endpoint_bad[k]+=dv<64
            endpoint_beyond_band[k]+=dv<actual_strict_band
            endpoint_cross[k]+=dv==0
        r=verify(*a[i][:2],*smallb[j][:2],BODY_GAP,max_depth=5,max_nodes=63)
        s=r["status"]
        (candidate if (i,j) in pairs else discarded)[s]+=1
        if (i,j) not in pairs and s=="VIOLATION_WITNESS":
            raise RuntimeError("FAIL: broad phase missed exact linear proxy violation")
        if s=="VIOLATION_WITNESS" and da0>=64 and da1>=64:
            proxy_only+=1
    narrow_s=time.perf_counter()-t
    return {
        "physical_verdict":"HOLD: actual trajectory between stored frames unknown; no fit/dynamics change",
        "representation":"exact rational of finite stored float32/64 metres times 1000, LINEAR surrogate only",
        "full_limited_chart":{"cloth_faces":len(ca),"body_knee_faces":len(cb),"all_pairs":len(a)*len(b),
                            "candidate_count":len(full),"sweep_x_checks":broad["x_tests"],
                            "brute_set_equal":True,"sweep_seconds":broad_s,"brute_seconds":brute_s,
                            "broad_status":broad["status"],"degenerate_endpoint_counts":[len(broad["degenerate_a"]),len(broad["degenerate_b"])]},
        "small_narrow_reference":{"cloth_faces":len(ca),"body_faces":len(smallb),
            "all_pairs":len(a)*len(smallb),"selected_endpoint_intersection_body_faces":len(near),
            "selection_exact_queries":tries,"selection_cap":SELECT_LIMIT,
            "candidate_count":len(pairs),"candidate_set_equal":True,
            "candidate_linear_proxy_status_counts":candidate,"discarded_linear_proxy_status_counts":discarded,
            "endpoint_distance_less_8_counts_frames_1_2":endpoint_bad,
            "endpoint_distance_less_7_99_counts_frames_1_2":endpoint_beyond_band,
            "endpoint_exact_zero_distance_counts_frames_1_2":endpoint_cross,
            "linear_proxy_violations_with_clear_endpoints":proxy_only,
            "narrow_all_pairs_seconds":narrow_s,"broad_status":sweep["status"],
            "narrow_depth_budget":5,"narrow_interval_budget_per_pair":63},
        "cloth_material_faces_procedural":list((*KNEE_FACES,*HEM_FACES)),
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-root",required=True,type=Path)
    args=parser.parse_args()
    t=time.perf_counter()
    root=args.runtime_root.resolve()
    verify_runtime(root)
    frames,knee,count,times=snapshot(root)
    q=query(frames,knee)
    q.update(source_commit=SOURCE_COMMIT,official_source_weights_sha256=WEIGHTS_SHA,
             official_license_revision=GNM_REV,pack_body_sha256=BODY_SHA,pack_parts_sha256=PARTS_SHA,
             runtime_source_blobs_checked=len(SOURCE_BLOBS),
             fps=FPS,ordered_frames=[0,1,2],queried_adjacent_frames=[1,2],
             frame_eval_seconds=times,diagnostic_nearest_queries=count[0],original_grid_oracle_checks=count[1],
             all_seconds=time.perf_counter()-t)
    print(json.dumps(q,sort_keys=True,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
