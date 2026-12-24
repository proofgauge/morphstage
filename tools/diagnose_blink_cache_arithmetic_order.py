"""Actual fixed-body Python/Studio arithmetic-order diagnosis, read only.

Unchanged main functions plus explicitly isolated diagnostic numeric variants.
Node receives approved local source and exact canonical inputs via local pipe;
only aggregate comparisons are emitted. No cache or runtime output produced.
"""
from __future__ import annotations
import argparse,base64,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np

NODE="// Diagnostic arithmetic variants only: actual Studio imports remain unchanged.\nimport {readFileSync} from 'node:fs';\nimport {resolve} from 'node:path';\nimport {pathToFileURL} from 'node:url';\nconst req=JSON.parse(readFileSync(0,'utf8'));\nconst url=(p)=>pathToFileURL(resolve(req.runtime,p)).href;\nconst {actorEyeAsset,loadGnmAsset,applyMorphs}=await import(url('packages/studio/src/gnm/load.ts'));\nconst {forwardKinematics,linearBlendSkin,eulerMatrix}=await import(url('packages/studio/src/gnm/lbs.ts'));\nconst {evaluateAnimation,applyAnatomy,applyRom,correctiveWeights,poseToLocal}=await import(url('packages/studio/src/motion/engine.ts'));\nconst {applyLife}=await import(url('packages/studio/src/motion/life.ts'));\nconst allow=new Set(['body.json','body.bin','parts.bin','rig.json']);\nglobalThis.fetch=async u=>{\n const path=String(u),k=path.slice(5);\n if(path!=='/gnm/'+k||!allow.has(k))throw Error('unexpected fetch');\n return new Response(readFileSync(resolve(req.asset,k)));\n};\nconst src=await loadGnmAsset(), f=Math.fround;\nfunction encode(a){return Buffer.from(a.buffer,a.byteOffset,a.byteLength).toString('base64')}\nfunction decode(s){const b=Buffer.from(s,'base64');return new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength))}\nconst f32a=(arrays)=>Float32Array.from(arrays.flatMap(a=>Array.from(a)));\nconst asMats=(x)=>Array.from({length:x.length/9},(_,i)=>x.subarray(i*9,(i+1)*9));\nfunction dot32(a,b,c,x,y,z){return f(f(f(a*x)+f(b*y))+f(c*z))}\nfunction mat32(a,b){\n const out=new Float32Array(9);\n for(let i=0;i<3;i++)for(let j=0;j<3;j++)out[3*i+j]=dot32(a[3*i],a[3*i+1],a[3*i+2],b[j],b[j+3],b[j+6]);\n return out;\n}\nfunction euler32(x,y,z){\n const rx=f(Math.cos(x)),sx=f(Math.sin(x)),ry=f(Math.cos(y)),sy=f(Math.sin(y)),rz=f(Math.cos(z)),sz=f(Math.sin(z));\n return mat32(mat32(Float32Array.from([rz,-sz,0,sz,rz,0,0,0,1]),Float32Array.from([ry,0,sy,0,1,0,-sy,0,ry])),\n             Float32Array.from([1,0,0,0,rx,-sx,0,sx,rx]));\n}\nfunction rest32(a,state,extras){\n const bip=new Set(['face_depth','brow_depth','nose_projection','cheek_prominence','jaw_sharpness',\n                    'chest_volume','bust_size','pectoral_definition','ribcage_width','waist_hip_ratio']);\n const out=a.positions.slice();\n for(const [name,delta] of Object.entries(a.morphs)){\n   const raw=state[name]??(bip.has(name)?.5:0);\n   const w=f(bip.has(name)?(raw-.5)*2:raw);\n   if(w===0)continue;\n   for(let i=0;i<out.length;i++)out[i]=f(out[i]+f(delta[i]*w));\n }\n for(const [name,delta] of Object.entries(a.correctives)){\n   const w=f(extras[name]??0);if(w===0)continue;\n   for(let i=0;i<out.length;i++)out[i]=f(out[i]+f(delta[i]*w));\n }\n return out;\n}\nfunction fk32(bind,parents,local,root){\n const joints=new Float32Array(bind.length), rot=[];\n for(let i=0;i<parents.length;i++){\n  const rm=euler32(local[i*3],local[i*3+1],local[i*3+2]);\n  const p=parents[i];\n  if(p<0){\n   rot[i]=rm;\n   for(let ax=0;ax<3;ax++)joints[i*3+ax]=f(bind[i*3+ax]+root[ax]);\n  }else{\n   rot[i]=mat32(rot[p],rm);\n   const v=[0,1,2].map(ax=>f(bind[i*3+ax]-bind[p*3+ax])), a=rot[p];\n   for(let ax=0;ax<3;ax++){\n    const d=dot32(a[3*ax],a[3*ax+1],a[3*ax+2],...v);\n    joints[i*3+ax]=f(joints[p*3+ax]+d);\n   }\n  }\n }\n return {joints,rotations:rot};\n}\nfunction lbs32(positions,bind,skinIndex,skinWeight,joints,rot){\n const out=new Float32Array(positions.length);\n // Match actual Python order: four stored slots, including zero-weight lanes,\n // relative subtraction f32, product f32 then left-to-right f32 dot, translate,\n // weight and accumulation each f32. No new arithmetic branch in runtime.\n for(let v=0;v<positions.length/3;v++)for(let k=0;k<4;k++){\n  const j=skinIndex[v*4+k],w=skinWeight[v*4+k],m=rot[j];\n  const rel=[0,1,2].map(ax=>f(positions[v*3+ax]-bind[j*3+ax]));\n  for(let ax=0;ax<3;ax++){\n   const rotv=dot32(m[ax*3],m[ax*3+1],m[ax*3+2],...rel);\n   out[v*3+ax]=f(out[v*3+ax]+f(w*f(rotv+joints[j*3+ax])));\n  }\n }\n return out;\n}\nfunction balance32(joints,names,root){\n // Only the existing fixed stand fixture; not a generic support solver.\n const masses=[['hips',.14],['spine_2',.16],['spine_3',.12],['head',.08],\n ['left_arm',.03],['right_arm',.03],['left_leg',.10],['right_leg',.10]];\n const support=['left_foot','right_foot','left_toe_base','right_toe_base'];\n const idx=new Map(names.map((n,i)=>[n,i])),com=[0,0,0],center=[0,0,0];\n let total=0;\n for(const [n,m] of masses){\n  if(!idx.has(n))continue;const j=idx.get(n);total+=m;\n  for(let ax=0;ax<3;ax++)com[ax]=f(com[ax]+f(joints[j*3+ax]*f(m)));\n }\n for(let ax=0;ax<3;ax++)com[ax]=f(com[ax]/f(total));\n for(const n of support){\n  if(!idx.has(n))throw Error('fixed support chain missing');\n  const j=idx.get(n);for(let ax=0;ax<3;ax++)center[ax]=f(center[ax]+joints[j*3+ax]);\n }\n for(let ax=0;ax<3;ax++)center[ax]=f(center[ax]/4);\n return Float32Array.from([f(root[0]+f(center[0]-com[0])*.35),root[1],f(root[2]+f(center[2]-com[2])*.35)]);\n}\nconst result={};\nfor(const [name,c] of Object.entries(req.cases)){\n const a=actorEyeAsset(src,c.state);\n let p=evaluateAnimation('idle',0,undefined,c.posture??undefined,c.gait??undefined,c.pose??undefined);\n p=applyLife(p,0,undefined);\n for(const n of ['left_eye','right_eye']){p.joints[n]??={flex:0,yaw:0,roll:0};p.joints[n].yaw=c.gaze[0];p.joints[n].flex=c.gaze[1];}\n p=applyRom(applyAnatomy(p),a.rig.rom);\n const extras=correctiveWeights(p),local=poseToLocal(p,a.manifest.jointNames);\n const py=Object.fromEntries(Object.entries(c.py).map(([k,v])=>[k,decode(v)]));\n const rest=applyMorphs(a,c.state,extras),rf=rest32(a,c.state,extras);\n const old0=forwardKinematics(a.jointBind,a.jointParent,local,p.root);\n const old1=forwardKinematics(a.jointBind,a.jointParent,local,c.pyRoot);\n const oldF=forwardKinematics(a.jointBind,a.jointParent,py.local,c.pyRoot);\n const staged0=fk32(a.jointBind,a.jointParent,py.local,c.initialRoot);\n const staged1=fk32(a.jointBind,a.jointParent,py.local,c.pyRoot);\n const stagedOwn=fk32(a.jointBind,a.jointParent,local,c.pyRoot);\n const bPy=balance32(py.joints0,a.manifest.jointNames,c.initialRoot);\n const bNative=balance32(old0.joints,a.manifest.jointNames,c.initialRoot);\n const bStaged=balance32(staged0.joints,a.manifest.jointNames,c.initialRoot);\n const ownUnbalanced=fk32(a.jointBind,a.jointParent,local,p.root);\n const bOwn=balance32(ownUnbalanced.joints,a.manifest.jointNames,p.root);\n const complete=fk32(a.jointBind,a.jointParent,local,bOwn);\n const body=(rr,bb,j,ro)=>linearBlendSkin(rr,bb,a.skinIndex,a.skinWeight,j,ro);\n const body32=(rr,bb,j,ro)=>lbs32(rr,bb,a.skinIndex,a.skinWeight,j,ro);\n const pyRot=asMats(py.rotations);\n const out={\n  actual_root:Float32Array.from(p.root), actual_local:local,actual_bind:a.jointBind,\n  actual_rest:rest, diagnostic_rest32:rf,\n  native_j0:old0.joints,native_r0:f32a(old0.rotations),native_j1:old1.joints,native_r1:f32a(old1.rotations),\n  native_j1_pyLocal:oldF.joints,native_r1_pyLocal:f32a(oldF.rotations),\n  native_b0:body(rest,a.jointBind,old0.joints,old0.rotations),\n  native_b1:body(rest,a.jointBind,old1.joints,old1.rotations),\n  native_lbs_on_python_inputs:body(py.rest,py.bind,py.joints,pyRot),\n  diagnostic_lbs32_on_python_inputs:body32(py.rest,py.bind,py.joints,pyRot),\n  diagnostic_fk32_j0:staged0.joints,diagnostic_fk32_r0:f32a(staged0.rotations),\n  diagnostic_fk32_j1:staged1.joints,diagnostic_fk32_r1:f32a(staged1.rotations),\n  diagnostic_fk32_own_local_j1:stagedOwn.joints,diagnostic_fk32_own_local_r1:f32a(stagedOwn.rotations),\n  diagnostic_balance_on_python_j0:bPy,diagnostic_balance_on_native_j0:bNative,diagnostic_balance_on_staged_j0:bStaged,\n  diagnostic_fk32_own_local_j0:ownUnbalanced.joints,diagnostic_fk32_own_local_r0:f32a(ownUnbalanced.rotations),\n  diagnostic_balance_on_own_staged_j0:bOwn,\n  diagnostic_end_to_end:body32(rf,a.jointBind,complete.joints,complete.rotations),\n  diagnostic_same_py_local_root:body32(rf,a.jointBind,staged1.joints,staged1.rotations)\n };\n result[name]=Object.fromEntries(Object.entries(out).map(([k,v])=>[k,encode(v)]));\n if(name===\"athletic\"){\n   let later=evaluateAnimation(\"idle\",.2,undefined,c.posture??undefined,c.gait??undefined,c.pose??undefined);\n   later=applyRom(applyAnatomy(applyLife(later,.2,undefined)),a.rig.rom);\n   result[name].actual_neck_flex_later=later.joints.neck?.flex??0;\n }\n}\nprocess.stdout.write(JSON.stringify(result));"
RUNTIME_PINS={"blender/lib/gnm_io.py":"6333bef7a8abc661453bea07438fed5f230e6846","blender/lib/motion.py":"486238afd07a3807cb420040c82500217c7a44b7","blender/lib/lbs.py":"43e508675bd640c1645156ac80e3928d3a02ea44","presets/athletic_walk.json":"f498609802e6da1125ec3b54f3d1da30d1e98e64","packages/studio/src/gnm/load.ts":"4efa5f24b7fef47ea558a5ba4ca68da11c946388","packages/studio/src/gnm/lbs.ts":"fea10b5a4da1671f6683d0b5bc40f8c7f75e18bb","packages/studio/src/motion/engine.ts":"05d7b590d860256626b0d7134d14769837c4925d","packages/studio/src/motion/life.ts":"e2ec3ea1501d5b2f146b3fabc218952c3d7d06f0","packages/studio/src/humanoid/Humanoid.tsx":"4ed967f7e7903f1e8ee160115460245c93e2ffae"}
ASSET_PINS={"body.bin":"5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7","body.json":"f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b","rig.json":"2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017","parts.bin":"bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4"}
def verify(rt,asset):
    for name,expected in RUNTIME_PINS.items():
        b=(rt/name).read_bytes()
        if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=expected:
            raise ValueError("Main source mismatch "+name)
    for name,expected in ASSET_PINS.items():
        with (asset/name).open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=expected:
                raise ValueError("Asset mismatch "+name)
def enc(a):return base64.b64encode(np.asarray(a,dtype="<f4").tobytes()).decode("ascii")
def dec(s):return np.frombuffer(base64.b64decode(s,validate=True),dtype="<f4")
def cmp(a,b):
    x=np.asarray(a,dtype="<f4").ravel();y=np.asarray(b,dtype="<f4").ravel()
    if x.shape!=y.shape:raise ValueError("Shape mismatch")
    mask=x.view("<u4")!=y.view("<u4")
    return {"different_f32_scalars":int(mask.sum()),"max_abs":float(np.max(np.abs(x.astype(np.float64)-y.astype(np.float64)))),
            "signed_zero_diffs":int(np.sum(mask&(x==0)&(y==0))),"same_bytes":not bool(mask.any())}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runtime",type=Path,required=True)
    ap.add_argument("--asset-dir",type=Path,required=True)
    ap.add_argument("--render-base",type=Path,required=True)
    args=ap.parse_args();rt=args.runtime.resolve();asdir=args.asset_dir.resolve()
    verify(rt,asdir)
    sys.path[:0]=[str(rt/"blender"),str(rt/"tools")]
    from lib.gnm_io import load_gnm_asset,actor_eye_asset,apply_morphs
    from lib.motion import evaluate_animation,solve_pose,balance_root
    from lib.lbs import forward_kinematics,linear_blend_skin,euler_xyz_matrix
    from lib.scene import load_scene
    source=load_gnm_asset(asdir);scene=load_scene(rt/"presets/athletic_walk.json");ch=scene["character"]
    cases={};arrs={}
    for name,state,gaze in (("athletic",ch["morphs"],[0.,0.]),("tall",{**ch["morphs"],"height":1.,"limb_length":1.},[5.,3.])):
        a=actor_eye_asset(source,state)
        animation={**scene["animation"],"clip":"idle","posture":ch.get("posture"),"gait":ch.get("gait"),"pose":ch.get("pose")}
        p=evaluate_animation(animation,0.,motion_root=rt)
        for n in ("left_eye","right_eye"):p.joint(n).yaw,p.joint(n).flex=gaze
        initial=p.root.copy()
        joints,rots,local,extras=solve_pose(a,p)
        assert extras["blink"]==0 and p.support=="stand"
        j0,r0=forward_kinematics(a["joint_bind"],a["joint_parent"],local,initial)
        from types import SimpleNamespace
        bal=balance_root(SimpleNamespace(root=initial,support=p.support),j0,a["manifest"]["jointNames"])
        np.testing.assert_array_equal(bal,p.root)
        rest=apply_morphs(a,state,extras)
        body=lambda j,r:linear_blend_skin(rest,a["joint_bind"],a["skin_index"],a["skin_weight"],j,r)
        b0=body(j0,r0);b1=body(joints,rots)
        print(name,"actual balance pre/post",initial.tolist(),p.root.tolist(),
          "root_only",cmp(b1,b0),"posthoc_translation",cmp(b1,b0+(p.root-initial)),flush=True)
        # Verify actual NumPy dot arithmetic independently, not a speculation.
        for k in range(4):
            idx=a["skin_index"][:,k].astype(np.int32)
            rel=rest-a["joint_bind"][idx]; m=rots[idx]
            actual=np.einsum("nij,nj->ni",m,rel)
            pr=m*rel[:,None,:]
            left=(pr[:,:,0]+pr[:,:,1])+pr[:,:,2];right=pr[:,:,0]+(pr[:,:,1]+pr[:,:,2])
            double=np.sum(m.astype(np.float64)*rel[:,None,:].astype(np.float64),axis=2).astype(np.float32)
            print(name,"einsum actual slot",k,"left_f32",cmp(actual,left),"right_f32",cmp(actual,right),"double",cmp(actual,double),flush=True)
            assert cmp(actual,left)["same_bytes"]
        if name=="athletic":
            later=evaluate_animation(animation,.2,motion_root=rt)
            solve_pose(a,later)
            print("actual Python neck flex t=.2 scalar only",later.joint("neck").flex,flush=True)
        data={"bind":a["joint_bind"],"rest":rest,"local":local,"joints0":j0,"rotations0":r0,
              "joints":joints,"rotations":rots,"body0":b0,"body1":b1,"root1":p.root.copy(),"root0":initial}
        arrs[name]=data
        cases[name]={"state":state,"gaze":gaze,"pose":ch.get("pose"),"gait":ch.get("gait"),"posture":ch.get("posture"),
                     "pyRoot":p.root.tolist(),"initialRoot":initial.tolist(),
                     "py":{k:enc(v) for k,v in data.items() if k in ("bind","rest","local","joints0","joints","rotations")}}
    with np.load(args.render_base,allow_pickle=False) as z:
        assert cmp(z["base"],arrs["athletic"]["body1"])["same_bytes"]
        print("root actual independent rendered base verified",flush=True)
    p=subprocess.run(["node","--experimental-strip-types","--input-type=module","-e",NODE],
                    input=json.dumps({"runtime":str(rt),"asset":str(asdir),"cases":cases}),
                    text=True,capture_output=True,timeout=60)
    if p.returncode:raise RuntimeError("Local Node probe failed: "+p.stderr[-2500:])
    other=json.loads(p.stdout)
    ref={
        "actual_root":"root0","actual_local":"local","actual_bind":"bind","actual_rest":"rest","diagnostic_rest32":"rest",
        "native_j0":"joints0","native_r0":"rotations0","native_j1":"joints","native_r1":"rotations",
        "native_j1_pyLocal":"joints","native_r1_pyLocal":"rotations","native_b0":"body0","native_b1":"body1",
        "native_lbs_on_python_inputs":"body1","diagnostic_lbs32_on_python_inputs":"body1",
        "diagnostic_fk32_j0":"joints0","diagnostic_fk32_r0":"rotations0","diagnostic_fk32_j1":"joints","diagnostic_fk32_r1":"rotations",
        "diagnostic_fk32_own_local_j1":"joints","diagnostic_fk32_own_local_r1":"rotations",
        "diagnostic_balance_on_python_j0":"root1","diagnostic_balance_on_native_j0":"root1","diagnostic_balance_on_staged_j0":"root1",
        "diagnostic_fk32_own_local_j0":"joints0","diagnostic_fk32_own_local_r0":"rotations0","diagnostic_balance_on_own_staged_j0":"root1",
        "diagnostic_end_to_end":"body1","diagnostic_same_py_local_root":"body1",
    }
    for name,data in arrs.items():
        for k,v in other[name].items():
            if k=="actual_neck_flex_later":
                print("actual Studio neck flex t=.2 scalar only",v,flush=True);continue
            value=dec(v); expected=data[ref[k]]
            print(name,k,json.dumps(cmp(expected,value),sort_keys=True),flush=True)
            if k=="actual_local":
                mismatch=np.flatnonzero(expected.ravel().view("<u4")!=value.view("<u4"))
                print(name,"local mismatched axes",
                    [(int(i)//3,"xyz"[int(i)%3],hex(int(expected.ravel().view("<u4")[i])),hex(int(value.view("<u4")[i]))) for i in mismatch],
                    flush=True)
    print("Diagnostic arithmetic variants only; default runtime/source unchanged.",flush=True)
if __name__=="__main__":
    main()
