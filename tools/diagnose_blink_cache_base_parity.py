"""Actual fixed-fixture open-base parity audit, no files written.

Node local pipe only; full arrays are compared in-process but never printed or
uploaded. Imports current actual Studio routines, not a rewritten simulator.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

NODE = "import {readFileSync} from 'node:fs';\nimport {resolve} from 'node:path';\nimport {pathToFileURL} from 'node:url';\nconst req=JSON.parse(readFileSync(0,'utf8'));\nconst root=req.runtime;\nconst url=(p)=>pathToFileURL(resolve(root,p)).href;\nconst {actorEyeAsset,loadGnmAsset,applyMorphs}=await import(url('packages/studio/src/gnm/load.ts'));\nconst {forwardKinematics,linearBlendSkin}=await import(url('packages/studio/src/gnm/lbs.ts'));\nconst {evaluateAnimation,applyAnatomy,applyRom,correctiveWeights,poseToLocal}=await import(url('packages/studio/src/motion/engine.ts'));\nconst {applyLife}=await import(url('packages/studio/src/motion/life.ts'));\nconst allow=new Set(['body.json','body.bin','parts.bin','rig.json']);\nglobalThis.fetch=async(url)=>{\n  const full=String(url);const name=full.slice('/gnm/'.length);\n  if(full!=='/gnm/'+name||!allow.has(name))throw Error('unexpected source request');\n  return new Response(readFileSync(resolve(req.asset,name)));\n};\nconst source=await loadGnmAsset();\nconst out={};\nfunction encode(a){return Buffer.from(a.buffer,a.byteOffset,a.byteLength).toString('base64')}\nfunction decode(s){const b=Buffer.from(s,'base64');return new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength))}\nfor(const [key,c] of Object.entries(req.cases)){\n  const asset=actorEyeAsset(source,c.state);\n  let pose=evaluateAnimation('idle',0,undefined,c.posture??undefined,c.gait??undefined,c.pose??undefined);\n  pose=applyLife(pose,0,undefined);\n  for(const n of ['left_eye','right_eye']){\n    pose.joints[n]??={flex:0,yaw:0,roll:0};\n    pose.joints[n].yaw=c.gaze[0];pose.joints[n].flex=c.gaze[1];\n  }\n  pose=applyRom(applyAnatomy(pose),asset.rig.rom);\n  const extras=correctiveWeights(pose);\n  if(extras.blink!==0)throw Error('fixed open pose changed');\n  const rest=applyMorphs(asset,c.state,extras);\n  const local=poseToLocal(pose,asset.manifest.jointNames);\n  const fk=forwardKinematics(asset.jointBind,asset.jointParent,local,pose.root);\n  const fkp=forwardKinematics(asset.jointBind,asset.jointParent,local,c.pyRoot);\n  const skin=linearBlendSkin(rest,asset.jointBind,asset.skinIndex,asset.skinWeight,fk.joints,fk.rotations);\n  const skinP=linearBlendSkin(rest,asset.jointBind,asset.skinIndex,asset.skinWeight,fkp.joints,fkp.rotations);\n  const py=Object.fromEntries(Object.entries(c.py).map(([k,v])=>[k,decode(v)]));\n  const r=Array.from({length:asset.jointParent.length},(_,i)=>py.rotations.subarray(i*9,(i+1)*9));\n  const sameInputs=linearBlendSkin(py.rest,py.bind,asset.skinIndex,asset.skinWeight,py.joints,r);\n  out[key]={\n    root:pose.root,extras,\n    bind:encode(asset.jointBind),rest:encode(rest),local:encode(local),\n    joints:encode(fk.joints),rotations:encode(Float32Array.from(fk.rotations.flatMap(a=>Array.from(a)))),\n    body:encode(skin),samePythonRootBody:encode(skinP),samePythonInputsBody:encode(sameInputs)\n  };\n}\nprocess.stdout.write(JSON.stringify(out));"

RUNTIME_PINS={"blender/lib/gnm_io.py":"6333bef7a8abc661453bea07438fed5f230e6846","blender/lib/motion.py":"486238afd07a3807cb420040c82500217c7a44b7","blender/lib/lbs.py":"43e508675bd640c1645156ac80e3928d3a02ea44","presets/athletic_walk.json":"f498609802e6da1125ec3b54f3d1da30d1e98e64","packages/studio/src/gnm/load.ts":"4efa5f24b7fef47ea558a5ba4ca68da11c946388","packages/studio/src/gnm/lbs.ts":"fea10b5a4da1671f6683d0b5bc40f8c7f75e18bb","packages/studio/src/motion/engine.ts":"05d7b590d860256626b0d7134d14769837c4925d","packages/studio/src/motion/life.ts":"e2ec3ea1501d5b2f146b3fabc218952c3d7d06f0","packages/studio/src/humanoid/Humanoid.tsx":"4ed967f7e7903f1e8ee160115460245c93e2ffae"}
ASSET_PINS={"body.bin":"5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7","body.json":"f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b","rig.json":"2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017","parts.bin":"bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4"}


def exact_runtime(rt,asset):
    for name,expected in RUNTIME_PINS.items():
        b=(rt/name).read_bytes()
        if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=expected:
            raise ValueError("Runtime source mismatch: "+name)
    for name,expected in ASSET_PINS.items():
        with (asset/name).open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=expected:
                raise ValueError("Asset hash mismatch: "+name)


def encoded(x):
    return base64.b64encode(np.asarray(x,dtype="<f4").tobytes(order="C")).decode("ascii")

def metrics(a,b):
    a=np.asarray(a,dtype="<f4").reshape(-1)
    dec=np.frombuffer(base64.b64decode(b,validate=True),dtype="<f4")
    if a.shape!=dec.shape:raise ValueError("Parity arrays have different size")
    d=dec.astype(np.float64)-a.astype(np.float64)
    return dict(same_bytes=a.tobytes()==dec.tobytes(),different_scalars=int(np.sum(a.view(np.uint32)!=dec.view(np.uint32))),
                max_abs=float(np.max(np.abs(d))),py_sha256=hashlib.sha256(a.tobytes()).hexdigest(),
                studio_sha256=hashlib.sha256(dec.tobytes()).hexdigest())

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runtime",type=Path,required=True)
    ap.add_argument("--asset-dir",type=Path,required=True)
    ap.add_argument("--render-base",type=Path,required=True,
                    help="Root's private independently verified fixed preview NPZ, local read only")
    args=ap.parse_args(argv); rt=args.runtime.resolve(); asset_path=args.asset_dir.resolve()
    exact_runtime(rt,asset_path)
    sys.path[:0]=[str(rt/p) for p in ("blender","tools","tests")]
    from lib.gnm_io import load_gnm_asset,actor_eye_asset,apply_morphs
    from lib.motion import evaluate_animation,solve_pose
    from lib.lbs import linear_blend_skin
    from lib.scene import load_scene
    source=load_gnm_asset(asset_path)
    assert source["eye_bind"] is not None
    scene=load_scene(rt/"presets/athletic_walk.json")
    ch=scene["character"]
    m=ch["morphs"].copy()
    cases={};arrays={}
    for name,state,gaze in (
        ("athletic",m,[0.,0.]),
        ("tall",{**m,"height":1.,"limb_length":1.},[5.,3.])):
        a=actor_eye_asset(source,state)
        anim={**scene["animation"],"clip":"idle","posture":ch.get("posture"),"gait":ch.get("gait"),"pose":ch.get("pose")}
        p=evaluate_animation(anim,0.,motion_root=rt)
        for n in ("left_eye","right_eye"):
            p.joint(n).yaw,p.joint(n).flex=gaze
        joints,rots,local,extras=solve_pose(a,p)
        assert extras["blink"]==0
        rest=apply_morphs(a,state,extras)
        body=linear_blend_skin(rest,a["joint_bind"],a["skin_index"],a["skin_weight"],joints,rots)
        arr={"bind":a["joint_bind"],"local":local,"rest":rest,
             "joints":joints,"rotations":rots,"body":body}
        arrays[name]=arr
        cases[name]={"state":state,"gaze":gaze,"posture":ch.get("posture"),
                     "gait":ch.get("gait"),"pose":ch.get("pose"),"pyRoot":p.root.tolist(),
                     "py":{k:encoded(v) for k,v in arr.items() if k!="body"}}
        print(name,"Python actual post-solve root",p.root.tolist(),"extras",extras,flush=True)
    with np.load(args.render_base,allow_pickle=False) as z:
        assert np.array_equal(z["base"],arrays["athletic"]["body"])
        print("independently rendered athletic base matches Python bit-for-bit",
              hashlib.sha256(z["base"].astype("<f4").tobytes()).hexdigest(),flush=True)
    request={"runtime":str(rt),"asset":str(asset_path),"cases":cases}
    result=subprocess.run(["node","--experimental-strip-types","--input-type=module","-e",NODE],
                          input=json.dumps(request),text=True,capture_output=True,timeout=60)
    if result.returncode: raise RuntimeError("Actual Studio parity probe failed: "+result.stderr[-2500:])
    other=json.loads(result.stdout)
    for name,arr in arrays.items():
        print(name,"Studio root",other[name]["root"],"extras",other[name]["extras"],flush=True)
        for key in ("bind","local","rest","joints","rotations","body"):
            print(name,key,json.dumps(metrics(arr[key],other[name][key]),sort_keys=True),flush=True)
        for key in ("samePythonRootBody","samePythonInputsBody"):
            print(name,key,json.dumps(metrics(arr["body"],other[name][key]),sort_keys=True),flush=True)
    print("No cache applied: exact engine-base parity is a separate safety gate.",flush=True)
if __name__=="__main__":
    main()
