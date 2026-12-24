"""Re-evaluate exactly one historical blink margin fixture under main ocular bind.

Requires a checkout of the verified old research branch and the current
main runtime checkout, plus the already verified local official pack/decoder.
No production source is changed. The old scripts execute in memory with one
actor-eye-bind insertion, no change to source expression, solver or gates.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
from pathlib import Path
import runpy
import sys

FIXED = {
    "tools/diagnose_gnm_blink_shell.py": "fbb34998bb8841ae6aa129d6cd6ae01ce5682290",
    "tools/diagnose_gnm_blink_cache.py": "d8cda640c686bd4cd394d5e43cb1dedac37ca10e",
    "tools/diagnose_gnm_blink_self_contact.py": "8217b186f3efc2483f3e809402d407c2bf392443",
    "tools/diagnose_gnm_blink_margin.py": "9a89d505e667fead6461ddedaca7e507c2bc9dbe",
    "blender/lib/cornea_ray.py": "a5a5f475f465bec43ddf85888c2d331e51d58118",
}
RUNTIME = {
    "blender/lib/gnm_io.py":"6333bef7a8abc661453bea07438fed5f230e6846",
    "blender/lib/motion.py":"486238afd07a3807cb420040c82500217c7a44b7",
    "blender/lib/lbs.py":"43e508675bd640c1645156ac80e3928d3a02ea44",
    "tools/export_gnm.py":"865293c69770d0de83631770dfe1c0621ec3efbe",
    "tests/test_face_relief.py":"c183b58cb7f7c95dbd46bf393e018e08695c3ec2",
    "presets/athletic_walk.json":"f498609802e6da1125ec3b54f3d1da30d1e98e64",
}
ASSET = {
    "body.bin":"5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7",
    "body.json":"f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b",
    "rig.json":"2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017",
    "parts.bin":"bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4",
}


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def checked(root, hashes):
    result={}
    for name,sha in hashes.items():
        data=(root/name).read_bytes()
        if git_blob(data)!=sha:
            raise ValueError("Unexpected source revision: " + name)
        result[name]=data
    return result


def main(argv=None, *, verified_margin_bytes=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runtime",type=Path,required=True)
    ap.add_argument("--research",type=Path,required=True)
    ap.add_argument("--weights",type=Path,required=True)
    ap.add_argument("--decoder",type=Path,required=True)
    ap.add_argument("--asset-dir",type=Path,required=True)
    args=ap.parse_args(argv)
    rt=args.runtime.resolve(); research=args.research.resolve()
    # Optional in-memory exact source injection is solely for read-only
    # environments with a verified archived margin file, not arbitrary code.
    if verified_margin_bytes is None:
        old=checked(research,FIXED)
    else:
        key="tools/diagnose_gnm_blink_margin.py"
        if git_blob(verified_margin_bytes)!=FIXED[key]:
            raise ValueError("Unexpected archived margin source")
        old=checked(research,{k:v for k,v in FIXED.items() if k!=key})
        old[key]=verified_margin_bytes
    checked(rt,RUNTIME)
    for name,sha in ASSET.items():
        if hashlib.sha256((args.asset_dir/name).read_bytes()).hexdigest()!=sha:
            raise ValueError("Unexpected exact ocular-pivot pack: " + name)
    sys.path[:0]=[str(rt/p) for p in ("blender","tools","tests")]
    import numpy as np
    import lib
    import lib.gnm_io
    import lib.motion
    import lib.lbs
    import lib.scene
    import export_gnm
    import test_face_relief
    # Preload the only historical helper not present in main. Its source is
    # exact verified research content and contains no asset or network IO.
    ray=research/"blender/lib/cornea_ray.py"
    spec=importlib.util.spec_from_file_location("lib.cornea_ray",ray)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    for module in (lib.gnm_io,lib.motion,lib.lbs,lib.scene,export_gnm,test_face_relief):
        if not Path(module.__file__).resolve().is_relative_to(rt):
            raise RuntimeError("Unexpected runtime import " + module.__name__)
    print("EXACT_CURRENT_RUNTIME",rt,
          "exact_research_blobs",FIXED,
          "fixed_fixture athletic, WINK138, amplitude1, explicit eye gaze 0/0",flush=True)
    old_run=runpy.run_path
    lookup={str((research/name).resolve()):name for name in FIXED if name.startswith("tools/")}

    def execute(path, run_name=None, **kwargs):
        p=Path(path).resolve()
        key=lookup.get(str(p))
        if key is None:
            return old_run(str(p),run_name=run_name,**kwargs)
        source=old[key].decode("utf-8")
        if key=="tools/diagnose_gnm_blink_shell.py":
            old_line="j,r,local,corr=solve_pose(a,pose)"
            assert source.count(old_line)==1
            source=source.replace(old_line,
                "from lib.gnm_io import actor_eye_asset\n"
                "assert a['eye_bind'] is not None\n"
                "base_a=a\n"
                "a=actor_eye_asset(a,ch['morphs'])\n"
                "other=~np.isin(np.arange(len(a['joint_bind'])),a['eye_bind'][0])\n"
                "assert np.array_equal(a['joint_bind'][other],base_a['joint_bind'][other])\n"
                +old_line)
            # Ensure exact main preset, not a different historical one.
            old_preset="scene=load_scene(P/'presets/athletic_walk.json');ch=scene['character']"
            assert source.count(old_preset)==1
            source=source.replace(old_preset,
                "scene=load_scene(pathlib.Path("+repr(str(rt))+")/'presets/athletic_walk.json');ch=scene['character']")
        ns={"__name__":run_name or "__main__","__file__":str(p)}
        exec(compile(source,str(p),"exec"),ns)
        return ns

    runpy.run_path=execute
    before_argv=sys.argv[:]
    sys.argv=[str(research/"tools/diagnose_gnm_blink_margin.py"),
              "--weights",str(args.weights.resolve()),"--decoder",str(args.decoder.resolve()),
              "--asset-dir",str(args.asset_dir.resolve()),"--actor","athletic",
              "--candidate","138","--scale","1","--phase","0",".25",".5",".75","1",
              "--gaze-yaw","0","--gaze-flex","0"]
    try:
        final=execute(sys.argv[0],run_name="__main__")
    finally:
        runpy.run_path=old_run
        sys.argv=before_argv
    print("CURRENT_PACK_MARGIN_GATE",final["margin_peak_gate"],final["margin_dense_gate"],flush=True)
    if final["margin_dense_gate"]:
        # Existing guard verifies each requested sample independently. This
        # does not claim swept continuous-time or a generic blink.
        base=final["preview_base"]
        movable=final["movable"]
        for phase in (0.,.25,.5,.75,1.):
            result=(base+final["margin_preview_delta"](phase)).astype(np.float32)
            assert np.array_equal(result[~movable],base[~movable])
            check=final["margin_check_render_coordinates"](result)
            print("CURRENT_PACK_RENDER_SAMPLE",phase,"strict/sensitivity",len(check["strict_pairs"]),
                  len(check["sensitivity_pairs"]),"shape",check["shape"],
                  "radial",check["contact"],"outside",check["outside_eye_max_m"],flush=True)
    return final


if __name__=="__main__":
    main()
