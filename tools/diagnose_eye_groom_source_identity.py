"""Local-only eye/groom composition diagnostic on a genuine combined GNM pack.

No render, download or pack generation. Compare fixed neutral bindings, then
exercise actual native Blender objects on four authored sample times. The
unchanged local scalp and oral/cornea gates are NOT full continuous contact.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib import gnm_scene
from lib.character import get_asset
from lib.facial_controls import REGIONS
from lib.facial_groom import prepare_facial_binding
from lib.gnm_io import actor_eye_asset, load_gnm_asset
from lib.hair_strands import hex_to_rgb, prepare_scalp_binding, srgb_to_linear
from lib.scene import load_scene, validate_scene_dict


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same_roots(a, b, prefix=False):
    """Exact neutral sampled faces, IDs and barycentrics; density keeps prefix."""
    for name in ("cap", "faces"):
        require(np.array_equal(getattr(a, name), getattr(b, name)), f"Binding {name} differs")
    for name in ("strand_ids", "root_faces", "barycentric", "radius"):
        x, y = getattr(a, name), getattr(b, name)
        if prefix:
            y = y[:len(x)]
        require(x.dtype == y.dtype and x.shape == y.shape and x.tobytes() == y.tobytes(),
                f"Binding {name} differs")


def root_readback(builder, name, binding, color):
    skin = builder.objects["skin"].data.vertices
    xy = np.empty(len(skin)*3, np.float32)
    skin.foreach_get("co", xy)
    xy = xy.reshape(-1, 3)
    obj = builder.objects[name]
    n = len(binding.strand_ids)
    require(len(obj.data.curves) == n and len(obj.data.points) == n*8, "Native count differs")
    points = np.empty(n*8*3, np.float32)
    obj.data.attributes["position"].data.foreach_get("vector", points)
    expected = np.einsum("ni,nid->nd", binding.barycentric,
                         xy[binding.cap[binding.faces[binding.root_faces]]])
    error = float(np.linalg.norm(points.reshape(n,8,3)[:,0]-expected,axis=1).max())
    require(error < 5e-7, "Native root detached from actual posed skin")
    shader = next(x for x in obj.data.materials[0].node_tree.nodes if x.type == "BSDF_HAIR_PRINCIPLED")
    actual = tuple(shader.inputs["Color"].default_value)
    require(np.allclose(actual, (*srgb_to_linear(hex_to_rgb(color)),1.),atol=1e-6),
            "Wrong actual native hair color")
    return {"count":n,"root_error_m":error,"linear_color":actual}


def run(face_pack: Path, profile: str, roots_only=False):
    scene = load_scene(ROOT / "presets/athletic_walk.json")
    scene["render"].update(engine="cycles", format="png_seq", device="CPU")
    ch = scene["character"]
    if profile == "tall":
        ch["morphs"].update(height=1., limb_length=1.)
    ch.update(hair_detail="native_strands",hair_density=.45,hair_present=True,
              hair_length_m=.035,hair_color="#332211",facial_groom_detail="native_strands",
              facial_brows=dict(present=True,density=.15,length_m=.006,color="#442200"),
              facial_jaw=dict(present=True,density=.15,length_m=.016,color="#332211"),
              facial_mustache=dict(present=True,density=.15,length_m=.012,color="#221100"))
    scene=validate_scene_dict(scene)
    ch=scene["character"]
    source, old = get_asset(), load_gnm_asset(face_pack)
    require(source["eye_bind"] is not None and source.get("facial_groom_groups"),
            "Install genuine combined pack first")
    require(old["eye_bind"] is None and old.get("facial_groom_groups"),
            "Need the matching original facial-only pack")
    require(all(np.array_equal(old[k],source[k]) for k in
                ("positions","normals","indices","joint_bind","skin_weight","skin_index")),
            "Source geometry differs")
    oldroots={"hair":prepare_scalp_binding(old,.45)}
    groups=old["facial_groom_groups"]
    for r in REGIONS:
        oldroots["facial_"+r]=prepare_facial_binding(old,groups,r,density=.15)
    actor=actor_eye_asset(source,ch["morphs"])
    require(actor is not source and not np.array_equal(actor["joint_bind"],source["joint_bind"]),
            "The actual authored eye bind must change")
    same_roots(oldroots["hair"],prepare_scalp_binding(actor,.45))
    for r in REGIONS:
        same_roots(oldroots["facial_"+r],prepare_facial_binding(actor,source["facial_groom_groups"],r,density=.15))
    print("NEUTRAL_ROOTS_EXACT",profile,{k:len(v.strand_ids) for k,v in oldroots.items()},flush=True)

    if roots_only:
        return
    import bpy
    builder=gnm_scene.GnmScene()
    captured={}
    original=gnm_scene.evaluate_character
    def capture(*a,**kw):
        e=original(*a,**kw)
        require(e["source_asset"] is source and e["asset"] is not source,
                "Actor/source lifecycle did not preserve identities")
        captured.update(e)
        return e
    def read():
        bindings={"hair":builder._hair_bindings["hair"]} if "hair" in builder._hair_bindings else {}
        for k,state in builder._facial_runtime.states.items():
            require(state["source_asset"] is source,"Facial state cached actor view")
            bindings[k]=state["binding"]
        if "hair" in bindings:
            require(builder._hair_sources["hair"] is source,"Scalp cached wrong source")
        pointers={k:builder.objects[k].as_pointer() for k in bindings}
        stats={k:root_readback(builder,k,v,ch["hair_color"] if k=="hair" else ch[k]["color"])
               for k,v in bindings.items()}
        require(captured["asset"]["joint_bind"].tobytes()==actor["joint_bind"].tobytes(),
                "Actual evaluated eyes no longer use actor bind")
        return bindings,pointers,stats
    started=time.monotonic()
    with patch.object(gnm_scene,"evaluate_character",capture):
        for i,t in enumerate((0.,.125,.25,.375)):
            if i==1:
                ch.update(hair_length_m=.040,hair_color="#443322")
                ch["facial_brows"].update(length_m=.008,color="#665544")
            elif i==2:
                ch.update(hair_density=.50)
                ch["facial_jaw"]["density"]=.3
                ch["facial_mustache"]["present"]=False
            elif i==3:
                ch.update(hair_present=False)
                for r in REGIONS:
                    ch["facial_"+r]["present"]=False
            if i==0:
                builder.build(scene,t)
            else:
                builder.update(scene,t)
            bindings,pointers,stats=read()
            if i==0:
                require(set(bindings)==set(oldroots),"Native region missing")
                for k in bindings:
                    same_roots(oldroots[k],bindings[k])
                first,fp=bindings,pointers
            elif i==1:
                require(pointers==fp and all(bindings[k] is first[k] for k in bindings),
                        "Recreated native object or binding across same density")
            elif i==2:
                require(set(bindings)=={"hair","facial_brows","facial_jaw"},"Wrong density/absence state")
                for k in ("hair","facial_jaw"):
                    require(pointers[k]!=fp[k],"Density did not replace native object")
                    same_roots(first[k],bindings[k],prefix=True)
                require(pointers["facial_brows"]==fp["facial_brows"],"Unchanged brow replaced")
            else:
                require(not bindings and not any(o.name.startswith(("MS_NativeHair_","MS_NativeFacial_")) for o in bpy.data.objects),
                        "Native curves remain after explicit absence")
            print("NATIVE_ACTUAL",profile,t,json.dumps({"stats":stats,
                "scalp":builder.hair_diagnostics,"facial":builder.facial_diagnostics,
                "wall_s":time.monotonic()-started}),flush=True)
    print("LIFECYCLE_SAMPLED_PASS",profile,flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--face-pack",type=Path,required=True)
    ap.add_argument("--profile",choices=("athletic","tall"),default="athletic")
    ap.add_argument("--roots-only",action="store_true",help="Compare bindings without Blender object allocation")
    args=ap.parse_args()
    run(args.face_pack,args.profile,args.roots_only)
