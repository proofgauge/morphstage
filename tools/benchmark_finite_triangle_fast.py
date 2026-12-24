"""Explicit CPU/RSS benchmark of scalar vs fast finite-triangle diagnostics
on the prior authorized athletic overhead research fixture.

No production solver, no new cloth/body/pose, no uploaded source geometry.
The wide scope is the entire selected right proximal source sleeve material
band, including pinned path vertices, and every incident triangle.
"""
from pathlib import Path
import argparse,json,sys,time,resource,multiprocessing as mp,traceback
import numpy as np
import diagnose_finite_triangle_contact as F
import diagnose_finite_triangle_fast as Q

WITNESSES=[([5191,5849],[11118,11776]),([5191,5192],[11118,11119]),([6770,6772],[12768,12770])]

def isolated(channel,mode,args,kw):
    """Fork only read-only fixture, measure child process CPU/peak RSS.
    Send row IDs/decisions; no disk or asset transfer."""
    try:
        begin=time.perf_counter();cpu=time.process_time()
        mem0=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        f=F.audit if mode=="scalar" else Q.audit
        rows,metrics=f(*args,**kw)
        mem1=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        metrics.update(elapsed_s=time.perf_counter()-begin,cpu_s=time.process_time()-cpu,
                       rss_before_KiB=mem0,rss_peak_KiB=mem1,rss_peak_additional_KiB=max(0,mem1-mem0))
        channel.send((rows,metrics,None))
    except BaseException:
        channel.send((None,None,traceback.format_exc()))
    finally:channel.close()
def benchmark(args,kw):
    ctx=mp.get_context("fork")
    out=[]
    for mode in ("scalar","fast"):
        recv,send=ctx.Pipe(duplex=False)
        p=ctx.Process(target=isolated,args=(send,mode,args,kw));p.start();send.close()
        rows,metrics,error=recv.recv();recv.close();p.join()
        if error or p.exitcode!=0:raise RuntimeError(error or "child failed")
        print(json.dumps({"phase":"process","mode":mode,"metrics":metrics},allow_nan=False),flush=True)
        out.append((rows,metrics))
    scalar,sm=out[0];fast,fm=out[1]
    return dict(parity=Q.parity(scalar,fast),scalar=sm,fast=fm,
        speedup_cpu=sm["cpu_s"]/max(fm["cpu_s"],1e-12),
        speedup_elapsed=sm["elapsed_s"]/max(fm["elapsed_s"],1e-12),
        strict_pairs=[list(k) for k,v in sorted(fast.items()) if v["contact"]=="strict_interior_cross"],
        deficit_pairs=sum(v["clearance"]=="deficit" for v in fast.values()))

def run(args):
    sys.path[:0]=[str(args.research_root/"blender"),str(args.research_root/"tools"),str(args.research_root/"tests")]
    import diagnose_overhead_projection_causes as I
    import diagnose_overhead_local_material as M
    import diagnose_actual_overhead_reach as H
    from lib.gnm_io import load_gnm_asset
    from export_gnm import _load_gnm
    old=load_gnm_asset(args.asset_dir);model=_load_gnm(args.weights)
    source,_,_=H.prepare_poisson_candidate(model,old);D,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]=="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    raised,st,c=I.capture(source,D,ep,scene,profiles["athletic"],True)
    assert M.assert_gate(raised)=={"body":"PASS","layer":"PASS"}
    top=M.top(raised);T=top["indices"].reshape(-1,3).astype(int);skin=source["parts"]["skin"].reshape(-1,3).astype(int)
    assert all(top["sources"][np.array(e)].tolist()==ids for e,ids in WITNESSES)
    # Entire proximal selected right sleeve (including all pinned vertices)
    # plus all incident faces. No contact-count-dependent selection.
    ids,progress,paths,Er,free=M.material_selection(source,top)
    chosen=np.zeros(len(top["sources"]),bool);chosen[ids[progress<=M.SCOPE]]=True
    wide=np.flatnonzero(chosen[T].any(1));small=np.unique(np.concatenate([np.flatnonzero((T==e[0]).any(1)&(T==e[1]).any(1)) for e,_ in WITNESSES]))
    body=c["body"];Z=c["final"];X=c["input"]
    summary=dict(phase="scope",fixture="actual 1d97152 135° athletic legacy pose",material_source_scope_rows=int(chosen.sum()),
        wide_face_count=len(wide),small_face_count=len(small),skin_faces=len(skin),top_faces=len(T),legacy_gate=M.assert_gate(raised),
        source_corrective_sha256=meta["sha256_le_f32"],world_coordinates_unchanged=True)
    print(json.dumps(summary),flush=True)
    results={}
    # Exact old/new pairs for the already established small pre/final and
    # shared topology+self fixture, followed by the whole proximal band.
    for label,cloth,other,ot,r,sel,same in (
       ("small_pre_body",X,body,skin,F.BODY_CLEARANCE,small,False),
       ("small_final_body",Z,body,skin,F.BODY_CLEARANCE,small,False),
       ("small_final_self",Z,Z,T,0.,small,True),
       ("wide_final_body",Z,body,skin,F.BODY_CLEARANCE,wide,False)):
        if args.scope=="wide" and not label.startswith("wide"):continue
        if args.scope=="small" and label.startswith("wide"):continue
        print(json.dumps({"phase":"begin","query":label}),flush=True)
        result=benchmark((cloth,T,other,ot,r),{"selected":sel,"same_mesh":same})
        results[label]=result
        print(json.dumps({"phase":"query_result","query":label,"record":result},allow_nan=False),flush=True)
    print(json.dumps({"phase":"complete","queries":list(results),"physical_pass":False,"no_source_geometry_saved":True}),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--research-root",type=Path,required=True);p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True);p.add_argument("--scope",choices=("small","wide","all"),default="all")
    run(p.parse_args())
