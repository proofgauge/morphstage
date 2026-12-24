"""Fixed-source blink cache validation prototype, local memory only.

Not a runtime API, installer, renderer, or production cache format.
The only issuer is the exact previously approved local 61-phase geometry
diagnostic; this prototype consumes its local in-memory verified result.
Node receives the same canonical arrays through local stdin to test
application bytes, not to claim actual Studio source parity.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys

import numpy as np

NODE="// Node-only audit of the fixed-cache *application* contract. No runtime integration.\n// Input arrives through local stdin. Only aggregate results are written.\nimport {readFileSync} from 'node:fs';\nimport {createHash,timingSafeEqual} from 'node:crypto';\nconst req=JSON.parse(readFileSync(0,'utf8'));\nconst bytes=(s)=>Buffer.from(s,'base64');\nconst sha=(b)=>createHash('sha256').update(b).digest();\nconst eq=(a,b)=>a.length===b.length&&timingSafeEqual(a,b);\nconst magic=Buffer.from('MSBLC001');\nconst H=120,N=37105,K=3652,P=61,STRIDE=12;\nconst fail=(m)=>{throw Error(m)};\nfunction decodeAndApply(cache,context,base,support,receipt,phase,legacyBlink){\n  // Make detached, immutable-by-convention local copies, never expose them.\n  cache=Buffer.from(cache);base=Buffer.from(base);support=Buffer.from(support);\n  if(!Number.isInteger(phase)||phase<0||phase>=P)fail('phase ordinal');\n  if(legacyBlink!==0)fail('legacy blink must be zero');\n  if(base.length!==N*STRIDE||support.length!==K*4||context.length!==32||receipt.length!==32)fail('trusted input sizes');\n  if(cache.length!==H+K*4+P*K*STRIDE)fail('cache length');\n  if(!eq(sha(cache),receipt))fail('trusted receipt mismatch');\n  if(!eq(cache.subarray(0,8),magic)||cache.readUInt32LE(8)!==N||\n     cache.readUInt32LE(12)!==K||cache.readUInt32LE(16)!==P||cache.readUInt32LE(20)!==3)fail('header');\n  if(!eq(cache.subarray(24,56),context)||!eq(cache.subarray(56,88),sha(base))||\n     !eq(cache.subarray(88,120),sha(support)))fail('context/base/support mismatch');\n  if(!eq(cache.subarray(H,H+K*4),support))fail('source index mismatch');\n  let prev=-1;\n  for(let i=0;i<K;i++){\n    const idx=support.readUInt32LE(i*4);\n    if(idx<=prev||idx>=N)fail('invalid source index order');\n    prev=idx;\n    if(!eq(cache.subarray(H+K*4+i*STRIDE,H+K*4+(i+1)*STRIDE),base.subarray(idx*STRIDE,(idx+1)*STRIDE)))fail('frame0 not exact open');\n  }\n  for(let i=0;i<base.length;i+=4)if(!Number.isFinite(base.readFloatLE(i)))fail('nonfinite base');\n  for(let i=H+K*4;i<cache.length;i+=4)if(!Number.isFinite(cache.readFloatLE(i)))fail('nonfinite cache coordinate');\n  const result=Buffer.from(base);\n  const offset=H+K*4+phase*K*STRIDE;\n  for(let i=0;i<K;i++){\n    const idx=support.readUInt32LE(i*4);\n    cache.copy(result,idx*STRIDE,offset+i*STRIDE,offset+(i+1)*STRIDE);\n  }\n  return result;\n}\nconst cache=bytes(req.cache),context=bytes(req.context),base=bytes(req.base),support=bytes(req.support),receipt=bytes(req.receipt);\nconst expected=req.hashes;\nlet pass=0;\nfor(let phase=0;phase<P;phase++){\n  const got=decodeAndApply(cache,context,base,support,receipt,phase,0);\n  if(sha(got).toString('hex')!==expected[phase])fail('canonical application differs '+phase);\n  pass++;\n}\nfunction changed(b,index){const x=Buffer.from(b);x[index]^=1;return x}\nconst rejected=[];\nfunction expectReject(name,args){\n  try{decodeAndApply(...args)}catch(err){rejected.push(name);return}\n  fail('should reject '+name);\n}\nconst A=[cache,context,base,support,receipt,0,0];\nfor(const phase of [-1,61,.5,NaN,Infinity,'1',true,null]){const a=A.slice();a[5]=phase;expectReject('phase:'+String(phase),a)}\nfor(const [name,pos,val] of [\n  ['wrong context',1,changed(context,0)],['different base bit',2,changed(base,0)],\n  ['different source support',3,changed(support,0)],['wrong external receipt',4,changed(receipt,0)],\n  ['payload tamper',0,changed(cache,cache.length-1)],['truncated',0,cache.subarray(0,cache.length-1)],\n  ['legacy blink nonzero',6,.01]\n]){const a=A.slice();a[pos]=val;expectReject(name,a)}\n// Structure must still fail with a simulated trusted-but-malformed generator\n// receipt. A self-hash is never permission to trust an actual imported file.\nfor(const [name,mut] of [\n  ['bad count',b=>b.writeUInt32LE(62,16)],\n  ['bad source index',b=>b.writeUInt32LE(37105,H)],\n  ['nonfinite sample',b=>b.writeUInt32LE(0x7fc00000,H+K*4+K*STRIDE)],\n  ['modified frame0',b=>b[H+K*4]^=1]\n]){const b=Buffer.from(cache);mut(b);const a=A.slice();a[0]=b;a[4]=sha(b);expectReject(name,a)}\nconsole.log(JSON.stringify({canonical_application_frames:pass,rejected:rejected.length,rejection_cases:rejected}));\n"
MAGIC=b"MSBLC001"
N=37105
K=3652
P=61
HEADER=struct.Struct("<8sIIII32s32s32s")
PAYLOAD_BYTES=HEADER.size+K*4+P*K*12
ASSET_NAMES=("body.bin","body.json","rig.json","parts.bin")
SOURCE_ID=b"fixed-athletic-portrait:t0:eye0/0:main6dbea3ac5936777a7155c223e513bf612f831d08:review9ec47b334aaa10d474a8e17a986070f710164c3f:WINK138:scale1"
ADAPTER_BLOB="aa35e889cf85a4a3a00c770306fcd630a235c6da"


def digest(b): return hashlib.sha256(b).digest()


def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()


def same(a,b): return hmac.compare_digest(a,b)


def file_digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").digest()


def le_array(x,dtype,shape):
    a=np.asarray(x)
    if a.dtype!=np.dtype(dtype) or a.shape!=shape or not a.flags.c_contiguous:
        raise ValueError("Exact canonical dtype/shape/layout required")
    if a.dtype.kind=="f" and not np.isfinite(a).all():
        raise ValueError("Nonfinite canonical coordinates")
    return a.tobytes(order="C")


def context_key(source,base,indices,asset_dir,weights,decoder):
    """Length-prefixed canonical context for this fixed fixture.

    Computed from actual runtime state, not an unverified scene label.
    No generic projection of a different actor into this fixture.
    All fields are deliberate, including signed zero and byte endianness.
    """
    a=source["a"];state=source["ch"]["morphs"]; names=a["manifest"]["morphs"]
    if set(state)!=set(names):raise ValueError("Complete exact actor morph vector required")
    vals=np.array([state[n] for n in names],dtype="<f8")
    if not np.isfinite(vals).all() or np.any((vals<0)|(vals>1)):raise ValueError("Invalid actor morph")
    corr_names=a["manifest"]["correctives"];corr=source["corr"]
    if set(corr)!=set(corr_names) or corr["blink"]!=0:
        raise ValueError("Exact unclipped open corrective inputs required")
    extras=np.array([corr[n] for n in corr_names],dtype="<f8")
    pose=source["pose"]
    local=np.asarray(source["local"],dtype="<f4")
    for n in ("left_eye","right_eye"):
        joint=pose.joint(n)
        if joint.yaw!=0 or joint.flex!=0 or np.any(local[a["manifest"]["jointNames"].index(n)]!=0):
            raise ValueError("Not the fixed approved zero gaze")
    # Byte-level lengths eliminate separator/canonical JSON ambiguity.
    pieces=[
        ("source-contract",SOURCE_ID),
        ("adapter-git-blob",bytes.fromhex(ADAPTER_BLOB)),
        *[(f"asset-{name}",file_digest(asset_dir/name)) for name in ASSET_NAMES],
        ("weights",file_digest(weights)),
        ("semantic-decoder",file_digest(decoder)),
        ("morph-order",json.dumps(names,separators=(",",":"),ensure_ascii=True).encode("ascii")),
        ("morph-f64-le",vals.tobytes()),
        ("corrective-order",json.dumps(corr_names,separators=(",",":"),ensure_ascii=True).encode("ascii")),
        ("corrective-f64-le",extras.tobytes()),
        ("pose-root-f32-le",np.asarray(pose.root,dtype="<f4").tobytes()),
        ("pose-orient-f32-le",np.asarray(pose.orient,dtype="<f4").tobytes()),
        ("support-mode",str(pose.support).encode("utf-8")),
        ("actor-bind-f32-le",le_array(np.asarray(a["joint_bind"],dtype="<f4"),"<f4",(64,3))),
        ("local-euler-f32-le",le_array(local,"<f4",(64,3))),
        ("posed-joints-f32-le",le_array(np.asarray(source["j"],dtype="<f4"),"<f4",(64,3))),
        ("posed-rotations-f32-le",le_array(np.asarray(source["r"],dtype="<f4"),"<f4",(64,3,3))),
        ("open-rest-f32-le",le_array(np.asarray(source["rest"],dtype="<f4"),"<f4",(N,3))),
        ("open-posed-f32-le",le_array(base,"<f4",(N,3))),
        ("ocular-support-ids-u32-le",le_array(indices,"<u4",(K,))),
    ]
    h=hashlib.sha256(b"MSBlinkFixedContext-v1\0")
    for name,data in pieces:
        n=name.encode("ascii")
        h.update(struct.pack("<II",len(n),len(data)));h.update(n);h.update(data)
    return h.digest()


def verify_support(indices,asset,official_mask):
    # The source mask is supplied by the trusted original official expression
    # evaluator. No payload-defined membership.
    if not np.array_equal(indices,np.flatnonzero(official_mask).astype("<u4")):
        raise ValueError("Unexpected official expression support")
    masks=asset["masks"]
    if not np.all(masks["skin"][indices]&masks["head"][indices]) or any(
        np.any(masks[name][indices]) for name in ("eye","cornea","teeth","tongue")
    ):
        raise ValueError("Non-target support")


def assemble(base,indices,frames,context):
    """Issuer called only *after* exact local geometry verification.

    Not a general file-trust oracle. Receipt returned to trusted caller
    separately from cache bytes and never accepted from a downloaded file.
    """
    b=le_array(base,"<f4",(N,3))
    idx=le_array(indices,"<u4",(K,))
    coords=le_array(frames,"<f4",(P,K,3))
    if len(context)!=32:raise ValueError("Exact context width")
    if not np.array_equal(frames[0].view("<u4"),base[indices].view("<u4")):
        raise ValueError("Frame zero is not actual exact open")
    payload=HEADER.pack(MAGIC,N,K,P,3,context,digest(b),digest(idx))+idx+coords
    assert len(payload)==PAYLOAD_BYTES
    return payload,digest(payload)


def apply_sample(payload,context,base,indices,receipt,phase,legacy_blink):
    """Reject rather than fallback. No interpolation or phase rounding."""
    if type(phase) is not int or not 0<=phase<P:
        raise ValueError("Exact integer phase ordinal only")
    if not isinstance(legacy_blink,(float,int)) or isinstance(legacy_blink,bool) or legacy_blink!=0:
        raise ValueError("Legacy baked blink must be exactly zero")
    b=le_array(base,"<f4",(N,3));idx=le_array(indices,"<u4",(K,))
    payload=bytes(payload)
    if len(context)!=32 or len(receipt)!=32 or len(payload)!=PAYLOAD_BYTES:
        raise ValueError("Invalid trusted context or payload size")
    if not same(digest(payload),receipt):
        raise ValueError("Receipt hash mismatch")
    magic,n,k,p,c,ctx,bhash,ihash=HEADER.unpack_from(payload)
    if (magic,n,k,p,c)!=(MAGIC,N,K,P,3):
        raise ValueError("Invalid fixed header")
    if not same(ctx,context) or not same(bhash,digest(b)) or not same(ihash,digest(idx)):
        raise ValueError("Actor/source/base/context mismatch")
    if np.any(indices[1:]<=indices[:-1]) or np.any(indices>=N):
        raise ValueError("Invalid official support indices")
    end=HEADER.size+K*4
    if not same(payload[HEADER.size:end],idx):
        raise ValueError("Cache contains untrusted source indices")
    values=np.frombuffer(payload,dtype="<f4",offset=end).reshape(P,K,3)
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite cache coordinate")
    if not np.array_equal(values[0].view("<u4"),base[indices].view("<u4")):
        raise ValueError("Frame zero is not actual exact open")
    result=base.copy()
    result[indices]=values[phase]
    return result


def flip(data,index):
    b=bytearray(data);b[index]^=1;return bytes(b)


def prove_rejections(args):
    rejected=[]
    def reject(name,*args):
        try:apply_sample(*args)
        except (ValueError,TypeError):rejected.append(name);return
        raise RuntimeError("Failed to reject "+name)
    for phase in (-1,61,.5,float("nan"),float("inf"),"1",True,None):
        x=list(args);x[5]=phase;reject("phase:"+str(phase),*x)
    for name,i,value in (
        ("wrong context",1,flip(args[1],0)),
        ("different base bit",2,np.frombuffer(flip(args[2].tobytes(),0),dtype="<f4").reshape(N,3).copy()),
        ("changed source support",3,np.frombuffer(flip(args[3].tobytes(),0),dtype="<u4").copy()),
        ("wrong receipt",4,flip(args[4],0)),
        ("payload tamper",0,flip(args[0],len(args[0])-1)),
        ("truncated",0,args[0][:-1]),("legacy blink nonzero",6,.01)
    ):
        x=list(args);x[i]=value;reject(name,*x)
    # Test malformed structure even if a simulated *trusted* issuer bugs
    # and signs malformed bytes. No external receipt is trusted in reality.
    for name,offset,val in (
        ("bad frame count",16,62),("bad support index",HEADER.size,37105),
        ("nonfinite sample",HEADER.size+K*4+K*12,0x7fc00000),
        ("frame0 mismatch",HEADER.size+K*4,None)
    ):
        b=bytearray(args[0])
        if val is None:b[offset]^=1
        else:struct.pack_into("<I",b,offset,val)
        x=list(args);x[0]=bytes(b);x[4]=digest(x[0]);reject(name,*x)
    return rejected


def main(argv=None, *, adapter_bytes=None, verified_margin_bytes=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--adapter",type=Path,required=True)
    ap.add_argument("--runtime",type=Path,required=True)
    ap.add_argument("--research",type=Path,required=True)
    ap.add_argument("--weights",type=Path,required=True)
    ap.add_argument("--decoder",type=Path,required=True)
    ap.add_argument("--asset-dir",type=Path,required=True)
    ap.add_argument("--render-base",type=Path,required=True)
    args=ap.parse_args(argv)
    ab=args.adapter.read_bytes() if adapter_bytes is None else adapter_bytes
    if blob(ab)!=ADAPTER_BLOB:raise ValueError("Use exact verified earlier adapter")
    ns={"__name__":"fixed_cache_issuer","__file__":str(args.adapter)}
    exec(compile(ab,str(args.adapter),"exec"),ns)
    opts=[]
    for k in ("runtime","research","weights","decoder","asset_dir"):
        opts.extend(["--"+k.replace("_","-"),str(getattr(args,k))])
    result=ns["main"](opts,verified_margin_bytes=verified_margin_bytes)
    if not result["margin_peak_gate"] or not result["margin_dense_gate"] or len(result["new_positions"])!=P:
        raise RuntimeError("Offline numerical proof not complete; no cache issued")
    source=result["ns"]["source"]
    base=np.ascontiguousarray(result["preview_base"],dtype="<f4")
    indices=np.asarray(result["ns"]["active_ids"],dtype="<u4")
    verify_support(indices,source["a"],source["movable"])
    frames=np.ascontiguousarray(result["new_positions"],dtype="<f4")
    assert frames.shape==(P,K,3)
    context=context_key(source,base,indices,args.asset_dir,args.weights,args.decoder)
    payload,receipt=assemble(base,indices,frames,context)
    # Reconstruct the actual exact full-source numeric output from each
    # cached row, and independently recheck the original gate.
    active=np.zeros(N,dtype=bool);active[indices]=True
    frame_hash=[]
    chosen={}
    worst=[1.,1.,1.,1.,0.]
    for ordinal in range(P):
        frame=apply_sample(payload,context,base,indices,receipt,ordinal,0.)
        if not np.array_equal(frame[~active].view("<u4"),base[~active].view("<u4")):
            raise RuntimeError("Non-target byte leak")
        checks=result["margin_check_render_coordinates"](frame)
        if (checks["strict_pairs"] or checks["sensitivity_pairs"] or any(checks["shape"][4:])
                or checks["contact"][1] or checks["contact"][0]>1e-7 or checks["outside_eye_max_m"]!=0):
            raise RuntimeError("Reconstructed exact sample failed original gate")
        shape=checks["shape"]
        worst=[min(worst[0],shape[0]),max(worst[1],shape[1]),min(worst[2],shape[2]),
               max(worst[3],shape[3]),max(worst[4],checks["contact"][0])]
        frame_hash.append(digest(frame.tobytes()).hex())
        if ordinal in (0,30,60):chosen[ordinal]=frame
    with np.load(args.render_base,allow_pickle=False) as z:
        if not np.array_equal(z["base"].view("<u4"),base.view("<u4")):
            raise RuntimeError("Independently rendered source base differs")
        for i,k in ((0,"phase_0.0"),(30,"phase_0.5"),(60,"phase_1.0")):
            if not np.array_equal(chosen[i].view("<u4"),z[k].view("<u4")):
                raise RuntimeError("Independent actual rendered sample differs "+k)
    reject=prove_rejections((payload,context,base,indices,receipt,0,0.))
    enc=lambda b:base64.b64encode(b).decode("ascii")
    request={"cache":enc(payload),"context":enc(context),"base":enc(base.tobytes()),
             "support":enc(indices.tobytes()),"receipt":enc(receipt),"hashes":frame_hash}
    node=subprocess.run(["node","--input-type=module","-e",NODE],
                       input=json.dumps(request),text=True,capture_output=True,timeout=90)
    if node.returncode:raise RuntimeError("Independent canonical application test failed "+node.stderr[-1200:])
    report=json.loads(node.stdout)
    print("FIXED_CACHE_LOCAL_ONLY",dict(bytes=len(payload),phases=P,source_vertices=K,context_sha256=context.hex(),
          payload_sha256=receipt.hex(),worst_edge_area_relative_radial=worst,
          exact_reconstructed_geometry=P,independently_rendered_samples=3,python_rejected=len(reject),
          canonical_node=report),flush=True)
    print("HOLD for current Studio runtime: identical canonical input application is not actual runtime parity.")
    # Raw cache/receipt not exposed through this function or printed.

if __name__=="__main__":
    main()
