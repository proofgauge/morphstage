"""Private two-view matched normal field proof. No production changes."""
from __future__ import annotations
import argparse
from pathlib import Path
import hashlib
import sys,runpy,time,math,json
from unittest.mock import patch
import numpy as np
import bpy
from mathutils import Vector

PREVIOUS_FIXTURE="d2b1bac4e45d9381275fdd1eff74f400bf797244"
PREVIOUS_MASK="28462a688cc2a5436fe4a5ce1970f3755eda7588"
AOVS=("RM_Mask","RM_Slope2","RM_Angle","RM_BadDot","RM_Rough","RM_N0","RM_N1","RM_Rest","RM_Height")
LIGHTS=("DiffDir","DiffInd","DiffCol","GlossDir","GlossInd","GlossCol")
LUMA=np.array([.2126,.7152,.0722],np.float64)

def checked(path,want):
    b=path.read_bytes();got=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    if got!=want:raise ValueError("Unexpected previously verified fixture source "+path.name)
    return runpy.run_path(str(path),run_name="scale_probe_dependency")

def add_measurement(mat,mask_name,control=False):
    n,L=mat.node_tree.nodes,mat.node_tree.links
    b=next(x for x in n if x.type=="BSDF_PRINCIPLED")
    def node(kind,label):
        x=n.new(kind);x.name="RM_Diagnostic_"+label;return x
    geo=node("ShaderNodeNewGeometry","Geometry")
    if not control and (not b.inputs["Normal"].is_linked or b.inputs["Normal"].links[0].from_node.type!="BUMP"):
        raise ValueError("Actual existing Bump normal must be used")
    if control and b.inputs["Normal"].is_linked:raise ValueError("Bump-off control incorrectly wired")
    normal=b.inputs["Normal"].links[0].from_socket if not control else geo.outputs["Normal"]
    def normalized(sock,label):
        x=node("ShaderNodeVectorMath",label);x.operation="NORMALIZE";L.new(sock,x.inputs[0]);return x.outputs["Vector"]
    N0=normalized(geo.outputs["Normal"],"MacroNormal");N1=normalized(normal,"ShadingNormal")
    src=node("ShaderNodeAttribute","FaceMask");src.attribute_name=mask_name;mask=src.outputs["Fac"]
    dot=node("ShaderNodeVectorMath","Dot");dot.operation="DOT_PRODUCT"
    L.new(N0,dot.inputs[0]);L.new(N1,dot.inputs[1])
    def mathnode(op,a,bv,label):
        x=node("ShaderNodeMath",label);x.operation=op
        for i,v in enumerate((a,bv)):
            if type(v) in (int,float):x.inputs[i].default_value=v
            else:L.new(v,x.inputs[i])
        return x.outputs[0]
    clamped=mathnode("MINIMUM",mathnode("MAXIMUM",dot.outputs["Value"],-1.,"DotLo"),1.,"DotHi")
    pos=mathnode("MAXIMUM",clamped,0.,"DotNonnegative");sq=mathnode("MULTIPLY",pos,pos,"Square")
    slope=mathnode("DIVIDE",mathnode("SUBTRACT",1.,sq,"OneMinusSquare"),mathnode("MAXIMUM",sq,1e-12,"SafeDen"),"TanSquared")
    angle=mathnode("ARCCOSINE",clamped,0.,"AngleRadian")
    bad=mathnode("LESS_THAN",clamped,0.,"BadDot")
    def write_aov(name,sock,kind="VALUE",masked=True):
        x=node("ShaderNodeOutputAOV",name);x.aov_name=name
        if masked and kind=="VALUE":sock=mathnode("MULTIPLY",sock,mask,name+"_Weight")
        L.new(sock,x.inputs["Value" if kind=="VALUE" else "Color"])
    write_aov("RM_Mask",mask,masked=False)
    write_aov("RM_Slope2",slope);write_aov("RM_Angle",angle);write_aov("RM_BadDot",bad)
    write_aov("RM_Rough",b.inputs["Roughness"].links[0].from_socket)
    rest=next(x for x in n if x.type=="ATTRIBUTE" and x.attribute_name=="MS_SkinRestMeters")
    rs=node("ShaderNodeVectorMath","RestMask");rs.operation="SCALE";L.new(rest.outputs["Vector"],rs.inputs[0]);L.new(mask,rs.inputs["Scale"])
    write_aov("RM_Rest",rs.outputs["Vector"],"COLOR",False)
    h=n.get("MS_ResearchNormalField_SmoothFurrow")
    if h is None:
        h=node("ShaderNodeValue","ZeroDiagnosticHeight");h.outputs[0].default_value=0.
        hs=h.outputs[0]
    else:hs=h.outputs["Result"]
    write_aov("RM_Height",hs)
    for name,sock in (("RM_N0",N0),("RM_N1",N1)):
        a=node("ShaderNodeVectorMath",name+"_Half");a.operation="SCALE";a.inputs["Scale"].default_value=.5;L.new(sock,a.inputs[0])
        q=node("ShaderNodeVectorMath",name+"_Offset");q.operation="ADD";q.inputs[1].default_value=(.5,.5,.5);L.new(a.outputs["Vector"],q.inputs[0])
        d=node("ShaderNodeVectorMath",name+"_Weight");d.operation="SCALE";L.new(q.outputs["Vector"],d.inputs[0]);L.new(mask,d.inputs["Scale"])
        write_aov(name,d.outputs["Vector"],"COLOR",False)

def setup_compositor(sc):
    vl=bpy.context.view_layer
    for name in AOVS:
        a=vl.aovs.add();a.name=name;a.type="COLOR" if name in ("RM_N0","RM_N1","RM_Rest") else "VALUE"
    for k in ("diffuse_direct","diffuse_indirect","diffuse_color","glossy_direct","glossy_indirect","glossy_color"):
        setattr(vl,"use_pass_"+k,True)
    sc.use_nodes=True;tree=sc.node_tree
    tree.nodes.clear()
    rs=tree.nodes.new("CompositorNodeRLayers")
    comp=tree.nodes.new("CompositorNodeComposite")
    tree.links.new(rs.outputs["Image"],comp.inputs["Image"]) # direct, no grade or filter
    f=tree.nodes.new("CompositorNodeOutputFile");f.file_slots.clear()
    f.format.file_format="OPEN_EXR";f.format.color_mode="RGB";f.format.color_depth="32";f.format.exr_codec="ZIP"
    for name in AOVS+LIGHTS:
        slot=f.file_slots.new(name);i=len(f.file_slots)-1
        raw=f.file_slots[i];raw.path=name+"-";raw.use_node_format=True;raw.save_as_render=False
        if rs.outputs.get(name) is None:raise ValueError("Missing actual Cycles pass "+name)
        tree.links.new(rs.outputs[name],f.inputs[i])
    return f

def read_exr(folder,name,res):
    found=list(folder.glob(name+"-*.exr"))
    if len(found)!=1:raise RuntimeError("Expected one local EXR pass "+name)
    im=bpy.data.images.load(str(found[0]),check_existing=False)
    try:
        im.colorspace_settings.name="Non-Color"
        if tuple(im.size)!=(res,res):raise RuntimeError("Wrong pass size")
        chan=im.channels;arr=np.empty(res*res*chan,dtype=np.float32);im.pixels.foreach_get(arr)
        a=arr.reshape(res,res,chan)[...,:3].astype(np.float64)
        if not np.isfinite(a).all():raise RuntimeError("Nonfinite render pass "+name)
        return a
    finally:bpy.data.images.remove(im)

def normal_gradient(x,valid):
    norm=np.linalg.norm(x,axis=2)
    ok=valid&(norm>.8)&(norm<1.2)
    x=x/np.maximum(norm,1e-12)[...,None]
    h=ok[:,1:]&ok[:,:-1];v=ok[1:,:]&ok[:-1,:]
    dh=np.sum(x[:,1:]*x[:,:-1],axis=2)[h];dv=np.sum(x[1:]*x[:-1],axis=2)[v]
    a=np.rad2deg(np.arccos(np.clip(np.r_[dh,dv],-1,1)))
    if not len(a):raise RuntimeError("Insufficient normal gradient support")
    return [float(np.sqrt(np.mean(a*a))),float(np.quantile(a,.5)),float(np.quantile(a,.95))]

def pass_stats(path,res):
    P={n:read_exr(path,n,res) for n in AOVS+LIGHTS}
    m=P["RM_Mask"][...,0]
    if m.min()<-1e-5 or m.max()>1.0001 or m.sum()<200:raise RuntimeError("Invalid/empty actual source mask pass")
    m=np.clip(m,0,1);area=m.sum();valid=m>.95
    if np.any(P["RM_Slope2"][...,0]<-1e-7):raise RuntimeError("Negative slope square")
    if P["RM_BadDot"][...,0].sum()>1e-5:raise RuntimeError("Shading normal is reversed; reject")
    slope=float(P["RM_Slope2"][...,0].sum()/area)
    a=np.rad2deg(P["RM_Angle"][...,0]/np.maximum(m,1e-9))
    aa=a[valid]
    n0=2*P["RM_N0"]/np.maximum(m[...,None],1e-9)-1
    n1=2*P["RM_N1"]/np.maximum(m[...,None],1e-9)-1
    rough=P["RM_Rough"][...,0]/np.maximum(m,1e-9)
    if not (0.50<rough[valid].min()<=rough[valid].max()<0.65):
        raise RuntimeError("Actual original dry roughness pass does not agree with source")
    diff=(P["DiffDir"]+P["DiffInd"])*P["DiffCol"]
    gloss=(P["GlossDir"]+P["GlossInd"])*P["GlossCol"]
    def avg(x):return float(np.sum((x@LUMA)*m)/area)
    d,g=avg(diff),avg(gloss)
    if not(0<d and 0<g):raise RuntimeError("Missing actual diffuse/glossy separation")
    rest=P["RM_Rest"]/np.maximum(m[...,None],1e-9)
    height=P["RM_Height"][...,0]/np.maximum(m,1e-9)
    spatial=[]
    for step in (1,2,4,8):
        # Measured pixel-average height variogram in rest metres, not a
        # resolved microgeometry distribution or per-sample power spectrum.
        q=valid[:,step:]&valid[:,:-step]
        p0=rest[:,step:][q];p1=rest[:,:-step][q]
        hd=(height[:,step:]-height[:,:-step])[q]
        ds=np.linalg.norm(p0-p1,axis=1)
        ok=(ds>0)&(ds<step*.005)
        if not np.any(ok):raise RuntimeError("Insufficient rest spatial samples")
        spatial.append(dict(pixel_step=step,median_rest_distance_mm=float(np.median(ds[ok])*1e3),
            height_delta_rms=float(np.sqrt(np.mean(hd[ok]**2))),count=int(ok.sum())))
    # Quantile of spatially averaged sample angle only, not a per-ray max.
    return dict(mask_sum=float(area),rest_height_pixel_std=float(np.std(height[valid])),rest_height_pixel_range=[float(height[valid].min()),float(height[valid].max())],
        spatial_height_differences=spatial,full_weight_pixels=int(valid.sum()),
        mean_sample_slope2=slope,rms_sample_tangent_slope=float(np.sqrt(slope)),
        mean_sample_angle_deg=float(np.rad2deg(P["RM_Angle"][...,0].sum()/area)),
        pixel_mean_angle_p50_p95_deg=[float(np.quantile(aa,.5)),float(np.quantile(aa,.95))],
        neighboring_pixel_macro_normal_rms_p50_p95_deg=normal_gradient(n0,valid),
        neighboring_pixel_shading_normal_rms_p50_p95_deg=normal_gradient(n1,valid),
        original_roughness_pixel_range=[float(rough[valid].min()),float(rough[valid].max())],
        diffuse_plus_sss_pass_mean_luma=float(d),glossy_pass_mean_luma=float(g),
        glossy_share_of_these_two_passes=float(g/(d+g)))

def main():
    p=argparse.ArgumentParser()
    for key in ("runtime","weights","asset-dir","render-base","out","fixture-probe","mask-probe"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--lighting-source",type=Path);p.add_argument("--scene-source",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    fixture=checked(args.fixture_probe,PREVIOUS_FIXTURE);mask_probe=checked(args.mask_probe,PREVIOUS_MASK)
    rt=args.runtime.resolve();fixture["load_runtime"](rt,args)
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from lib import character,plant
    from lib.gnm_io import load_gnm_asset
    from lib.scene import load_scene,validate_daylight_angular_diameter
    from lib.gnm_scene import GnmScene,add_ground
    from lib.lighting import setup_lighting,apply_view_grade
    from lib.render import configure_render
    from diagnose_skin_normal_field import apply_field,MASK,PREFIX
    for name,wanted in fixture["ASSET"].items():
        if fixture["sha"](args.asset_dir/name)!=wanted:raise ValueError("Unexpected original fixed-eye pack")
    asset=load_gnm_asset(args.asset_dir)
    with np.load(args.render_base,allow_pickle=False) as z:base=z["base"].copy()
    w,report=mask_probe["facial_weight"](args.weights,asset)
    print("SCALE_MASK",json.dumps(report),flush=True)
    s=load_scene(rt/"presets/athletic_walk.json");s["animation"]["clip"]="idle"
    RES=640;SPP=16
    s["render"].update(width=RES,height=RES,samples=SPP,format="png_seq",device="CPU")
    s["lighting"].setdefault("sun",{})["angular_diameter_deg"]=12.
    validate_daylight_angular_diameter(s)
    original=character.evaluate_animation
    def exact_gaze(*aa,**kk):
        pose=original(*aa,**kk)
        for n in ("left_eye","right_eye"):pose.joint(n).yaw=0;pose.joint(n).flex=0
        return pose
    with patch.object(character,"get_asset",lambda:asset),patch.object(character,"evaluate_animation",exact_gaze),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
        scene=GnmScene();_,_,e=scene.build(s,0.)
    assert e["body"].tobytes()==base.tobytes()
    for k in ("hair","beard"):
        if k in scene.objects:scene.objects[k].hide_render=True
    add_ground(s);light=s["lighting"];setup_lighting(light,None,float(light.get("hdri_strength",.6)),"photoreal");apply_view_grade(light)
    sun=bpy.data.objects.get("MS_Sun");assert abs(sun.data.angle-math.radians(12))<1e-6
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
    assert sc.cycles.device=="CPU"
    geometry=fixture["geometry_signature"];materials=fixture["non_skin_materials"];lighting=fixture["lighting_signature"];sig=fixture["graph_signature"]
    skin=scene.objects["skin"];mesh=skin.data;mat=mesh.materials[0]
    attrs=tuple((x.name,x.domain,x.data_type) for x in mesh.attributes);g0=sig(mat.node_tree)
    assert apply_field(mat,mesh,None,0)["exact_noop"]
    assert sig(mat.node_tree)==g0 and tuple((x.name,x.domain,x.data_type) for x in mesh.attributes)==attrs
    view(7)
    geo,others,lights=geometry(),materials(skin),lighting()
    attr=mesh.attributes.new(MASK,type="FLOAT",domain="POINT");attr.data.foreach_set("value",w)
    tmp=np.empty(len(w),np.float32);attr.data.foreach_get("value",tmp);assert tmp.tobytes()==w.tobytes()
    compositor=setup_compositor(sc);times={};stats={};cams={}
    def render(tag,trial,yaw):
        view(yaw);mesh.materials[0]=trial;bpy.context.view_layer.update()
        cs=fixture["camera_signature"](sc)
        if tag=="baseline":cams[yaw]=cs
        else:assert cams[yaw]==cs
        assert geometry()==geo and materials(skin)==others and lighting()==lights
        assert sig(mat.node_tree)==g0
        name=f"{tag}-{yaw}"
        folder=out/(name+"-passes");folder.mkdir();compositor.base_path=str(folder)
        sc.render.filepath=str(out/(name+".png"))
        t=time.perf_counter();bpy.ops.render.render(write_still=True);times[name]=time.perf_counter()-t
        assert geometry()==geo and materials(skin)==others and lighting()==lights and fixture["camera_signature"](sc)==cs
        stats[name]=pass_stats(folder,RES)
        print("NORMAL_ACTUAL_PASS",name,json.dumps(stats[name],sort_keys=True),"seconds",times[name],flush=True)
    baseline=mat.copy();baseline.name="RM_NormalBaselineDiagnostic"
    add_measurement(baseline,MASK,False)
    candidate=mat.copy();candidate.name="RM_OneNormalCandidate"
    result=apply_field(candidate,mesh,w,1.)
    print("NORMAL_ONE_CANDIDATE",json.dumps(result,sort_keys=True),flush=True)
    cn,cl=sig(candidate.node_tree);on,ol=g0
    assert all(cn[k]==on[k] for k in on)
    oldold={x for x in cl if x[0] in on and x[2] in on}
    removed=set(ol)-oldold
    assert len(removed)==1 and not (oldold-set(ol))
    assert all(on[x[0]][0]=="BUMP" and on[x[2]][0]=="BSDF_PRINCIPLED" for x in removed)
    add_measurement(candidate,MASK,False)
    for yaw in (7,30):
        render("baseline",baseline,yaw);render("candidate",candidate,yaw)
        P0={name:read_exr(out/(f"baseline-{yaw}-passes"),name,RES) for name in ("RM_Mask","RM_Rough","RM_N0","RM_Rest")}
        P1={name:read_exr(out/(f"candidate-{yaw}-passes"),name,RES) for name in P0}
        unchanged={name:np.array_equal(P0[name],P1[name]) for name in P0}
        assert all(unchanged.values()),unchanged
        print("NORMAL_MATCHED_AOV",yaw,json.dumps(unchanged),flush=True)
    mesh.materials[0]=mat
    mesh.attributes.remove(mesh.attributes[MASK])
    assert tuple((x.name,x.domain,x.data_type) for x in mesh.attributes)==attrs and sig(mat.node_tree)==g0
    assert geometry()==geo and materials(skin)==others and lighting()==lights
    print("NORMAL_PROBE_DONE",json.dumps(dict(times=times,old_graph_and_attrs_restored=True,all_geometry_eye_light_camera_exact=True,
        cpu_threads=2,resolution=RES,spp=SPP,one_candidate_only=True,old_link_removed=list(removed)),sort_keys=True),flush=True)

if __name__=="__main__":main()
