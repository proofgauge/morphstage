"""Reproduce actual full-pool sampled contact; offline, no raw-asset output.

Blender 4.3: blender -b -t 1 --factory-startup --python-exit-code 1 \\
  --python tests/diagnose_adaptive_native_walk.py -- /absolute/path/to/gnm
Use a privately exported, verified official restored/calibrated runtime pack.
This tests discrete evaluations, NOT finite smoothed curves or all frames.
"""
from pathlib import Path
import hashlib
import json
import sys
import time
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib import character
from lib.scene import load_scene
from lib.gnm_io import load_gnm_asset
from lib.hair_strands import prepare_scalp_binding
from lib.hair_rest_comb_adaptive import build_scalp_rest_comb
from lib.hair_triangle_contact import correct_native_triangle_contact

def main(directory):
    digest=hashlib.sha256((directory/"body.bin").read_bytes()).hexdigest()
    if digest!="4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295":
        raise ValueError("Requires the exact verified locally exported calibrated head pack")
    asset=load_gnm_asset(directory)
    if asset["manifest"]["sourceWeightsSha256"]!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
        raise ValueError("Unexpected official source identity")
    character._ASSET=asset
    scene=load_scene(ROOT/"presets"/"athletic_walk.json")
    scene["character"].update(hair="short_textured",hair_detail="native_strands",
        hair_present=True,hair_density=1.,hair_length_m=.10,hair_color="#24190f")
    binding=prepare_scalp_binding(asset,1.)
    if len(binding.strand_ids)!=120000 or len(np.unique(binding.root_faces))!=4720:
        raise ValueError("Unexpected actual full-coverage root pool")
    failures=0
    for t in (0.,.125,.25,.375):
        pose=character.evaluate_character(scene,t)
        at=time.process_time()
        rest=build_scalp_rest_comb(asset,pose["rest"],pose["body"],binding=binding,
            style="short_textured",length_m=.1,wind=pose["wind_force"])
        strict=correct_native_triangle_contact(asset,pose["body"],rest.bundle)
        tri=pose["body"][binding.cap[binding.faces[binding.root_faces]]].astype(np.float64)
        canonical=np.einsum("ni,nid->nd",binding.barycentric.astype(np.float64),tri,optimize=True)
        root=rest.bundle.positions[:,0]
        root_max=float(np.linalg.norm(root-canonical,axis=1).max())
        same_roots=np.array_equal(strict.bundle.positions[:,0],root)
        same_radii=np.array_equal(strict.bundle.radii,rest.bundle.radii)
        okay=bool(strict.accepted and rest.guide_inside_count==0 and rest.child_radius_gap_failures==0
            and .90<=rest.guide_arc_min_ratio<=rest.guide_arc_max_ratio<=1.18 and root_max<=5e-7
            and same_roots and same_radii)
        failures+=not okay
        print(json.dumps(dict(t=t,pass_sampled=okay,checked=strict.checked_strands,
            before=strict.initially.dict(),after=strict.remaining.dict(),repaired=strict.changed_strands,
            failed_routes=strict.failed_routes,old_proxy_fail=strict.local_proxy_failures,
            arc_fail=strict.arc_guard_failures,kink_fail=strict.kink_guard_failures,
            displacement_fail=strict.displacement_guard_failures,original_guide_inside=rest.guide_inside_count,
            original_radius_fail=rest.child_radius_gap_failures,canonical_root_max_m=root_max,
            root_exact_through_repair=bool(same_roots),radii_exact_through_repair=bool(same_radii),
            length_ratio=[strict.arc_min_ratio,strict.arc_max_ratio],max_offset_m=strict.max_displacement_m,
            pose_wind=pose["wind_force"].tolist(),process_cpu_s=time.process_time()-at)),flush=True)
    if failures:
        raise ValueError(f"{failures} actual pose(s) failed; do not adopt")

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args)!=1:
        raise ValueError("Pass one local verified runtime pack directory after --")
    main(Path(args[0]))
