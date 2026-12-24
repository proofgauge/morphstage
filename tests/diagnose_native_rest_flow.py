"""Standalone real-asset V2 shape/src/strict checks; no asset or caches written.

blender -b -t 1 --factory-startup --python-exit-code 1 --python \\
    tests/diagnose_native_rest_flow.py -- /absolute/private/verified/gnm
"""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib import character
from lib.scene import load_scene
from lib.gnm_io import load_gnm_asset
from lib.hair_strands import prepare_scalp_binding
from lib.hair_rest_comb_adaptive import _head_orientation,build_scalp_rest_comb,HeadSurface
from lib.hair_rest_flow_isometry import style_native_rest_flow
from lib.hair_triangle_contact import correct_native_triangle_contact

def audit(directory):
    if hashlib.sha256((directory/"body.bin").read_bytes()).hexdigest()!="4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295":
        raise ValueError("Wrong actual calibrated body source")
    a=load_gnm_asset(directory)
    if a["manifest"]["sourceWeightsSha256"]!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
        raise ValueError("Wrong pinned official source")
    character._ASSET=a
    sc=load_scene(ROOT/"presets"/"athletic_walk.json")
    sc["animation"]["clip"]="idle"
    sc["character"].update(hair="short_textured",hair_detail="native_strands",hair_present=True,hair_density=1.,hair_length_m=.10,hair_color="#24190f")
    e=character.evaluate_character(sc,0.)
    b=prepare_scalp_binding(a,1.)
    if len(b.strand_ids)!=120000 or len(np.unique(b.root_faces))!=4720:
        raise ValueError("Unexpected scalp coverage")
    baseline=build_scalp_rest_comb(a,e["rest"],e["body"],style="short_textured",length_m=.10,wind=e["wind_force"],binding=b)
    if baseline.guide_inside_count or baseline.child_radius_gap_failures or not .90<=baseline.guide_arc_min_ratio<=baseline.guide_arc_max_ratio<=1.18:
        raise ValueError("Baseline native comb failed")
    out=style_native_rest_flow(a,e["body"],baseline.bundle,part="left")
    old=baseline.bundle.positions.astype(float); new=out.bundle.positions.astype(float)
    f=b.faces[b.root_faces]; tri=e["body"][b.cap[f]].astype(float)
    roots=np.einsum("ni,nij->nj",b.barycentric.astype(float),tri,optimize=True)
    center,xaxis,back,side=_head_orientation(a,b,e["body"])
    lateral=np.einsum("ni,ni->n",b.barycentric,side[f])>.5
    sign=np.sign((old[:,0]-center)@xaxis)
    def excursion(v):
        x=((v-v[:,:1])@xaxis)*sign[:,None]
        return (np.quantile(x.max(axis=1)[lateral],[.5,.95,.99,1.])*1000).tolist()
    def arcs(v):
        return np.linalg.norm(np.diff(v,axis=1),axis=2).sum(axis=1)
    ratio=arcs(new)/arcs(old)
    exact=np.array_equal(out.bundle.positions[:,0],roots.astype(np.float32))
    same_radius=np.array_equal(out.bundle.radii,baseline.bundle.radii)
    same_first=np.array_equal(out.bundle.positions[:,1],baseline.bundle.positions[:,1])
    field=HeadSurface(a,e["body"],b.cap); proxy=0
    for i in range(0,len(new),8192):
        h=field.query(new[i:i+8192,1:].reshape(-1,3))
        proxy+=int(np.count_nonzero(h.near&(h.signed<out.bundle.radii[i:i+8192,1:].ravel())))
    strict=correct_native_triangle_contact(a,e["body"],out.bundle)
    final=strict.bundle.positions.astype(float)
    finalratio=arcs(final)/arcs(old)
    finalroots=np.array_equal(strict.bundle.positions[:,0],roots.astype(np.float32))
    result=dict(count=len(new),proxy_limited=out.limited_strands,unchanged_rotations=out.retained_original_shafts,
        scored_side_count=int(lateral.sum()),side_old_mm=excursion(old),side_new_mm=excursion(new),
        side_corrected_mm=excursion(final),arc_ratio=[float(ratio.min()),float(ratio.max())],
        final_arc_ratio=[float(finalratio.min()),float(finalratio.max())],
        root=bool(exact),final_root=bool(finalroots),radii=bool(same_radius),first=bool(same_first),
        control_proxy=proxy,strict=bool(strict.accepted),strict_initial=strict.initially.dict(),
        strict_remaining=strict.remaining.dict(),strict_repaired=strict.changed_strands,
        strict_unresolved=strict.failed_routes,strict_proxy=strict.local_proxy_failures,
        strict_arc=strict.arc_guard_failures,strict_kink=strict.kink_guard_failures,
        strict_displacement=strict.displacement_guard_failures,max_correction_mm=strict.max_displacement_m*1000)
    # Independent actual Blender geometry, not a hand-coded interpolation
    # model or extrapolation from eight native control vertices. Compare the
    # same rows in both methods after strict correction. A single violation
    # vetoes adoption; a clear subset cannot certify unchecked curves.
    from dataclasses import replace
    from lib.hair_strands import StrandBundle
    sys.path.insert(0,str(ROOT/"tests"))
    from native_curve_evaluated_probe import evaluated_centerline_counts
    changed=np.flatnonzero(np.any(strict.bundle.positions!=out.bundle.positions,axis=(1,2)))
    ids=np.unique(np.r_[np.arange(0,len(new),193,dtype=np.int64),changed])
    sub_binding=replace(b,strand_ids=b.strand_ids[ids],root_faces=b.root_faces[ids],
                        barycentric=b.barycentric[ids],radius=b.radius[ids])
    def subset(groom):return StrandBundle(groom.positions[ids],groom.radii[ids],sub_binding,groom.guide_count)
    old_strict=correct_native_triangle_contact(a,e["body"],subset(baseline.bundle))
    native0=evaluated_centerline_counts(a,e["body"],old_strict.bundle)
    native=evaluated_centerline_counts(a,e["body"],subset(strict.bundle))
    result.update(actual_native_baseline=native0,actual_native_candidate=native,subset_old_strict=old_strict.accepted)
    print(json.dumps(result),flush=True)
    if not (old_strict.accepted and native["negative_samples"]==0 and native["finite_ray_hits"]==0
            and strict.accepted and not proxy and exact and finalroots and same_radius and same_first
            and np.all((ratio>=.90)&(ratio<=1.18)) and np.all((finalratio>=.90)&(finalratio<=1.18))
            and excursion(final)[-1]<=excursion(old)[-1]):
        raise ValueError("Physical or side-envelope gate failed: hold this style")
    # Geometry only, never a visual or motion pass.

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args)!=1:
        raise ValueError("Pass one verified local pack path after --")
    audit(Path(args[0]))
