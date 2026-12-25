"""Private actual Blender base-hem cloth replay with/without display proxy.
2 identical existing solver runs, no rendering or raw arrays persisted.
Uses exact prior setup functions in the original order; source untouched.
"""
from __future__ import annotations
import sys,ast,hashlib,json,runpy,time
from pathlib import Path
import numpy as np
import bpy
PRIOR="0567f4aea6c66d4f8acde87e1effbc7f7d056c9f0e30c3724fe2c3855048b580"
PROXY="f8541cd471f90918ce75fd31d1f259885bafc15349bee535814754b4ac96b7bc"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def emit(k,v):print(k,json.dumps(v,sort_keys=True),flush=True)
def main():
    src,mp=map(Path,sys.argv[sys.argv.index("--")+1:])
    assert sha(src)==PRIOR and sha(mp)==PROXY
    assert bpy.app.version==(4,3,2) and not bpy.app.online_access
    mod=runpy.run_path(str(mp),run_name="exact_proxy_module")
    # Reuse exact earlier authored scene/shape, data source and cloth setup
    # without calling its simulation/analysis/render loops.
    source=src.read_bytes();tree=ast.parse(source);prefix=[]
    for n in tree.body:
        if isinstance(n,ast.ImportFrom) and n.module=="test_gnm_visual_diagnostic":break
        prefix.append(n)
    assert any(isinstance(n,ast.FunctionDef) and n.name=="setup" for n in prefix)
    assert any(isinstance(n,ast.FunctionDef) and n.name=="simulate" for n in prefix)
    ns={"__name__":"exact_prior_cloth_setup","__file__":str(src)}
    old=sys.argv[:];sys.argv=[str(src)]
    try:exec(compile(ast.Module(body=prefix,type_ignores=[]),str(src),"exec"),ns)
    finally:sys.argv=old
    assert all(sha(Path("assets/gnm")/k)==v for k,v in mod["ASSET"].items())
    ns["configure"]("base");rest,initial,F,E=(ns[k] for k in ("rest","initial","F","E"))
    for x,k in ((rest,"REST"),(initial,"POSED"),(F,"TOPO")):
        assert hashlib.sha256(x.tobytes()).hexdigest()==mod[k]
    ids=ns["source_ids"];fid=np.flatnonzero(np.all(ns["faces_all"]>=ns["first"],axis=1))
    proxy=mod["build_proxy"](F,ids,fid)
    # Each run reconstructs exact same physical mesh; no pin, mass, wind,
    # collider, solver iteration, topology or initial state modification.
    # Comparing coarse frame bytes is stricter than a visual comparison.
    def run(use_proxy):
        s,o,m,wind=ns["setup"](True,25,8,4);frames=[];phys=[];transfer=[];metrics=[]
        mins=[];maxs=[];over=0;under=0;pins=0.
        for frame in range(1,26):
            ts=time.perf_counter();s.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get();ob=o.evaluated_get(dg);mesh=ob.to_mesh()
            try:
                assert len(mesh.vertices)==len(initial)
                x=np.empty(len(initial)*3,np.float32);mesh.vertices.foreach_get("co",x);p=ns["back"](x.reshape(-1,3))
            finally:ob.to_mesh_clear()
            phys.append(time.perf_counter()-ts);assert np.isfinite(p).all()
            if frame==1:assert np.array_equal(p,initial)
            b=hashlib.sha256(p.tobytes()).hexdigest();frames.append(b)
            ratio=ns["edge_lengths"](p,E)/ns["rest_e"]
            mins.append(float(ratio.min()));maxs.append(float(ratio.max()));over+=int((ratio>1.08).sum());under+=int((ratio<.92).sum())
            pins=max(pins,float(np.linalg.norm(p[ns["pin"]]-initial[ns["pin"]],axis=1).max()*1000))
            if use_proxy:
                ts=time.perf_counter();q=proxy.transfer(p,np.float32);transfer.append(time.perf_counter()-ts)
                assert q.shape==(1520,3) and np.array_equal(q[:400],p)
                metrics.append(mod["geom_metrics"](proxy,p))
            assert hashlib.sha256(p.tobytes()).hexdigest()==b
        stats=dict(material_min=min(mins),material_max=max(maxs),over_total=over,under_total=under,max_pin_mm=pins)
        # No geometry arrays retained, only aggregate hash/status.
        aggregate=hashlib.sha256("".join(frames).encode()).hexdigest()
        emit("PROXY_REAL_SIM",dict(proxy=use_proxy,frames=len(frames),coarse_frame_sequence_sha256=aggregate,
          same_coarse_dof=True,physical_and_readback_s=sum(phys),**stats,
          transfer_total_s=sum(transfer),sampled_frame_transfer_median_us=float(np.median(transfer)*1e6) if transfer else None,
          max_frame_float32_rounding_m=max(x["float32_rounding_max_m"] for x in metrics) if metrics else None,
          max_frame_float32_parent_plane_m=max(x["float32_parent_plane_max_distance_m"] for x in metrics) if metrics else None,
          max_frame_parent_area_error_m2=max(x["max_parent_area_error_m2"] for x in metrics) if metrics else None,
          max_frame_barycentric_direct_error_m=max(x["max_barycentric_direct_error_m"] for x in metrics) if metrics else None,
          all_render_child_orientations_match=all(x["all_child_orientations_match"] for x in metrics) if metrics else None))
        return frames,stats
    a,aa=run(False);b,bb=run(True);assert a==b and aa==bb
    # Previously observed actual authored baseline gate still fails.
    # This compare is not a new cloth acceptance or a speed benchmark
    # (fixed run ordering and per-frame extra analysis).
    emit("PROXY_REAL_RESULT",dict(all_25_coarse_frame_hashes_exact=True,all_physical_metrics_exact=True,
      no_physics_change=True,old_strain_gate_still_fails=bool(aa["over_total"] or aa["under_total"]),
      no_smoothing_no_render_no_geometry_output=True))
if __name__=="__main__":main()
