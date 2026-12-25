"""Exact prior portrait: one facial-core subsurface-weight isolation control.
No new skin candidate: zero SSS is not human skin. Geometry, ocular/lid,
other material sockets, noise, lighting and camera remain identical.
"""
from __future__ import annotations
import argparse,hashlib,json,math,runpy,sys,time
from pathlib import Path
from unittest.mock import patch
import numpy as np
import bpy
from mathutils import Vector
FIXTURE_BLOB="d2b1bac4e45d9381275fdd1eff74f400bf797244"
MASK_BLOB="28462a688cc2a5436fe4a5ce1970f3755eda7588"
MASK="MS_SSSDiagnosticFaceCore"
AOVS=("SSSCore","SSSWeight","SSSRest")
PAS=("Image","DiffDir","DiffInd","DiffCol","GlossDir","GlossInd","GlossCol")
LUMA=np.array([.2126,.7152,.0722])
def checked(p,want):
    b=p.read_bytes();h=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    if h!=want:raise ValueError("Unexpected pinned fixture")
    return runpy.run_path(str(p),run_name="research_dependency")
def mesh_scale(source,a,base,w):
    with np.load(source,allow_pickle=False) as z:
        tri=z["triangles"].astype(np.int64).reshape(-1,3);p=z["template_vertex_positions"].astype(np.float64)
        names=z["expression_names"].tolist();gn=z["vertex_group_names"].tolist();G=z["vertex_groups"]
    core=w>0;f=tri[core[tri].all(1)]
    def stats(p,f):
        edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
        length=np.linalg.norm(p[edges[:,1]]-p[edges[:,0]],axis=1)*1000
        area=np.linalg.norm(np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),axis=1)*5e5
        return dict(faces=len(f),edges=len(edges),edge_mm_min_p10_p50_p90_max=np.quantile(length,[0,.1,.5,.9,1]).tolist(),
            area_mm2_p10_p50_p90=np.quantile(area,[.1,.5,.9]).tolist(),edges_le_0p4mm=int((length<=.4).sum()),edges_le_1p2mm=int((length<=1.2).sum()))
    print("SSS_SOURCE_SCALE",json.dumps(dict(raw_template=stats(p,f),exact_runtime_neutral=stats(a["positions"].astype(np.float64),f),
        exact_portrait=stats(base.astype(np.float64),f),expression_names_region_audit={k:sum(n.startswith(k) for n in names) for k in ("left_eye_region_","right_eye_region_","lower_face_region_")},
        named_smile_expr=sum("smile" in n.lower() for n in names),no_geometry_written=True),sort_keys=True),flush=True)
    # Read-only mechanics of the pre-existing authored corrective on the
    # exporter/runtime neutral mesh; no new expression pose or eye edit.
    rest=a["positions"].astype(np.float64);d=a["correctives"]["smile"].astype(np.float64)
    rec={};face_mask=(G[gn.index("skin_exterior")]>0)&(G[gn.index("head")]>0)&(G[gn.index("skin")]>0)
    for regionlist in (("forehead_region",),("left_cheek_region","right_cheek_region"),("chin_region",),("left_zygomatic_region","right_zygomatic_region")):
        region=np.logical_or.reduce([G[gn.index(x)]>0 for x in regionlist])&face_mask
        ff=tri[region[tri].all(1)];edges=np.unique(np.sort(np.concatenate([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]),axis=1),axis=0)
        e0=rest[edges[:,1]]-rest[edges[:,0]];dv=d[edges[:,1]]-d[edges[:,0]]
        # This is only existing 0.2 authored-corrective edge strain, not
        # a measured 3D major strain or an assertion a smile is natural.
        er=np.linalg.norm(e0+.2*dv,axis=1)/np.linalg.norm(e0,axis=1)-1
        rec["+".join(regionlist)]=dict(edges=len(edges),max_abs_percent=float(np.abs(er).max()*100),p95_abs_percent=float(np.quantile(np.abs(er),.95)*100),mean_abs_percent=float(np.abs(er).mean()*100))
    print("SSS_EXISTING_CORRECTIVE_READONLY",json.dumps(dict(existing_corrective_0p2_edge_strain=rec,not_human_major_strain=True,no_render_geometry_change=True),sort_keys=True),flush=True)
def add_observation(mat,control):
    n,L=mat.node_tree.nodes,mat.node_tree.links;b=next(x for x in n if x.type=="BSDF_PRINCIPLED")
    sw=b.inputs["Subsurface Weight"]
    assert not sw.is_linked and abs(float(sw.default_value)-.18)<1e-6
    def node(kind,name):
        x=n.new(kind);x.name="SSSDiag_"+name;return x
    m=node("ShaderNodeAttribute","Core");m.attribute_name=MASK
    def math(op,a,c,name):
        x=node("ShaderNodeMath",name);x.operation=op
        for i,v in enumerate((a,c)):
            if type(v) in (int,float):x.inputs[i].default_value=v
            else:L.new(v,x.inputs[i])
        return x.outputs[0]
    weight0=float(sw.default_value);weight=weight0
    if control:
        weight=math("MULTIPLY",math("SUBTRACT",1.,m.outputs["Fac"],"OneMinusCore"),weight0,"OnlySSSWeight")
        L.new(weight,sw)
    def aov(name,sock,typ):
        x=node("ShaderNodeOutputAOV",name);x.aov_name=name;L.new(sock,x.inputs[typ])
    aov("SSSCore",m.outputs["Fac"],"Value")
    aov("SSSWeight",math("MULTIPLY",weight,m.outputs["Fac"],"MaskedWeight"),"Value")
    rest=next(x for x in n if x.type=="ATTRIBUTE" and x.attribute_name=="MS_SkinRestMeters")
    v=node("ShaderNodeVectorMath","MaskedRest");v.operation="SCALE";L.new(rest.outputs["Vector"],v.inputs[0]);L.new(m.outputs["Fac"],v.inputs["Scale"])
    aov("SSSRest",v.outputs["Vector"],"Color")
def compositor(sc):
    vl=bpy.context.view_layer
    for name in AOVS:
        a=vl.aovs.add();a.name=name;a.type="COLOR" if name=="SSSRest" else "VALUE"
    for k in ("diffuse_direct","diffuse_indirect","diffuse_color","glossy_direct","glossy_indirect","glossy_color"):setattr(vl,"use_pass_"+k,True)
    sc.use_nodes=True;t=sc.node_tree;t.nodes.clear();rs=t.nodes.new("CompositorNodeRLayers")
    c=t.nodes.new("CompositorNodeComposite");t.links.new(rs.outputs["Image"],c.inputs["Image"])
    f=t.nodes.new("CompositorNodeOutputFile");f.file_slots.clear();f.format.file_format="OPEN_EXR";f.format.color_mode="RGB";f.format.color_depth="32";f.format.exr_codec="ZIP"
    for name in AOVS+PAS:
        f.file_slots.new(name);s=f.file_slots[-1];s.path=name+"-";s.use_node_format=True;s.save_as_render=False
        assert rs.outputs.get(name) is not None,name
        t.links.new(rs.outputs[name],f.inputs[-1])
    return f
def exr(folder,name,res):
    fs=list(folder.glob(name+"-*.exr"));assert len(fs)==1,(name,fs)
    im=bpy.data.images.load(str(fs[0]),check_existing=False)
    try:
        im.colorspace_settings.name="Non-Color";assert tuple(im.size)==(res,res)
        a=np.empty(res*res*im.channels,np.float32);im.pixels.foreach_get(a)
        a=a.reshape(res,res,im.channels)[...,:3].astype(np.float64);assert np.isfinite(a).all();return a
    finally:bpy.data.images.remove(im)
def measure(folder,res):
    P={name:exr(folder,name,res) for name in AOVS+PAS};m=P["SSSCore"][...,0]
    valid=m>.995;assert valid.sum()>200 and m.min()>-1e-5 and m.max()<1.0001
    q=P["SSSRest"]/np.maximum(m[...,None],1e-9);W=P["SSSWeight"][...,0]/np.maximum(m,1e-9)
    D=(P["DiffDir"]+P["DiffInd"])*P["DiffCol"];G=(P["GlossDir"]+P["GlossInd"])*P["GlossCol"];I=P["Image"]
    def metrics(rgb):
        Y=rgb@LUMA;M=float(Y[valid].mean());assert M>0
        bands=[]
        for lo,hi in ((.12,.45),(.45,1.2),(1.2,3.),(3.,6.)):
            dy=[]
            for step in (1,2,4,8,16):
                for axis in (0,1):
                    A=(slice(None,-step),slice(None)) if axis==0 else (slice(None),slice(None,-step))
                    B=(slice(step,None),slice(None)) if axis==0 else (slice(None),slice(step,None))
                    dr=np.linalg.norm(q[B]-q[A],axis=2)*1000
                    ok=valid[A]&valid[B]&(dr>=lo)&(dr<hi)
                    if np.any(ok):dy.append((Y[B]-Y[A])[ok])
            ds=np.concatenate(dy) if dy else np.empty(0)
            bands.append(dict(rest_mm=[lo,hi],pairs=len(ds),normalized_rms=None if not len(ds) else float(np.sqrt(np.mean(ds*ds))/M)))
        return dict(mean_luma=M,luma_percentiles=np.quantile(Y[valid],[.05,.5,.95]).tolist(),metric_difference_bands=bands)
    r=dict(core_full_pixels=int(valid.sum()),core_weighted_pixels=float(m.sum()),core_SSS_input_min_max=float(W[valid].min()),core_SSS_input_max=float(W[valid].max()),
        beauty=metrics(I),diffuse_plus_sss=metrics(D),gloss=metrics(G))
    return r,P
def main():
    p=argparse.ArgumentParser()
    for k in ("runtime","weights","asset-dir","render-base","out","fixture-probe","mask-probe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--lighting-source",type=Path);p.add_argument("--scene-source",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    f=checked(a.fixture_probe,FIXTURE_BLOB);mask=checked(a.mask_probe,MASK_BLOB)
    rt=a.runtime.resolve();f["load_runtime"](rt,a)
    from lib import character,plant
    from lib.gnm_io import load_gnm_asset
    from lib.scene import load_scene,validate_daylight_angular_diameter
    from lib.gnm_scene import GnmScene,add_ground
    from lib.lighting import setup_lighting,apply_view_grade
    from lib.render import configure_render
    for name,h in f["ASSET"].items():assert f["sha"](a.asset_dir/name)==h
    asset=load_gnm_asset(a.asset_dir)
    with np.load(a.render_base,allow_pickle=False) as z:base=z["base"].copy()
    w,report=mask["facial_weight"](a.weights,asset);print("SSS_MASK",json.dumps(report),flush=True)
    mesh_scale(a.weights,asset,base,w)
    s=load_scene(rt/"presets/athletic_walk.json");s["animation"]["clip"]="idle"
    RES=640;SPP=16
    s["render"].update(width=RES,height=RES,samples=SPP,format="png_seq",device="CPU")
    s["lighting"].setdefault("sun",{})["angular_diameter_deg"]=12.;validate_daylight_angular_diameter(s)
    orig=character.evaluate_animation
    def gaze(*aa,**kk):
        p=orig(*aa,**kk)
        for n in ("left_eye","right_eye"):p.joint(n).yaw=0;p.joint(n).flex=0
        return p
    with patch.object(character,"get_asset",lambda:asset),patch.object(character,"evaluate_animation",gaze),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
        scene=GnmScene();_,_,e=scene.build(s,0.)
    assert e["body"].tobytes()==base.tobytes()
    for k in ("hair","beard"):
        if k in scene.objects:scene.objects[k].hide_render=True
    add_ground(s);light=s["lighting"];setup_lighting(light,None,float(light.get("hdri_strength",.6)),"photoreal");apply_view_grade(light)
    sun=bpy.data.objects.get("MS_Sun");assert abs(sun.data.angle-math.radians(12))<1e-6
    em=e["body"][asset["masks"]["eye"]|asset["masks"]["cornea"]].mean(0);target=Vector((float(em[0]),float(-em[2]),float(em[1]-.012)))
    cd=bpy.data.cameras.new("SSSControlCamera");cd.lens=58;cd.sensor_fit="VERTICAL";cd.sensor_height=24
    cam=bpy.data.objects.new("SSSControlCamera",cd);bpy.context.collection.objects.link(cam);bpy.context.scene.camera=cam
    def view(yaw):
        r=math.radians(yaw);cam.location=target+Vector((math.sin(r)*.53,-math.cos(r)*.53,.005))
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();bpy.context.view_layer.update()
    out=a.out.resolve();out.mkdir(exist_ok=False,parents=True);configure_render(s,out);sc=bpy.context.scene
    sc.render.threads_mode="FIXED";sc.render.threads=2;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False;sc.cycles.seed=47
    assert sc.cycles.device=="CPU";view(7)
    skin=scene.objects["skin"];mesh=skin.data;original=mesh.materials[0];sig=f["graph_signature"]
    g0=sig(original.node_tree);attrs=tuple((x.name,x.domain,x.data_type) for x in mesh.attributes)
    geo=f["geometry_signature"]();other=f["non_skin_materials"](skin);lighting=f["lighting_signature"]()
    m=mesh.attributes.new(MASK,type="FLOAT",domain="POINT");m.data.foreach_set("value",w)
    back=np.empty(len(w),np.float32);m.data.foreach_get("value",back);assert back.tobytes()==w.tobytes()
    baseline=original.copy();baseline.name="SSS_OriginalWithAOV";add_observation(baseline,False)
    control=original.copy();control.name="SSS_OneDiagnosticControl";add_observation(control,True)
    for mat in (baseline,control):
        cn,cl=sig(mat.node_tree);on,ol=g0
        assert all(cn[k]==on[k] for k in on) and set(ol)=={x for x in cl if x[0] in on and x[2] in on}
    assert not next(x for x in baseline.node_tree.nodes if x.type=="BSDF_PRINCIPLED").inputs["Subsurface Weight"].is_linked
    assert next(x for x in control.node_tree.nodes if x.type=="BSDF_PRINCIPLED").inputs["Subsurface Weight"].is_linked
    cp=compositor(sc);times={};stats={}
    def safe():
        return geo==f["geometry_signature"]() and other==f["non_skin_materials"](skin) and lighting==f["lighting_signature"]() and sig(original.node_tree)==g0
    def render(tag,mat,yaw):
        view(yaw);mesh.materials[0]=mat;bpy.context.view_layer.update();cam0=f["camera_signature"](sc);assert safe()
        name=f"{tag}-{yaw}";folder=out/(name+"-passes");folder.mkdir();cp.base_path=str(folder);sc.render.filepath=str(out/(name+".png"))
        t=time.perf_counter();bpy.ops.render.render(write_still=True);times[name]=time.perf_counter()-t;assert safe() and f["camera_signature"](sc)==cam0
        stat,P=measure(folder,RES);stats[name]=stat
        print("SSS_ACTUAL",name,json.dumps(stat,sort_keys=True),flush=True)
        return cam0,P
    for yaw in (7,30):
        c0,p0=render("baseline",baseline,yaw);c1,p1=render("control",control,yaw);assert c0==c1
        same={n:np.array_equal(p0[n],p1[n]) for n in ("SSSCore","SSSRest")};assert all(same.values()),same
        m0=p0["SSSCore"][...,0]>.995
        dif=p1["Image"][m0]-p0["Image"][m0]
        print("SSS_MATCHED",yaw,json.dumps(dict(source_aovs_exact=same,baseline_spp=SPP,
            raw_linear_rgb_mae=float(np.abs(dif).mean()),raw_linear_rgb_rmse=float(np.sqrt(np.mean(dif*dif))),
            max_abs_channel=float(np.abs(dif).max()),matched_camera_geo_lighting_exact=True),sort_keys=True),flush=True)
    mesh.materials[0]=original;mesh.attributes.remove(mesh.attributes[MASK]);assert tuple((x.name,x.domain,x.data_type) for x in mesh.attributes)==attrs and safe()
    print("SSS_DONE",json.dumps(dict(times=times,all_geometry_eye_lid_light_camera_exact=True,original_skin_graph_exact_restored=True,
        control_only_not_candidate=True,cpu_threads=2,res=RES,spp=SPP)),flush=True)
if __name__=="__main__":main()
