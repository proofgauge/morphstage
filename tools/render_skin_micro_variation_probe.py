"""Four private fixed-portrait Cycles CPU research images, no runtime edits."""
from __future__ import annotations

import argparse
from pathlib import Path
import hashlib
import sys,types,time,math,json
from unittest.mock import patch
import numpy as np
import bpy
from mathutils import Vector

MAIN={
  "blender/lib/lighting.py": "e23b22753014fd8acaeb679666bdfb610d1d2b01",
  "blender/lib/scene.py": "27874127706bdfe49ba48697475357aa4034649d",
  "blender/lib/materials.py": "9b4f487ae737df4076e1f2ba0964459d731b9b61",
  "blender/lib/skin_reflectance.py": "d2755b75801e23bb43870da884a2b52d1f228325",
  "blender/lib/gnm_scene.py": "db2a0ddd4bc4457120198349b1754a5f05909b9c",
  "blender/lib/character.py": "53d15e33b0657c53b7473a43bbed921e0a9acb5d",
  "blender/lib/gnm_io.py": "6333bef7a8abc661453bea07438fed5f230e6846",
  "blender/lib/render.py": "1969af8f4457bcd4c9a4173ea3f9fbd5dd37f644",
  "presets/athletic_walk.json": "f498609802e6da1125ec3b54f3d1da30d1e98e64",
  "blender/lib/motion.py": "486238afd07a3807cb420040c82500217c7a44b7",
  "blender/lib/lbs.py": "43e508675bd640c1645156ac80e3928d3a02ea44",
  "blender/lib/looks.py": "4b33726904aba8a6da916aad5002e6661a514436",
  "blender/lib/meshgen.py": "e1aee06ea63982b216745d63019cf2a21e203af7",
  "blender/lib/plant.py": "22704fb76efd239f50638e6113d1b7f603d96d29",
  "blender/lib/eye_materials.py": "ea4eb81c8c06e035ae1dfc826655f333ba067268",
  "schema/morphs.json": "a96e947163d035ad959b5f310abe47cf38c63b57"
}
ASSET={
 "body.bin":"5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7",
 "body.json":"f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b",
 "rig.json":"2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017",
 "parts.bin":"bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4",
}
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def simple(v):
    if isinstance(v,(str,int,float,bool,type(None))):return v
    try:return tuple(float(x) for x in v)
    except (ValueError,TypeError):return str(v)
def socket_records(sockets):
    return [(x.name,x.type,simple(x.default_value) if hasattr(x,"default_value") else None) for x in sockets]
def graph_signature(tree):
    if tree is None:return None
    nodes={}
    for x in tree.nodes:
        props=tuple((k,simple(getattr(x,k))) for k in ("operation","attribute_name","attribute_type","noise_dimensions","blend_type","distribution","subsurface_method") if hasattr(x,k))
        nodes[x.name]=(x.type,props,socket_records(x.inputs),socket_records(x.outputs))
    def ix(s,ss):return next(i for i,v in enumerate(ss) if v==s)
    links=tuple(sorted((l.from_node.name,ix(l.from_socket,l.from_node.outputs),l.to_node.name,ix(l.to_socket,l.to_node.inputs)) for l in tree.links))
    return nodes,links

def geometry_signature():
    result={}
    for o in bpy.context.scene.objects:
        if o.type!="MESH":continue
        mesh=o.data
        h=hashlib.sha256()
        for collection,key,count,kind in ((mesh.vertices,"co",len(mesh.vertices)*3,"<f4"),
                    (mesh.loops,"vertex_index",len(mesh.loops),"<i4"),
                    (mesh.polygons,"material_index",len(mesh.polygons),"<i4")):
            v=np.empty(count,dtype=kind);collection.foreach_get(key,v);h.update(v.tobytes())
        h.update(np.asarray(o.matrix_world,dtype="<f4").tobytes())
        result[o.name]=(h.hexdigest(),len(mesh.vertices),len(mesh.polygons),bool(o.hide_render))
    return result

def non_skin_materials(obj):
    return {x.name:(tuple(m.name if m else None for m in x.data.materials),
                   tuple(graph_signature(m.node_tree) if m and m.use_nodes else None for m in x.data.materials))
            for x in bpy.context.scene.objects if x.type=="MESH" and x!=obj}

def lighting_signature():
    sc=bpy.context.scene
    lights={}
    for o in sc.objects:
        if o.type=="LIGHT":
            d=o.data
            props=tuple((k,simple(getattr(d,k))) for k in ("type","energy","color","angle","size","shape","shadow_soft_size","use_shadow") if hasattr(d,k))
            lights[o.name]=(props,np.asarray(o.matrix_world,dtype="<f4").tobytes(),bool(o.hide_render))
    return (lights,graph_signature(sc.world.node_tree),sc.view_settings.view_transform,sc.view_settings.look,
            sc.view_settings.exposure,sc.view_settings.gamma)
def camera_signature(sc):
    cam=sc.camera;return (tuple(np.asarray(cam.matrix_world,dtype=np.float32).ravel()),cam.data.lens,cam.data.sensor_height,cam.data.sensor_fit)
def load_runtime(rt,args):
    choices={"blender/lib/lighting.py":args.lighting_source,"blender/lib/scene.py":args.scene_source}
    content={}
    for name,wanted in MAIN.items():
        p=choices.get(name) or rt/name
        b=p.read_bytes()
        if blob(b)!=wanted:raise RuntimeError("Unexpected exact main source: "+name)
        content[name]=b
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(rt/"blender")]
    import lib
    # Optional byte-pinned module injection for an archived fixed-fixture
    # runtime checkout whose unrelated code is exactly current main.
    for n in ("lighting","scene"):
        full="lib."+n;path="blender/lib/"+n+".py"
        module=types.ModuleType(full);module.__file__=str(rt/path);module.__package__="lib"
        sys.modules[full]=module;setattr(lib,n,module)
        exec(compile(content[path],module.__file__,"exec"),module.__dict__)

def main():
    p=argparse.ArgumentParser()
    for key in ("runtime","weights","asset-dir","render-base","out"):
        p.add_argument("--"+key,type=Path,required=True)
    # For an exact main checkout omit these flags. Read only already verified
    # b33712c source bytes from an archived local file, never fetch at runtime.
    p.add_argument("--lighting-source",type=Path);p.add_argument("--scene-source",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    rt=args.runtime.resolve();load_runtime(rt,args)
    from lib import character,plant
    from lib.gnm_io import load_gnm_asset
    from lib.scene import load_scene,validate_daylight_angular_diameter
    from lib.gnm_scene import GnmScene,add_ground
    from lib.lighting import setup_lighting,apply_view_grade
    from lib.render import configure_render
    from diagnose_skin_micro_variation import facial_weight,apply_variation,PREFIX,MASK_ATTR
    for name,wanted in ASSET.items():
        if sha(args.asset_dir/name)!=wanted:raise ValueError("Unexpected original fixed-eye pack")
    asset=load_gnm_asset(args.asset_dir)
    with np.load(args.render_base,allow_pickle=False) as z:base=z["base"].copy()
    w,report=facial_weight(args.weights,asset)
    print("MICRO_SOURCE_MASK",json.dumps(report),flush=True)
    s=load_scene(rt/"presets/athletic_walk.json")
    s["animation"]["clip"]="idle"
    s["render"].update(width=800,height=800,samples=24,format="png_seq",device="CPU")
    s["lighting"].setdefault("sun",{})["angular_diameter_deg"]=12.0
    validate_daylight_angular_diameter(s)
    original=character.evaluate_animation
    def exact_gaze(*aa,**kk):
        pose=original(*aa,**kk)
        for n in ("left_eye","right_eye"):pose.joint(n).yaw=0;pose.joint(n).flex=0
        return pose
    with patch.object(character,"get_asset",lambda:asset),patch.object(character,"evaluate_animation",exact_gaze),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
        scene=GnmScene();_,_,e=scene.build(s,0.)
    if e["body"].tobytes()!=base.tobytes():raise RuntimeError("Prior actual fixed base differs")
    for k in ("hair","beard"):
        if k in scene.objects:scene.objects[k].hide_render=True
    add_ground(s);light=s["lighting"];setup_lighting(light,None,float(light.get("hdri_strength",.6)),"photoreal");apply_view_grade(light)
    sun=bpy.data.objects.get("MS_Sun")
    if sun is None or abs(sun.data.angle-math.radians(12))>1e-6:raise RuntimeError("Formal 12 degree extended daylight not applied")
    eyes=e["body"][asset["masks"]["eye"]|asset["masks"]["cornea"]];em=eyes.mean(0)
    target=Vector((float(em[0]),float(-em[2]),float(em[1]-.012)))
    cd=bpy.data.cameras.new("BlinkAuditCamera");cd.lens=58;cd.sensor_fit="VERTICAL";cd.sensor_height=24
    cam=bpy.data.objects.new("BlinkAuditCamera",cd);bpy.context.collection.objects.link(cam);bpy.context.scene.camera=cam
    def view(yaw):
        angle=math.radians(yaw);dist=.53
        cam.location=target+Vector((math.sin(angle)*dist,-math.cos(angle)*dist,.005))
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
        bpy.context.view_layer.update()
    out=args.out.resolve();out.mkdir(exist_ok=False,parents=True)
    configure_render(s,out);sc=bpy.context.scene;sc.render.threads_mode="FIXED";sc.render.threads=2;sc.cycles.use_denoising=False;sc.cycles.seed=47
    if sc.cycles.device!="CPU":raise RuntimeError("CPU-only")
    skin=scene.objects["skin"];mesh=skin.data;original_mat=mesh.materials[0]
    before_graph=graph_signature(original_mat.node_tree);before_attrs=tuple((x.name,x.domain,x.data_type) for x in mesh.attributes)
    assert apply_variation(original_mat,mesh,w,strength=0)["exact_noop"]
    assert graph_signature(original_mat.node_tree)==before_graph and tuple((x.name,x.domain,x.data_type) for x in mesh.attributes)==before_attrs
    bpy.context.view_layer.update()
    geo=geometry_signature();other=non_skin_materials(skin);rig=lighting_signature()
    cams={};times={}
    print("MICRO_EXACT_BASE",dict(vertices=len(base),geometry_objects=len(geo),unchanged_default_graph=True,skin=e["colors"]["skin"],sun_angle=float(sun.data.angle),sun_energy=float(sun.data.energy)),flush=True)
    def render(tag,yaw):
        view(yaw)
        cs=camera_signature(sc)
        if tag=="baseline":cams[yaw]=cs
        else:assert cams[yaw]==cs
        assert geo==geometry_signature() and other==non_skin_materials(skin) and rig==lighting_signature()
        assert sc.cycles.seed==47 and sc.cycles.samples==24 and sc.render.resolution_x==sc.render.resolution_y==800
        sc.render.filepath=str(out/f"{tag}-{yaw}.png")
        t=time.perf_counter();bpy.ops.render.render(write_still=True);times[f"{tag}-{yaw}"]=time.perf_counter()-t
        assert geo==geometry_signature() and other==non_skin_materials(skin) and rig==lighting_signature()
        print("MICRO_MATCHED_RENDER",tag,yaw,times[f"{tag}-{yaw}"],"geometry_eye_light_camera_readback_exact",flush=True)
    # Defined comparison pairs; render originals before modifying a copied material.
    for yaw in (7,30):render("baseline",yaw)
    trial=original_mat.copy();trial.name="MS_ResearchMicroSkin"
    assert graph_signature(trial.node_tree)==before_graph
    mesh.materials[0]=trial
    change=apply_variation(trial,mesh,w,1.)
    nodes,links=graph_signature(trial.node_tree)
    oldnodes,oldlinks=before_graph
    assert all(nodes[name]==oldnodes[name] for name in oldnodes)
    only_old=tuple(x for x in links if x[0] in oldnodes and x[2] in oldnodes)
    removed=set(oldlinks)-set(only_old);extra=set(only_old)-set(oldlinks)
    # Existing nodes and socket values intact; just the dry input link replaced,
    # new links to that dry input and old unlinked base color. No material-layer
    # normal, IOR/SSS, coat, wetness or other old link replacement.
    assert len(removed)==1 and not extra
    assert not any(name.startswith(PREFIX) for name in oldnodes)
    assert graph_signature(original_mat.node_tree)==before_graph
    assert mesh.attributes.get(MASK_ATTR) is not None
    print("MICRO_CANDIDATE_GRAPH",json.dumps(dict(**change,only_original_link_removed=list(removed),old_nodes_values_exact=True,original_material_exact=True),sort_keys=True),flush=True)
    for yaw in (7,30):render("candidate",yaw)
    mesh.materials[0]=original_mat;mesh.attributes.remove(mesh.attributes[MASK_ATTR])
    assert graph_signature(original_mat.node_tree)==before_graph
    assert tuple((x.name,x.domain,x.data_type) for x in mesh.attributes)==before_attrs
    assert geo==geometry_signature() and other==non_skin_materials(skin) and rig==lighting_signature()
    print("MICRO_PROBE_DONE",json.dumps(dict(times=times,geometry_eye_non_skin_lights_exact=True,original_graph_restored=True,default_strength_zero_exact=True,cpu_threads=2,spp=24)),flush=True)
if __name__=="__main__":main()
