"""Actual source-only scoped distal warp comparison against exact main b337.

No runtime asset files are written: the actual exporter and loader run
against an in-memory file sink. The independent unmerged rest-arm HOLD
checkout supplies only the already fixed diagnostic pose/contact math.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import types
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"blender"),str(ROOT/"tests")]
import export_gnm as candidate_exporter
from distal_arm_warp_scope import (official_distal_warp_scope,official_geodesic_distal_warp_scope,blend_legacy_warp)
from lib import gnm_io

BASE_BLOB="944f7672f2f6ef1de9509dda7c9a3454e5e9d83d"
HOLD_FILES={
    "blender/lib/authored_one_step_diagnostic.py":"20ca9f61d1f0b5626dd77526b59ed2b5a56b1a71",
    "blender/lib/authored_rest_arm_probe.py":"f2f7df7d762ffac2047cb13c17bcd28fd4f5df53",
    "tools/arm_source_contact.py":"b4ddae3aef72eeee893418e7b8fc27c713628ca0",
    "tests/diagnose_authored_rest_arm_probe.py":"d7ce845e31002c7de658a139da65dabf61de739a",
    "tests/diagnose_rest_arm_stage_causes.py":"1454ada7e30d55a43930faa35816e87e1f1eda18",
}


def blob(path,expected):
    b=Path(path).read_bytes()
    if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=expected:
        raise ValueError("expected exact existing repository source: "+str(path.name))
    return b


def load_exact_baseline(path):
    p=Path(path)
    m=types.ModuleType("main_baseline_exporter");m.__file__=str(p.resolve())
    exec(compile(blob(p,BASE_BLOB),m.__file__,"exec"),m.__dict__)
    return m


def add_hold_research(path):
    root=Path(path)
    for key,value in HOLD_FILES.items():blob(root/key,value)
    import lib
    lib.__path__.append(str(root/"blender"/"lib"))
    sys.path.extend([str(root/"tools"),str(root/"tests")])
    # Shared production modules resolve from main first; only absent
    # experimental modules are loaded from the fixed research checkout.


class MemoryPath:
    """Actual exporter/loader file interface; no filesystem writes."""
    def __init__(self,files=None,name=""):
        self.files={} if files is None else files
        self.name=name
    def __truediv__(self,name):
        return MemoryPath(self.files,self.name+"/"+str(name) if self.name else str(name))
    def mkdir(self,*args,**kwargs):pass
    def write_bytes(self,b):self.files[self.name]=bytes(b);return len(b)
    def write_text(self,s,encoding="utf-8"):return self.write_bytes(s.encode(encoding))
    def read_bytes(self):return self.files[self.name]
    def read_text(self,encoding="utf-8"):return self.read_bytes().decode(encoding)
    def is_file(self):return self.name in self.files
    def __str__(self):return "<in-memory runtime>"


def export_memory(module,model,weights,license_path,*,research=None):
    output=MemoryPath()
    original=module._load_gnm
    # We loaded/verified the exact official weights once in the caller;
    # both actual exporters get the identical read-only official model.
    module._load_gnm=lambda p:model
    try:
        kwargs={"license_file":license_path,"eye_pivots":True}
        if research is not None:kwargs["research_distal_arm_warp"]=research
        module.export(output,weights,**kwargs)
    finally:module._load_gnm=original
    return output


def read_memory(output):
    old=gnm_io.Path;gnm_io.Path=lambda p:p if isinstance(p,MemoryPath) else old(p)
    try:return gnm_io.load_gnm_asset(output)
    finally:gnm_io.Path=old


def body_chunks(sink):
    manifest=json.loads((sink/"body.json").read_text())
    b=(sink/"body.bin").read_bytes()
    return manifest,{k:gnm_io._read_chunk(b,v) for k,v in manifest["chunks"].items()}


def glb_parts(blob):
    mg,ver,total=struct.unpack_from("<4sII",blob,0)
    if mg!=b"glTF" or ver!=2 or total!=len(blob):raise ValueError("invalid actual GLB")
    n,k=struct.unpack_from("<I4s",blob,12)
    if k!=b"JSON":raise ValueError("missing GLB JSON")
    j=json.loads(blob[20:20+n])
    z,t=struct.unpack_from("<I4s",blob,20+n)
    if t!=b"BIN\x00" or 28+n+z!=len(blob):raise ValueError("invalid GLB binary")
    return j,blob[28+n:]


def glb_compare(a,b,morph_names):
    j0,b0=glb_parts(a);j1,b1=glb_parts(b)
    if j0["bufferViews"]!=j1["bufferViews"]:raise ValueError("GLB views changed")
    mesh=j0["meshes"][0];p=mesh["primitives"][0];n=mesh["extras"]["targetNames"]
    allowed={j0["accessors"][p["attributes"][k]]["bufferView"] for k in ("POSITION","NORMAL")}
    allowed|={j0["accessors"][t["POSITION"]]["bufferView"] for name,t in zip(n,p["targets"],strict=True) if name in morph_names}
    changed=[]
    for i,view in enumerate(j0["bufferViews"]):
        o=view["byteOffset"];z=view["byteLength"]
        if b0[o:o+z]!=b1[o:o+z]:changed.append(i)
    if not set(changed)<=allowed:raise ValueError("non-target actual GLB buffer altered")
    # All JSON metadata outside the affected VEC3 min/max is invariant.
    import copy
    aa=copy.deepcopy(j0);bb=copy.deepcopy(j1)
    for A,B in zip(aa["accessors"],bb["accessors"],strict=True):
        if A["bufferView"] in allowed:
            A.pop("min",None);A.pop("max",None);B.pop("min",None);B.pop("max",None)
    if aa!=bb:raise ValueError("unexpected GLB metadata change")
    return {"old_new_binary_view_count":len(j0["bufferViews"]),
            "changed_views_only_shape_or_morph":changed,
            "non_target_glb_binary_and_metadata_exact":True}


def pack_compare(old,new,scope,source):
    m,a=body_chunks(old);n,b=body_chunks(new)
    if m!=n or set(a)!=set(b):raise ValueError("pack metadata/chunk layout changed")
    mask=scope>0
    rows={}
    for k in a:
        x,y=a[k],b[k]
        if k in ("positions","normals") or k.startswith("morph_"):
            if x[~mask].tobytes()!=y[~mask].tobytes():
                raise ValueError("non-target geometry/morph bytes changed: "+k)
            rows[k]=int(np.any(x!=y,axis=1).sum())
        elif x.tobytes()!=y.tobytes():
            raise ValueError("unrelated existing array changed: "+k)
    for f in ("body.json","rig.json","parts.bin","LICENSE.GNM.txt"):
        if old.files[f]!=new.files[f]:raise ValueError("non-target pack file changed "+f)
    raw=source()
    if a["positions"].dtype!=raw.dtype or b["positions"][scope==1].tobytes()!=raw[scope==1].tobytes():
        raise ValueError("fully protected source neutral vertices not exact")
    return {"chunks":len(a),"changed_geometry_rows":rows,
        "outside_scope_geometry_all_morphs_exact":True,
        "all_other_chunks_exact_including_10_correctives_anatomy_rig_weights_and_ocular":True,
        "ocular_shape":list(a["eyeBindDeltas"].shape),
        "ocular_sha256":hashlib.sha256(a["eyeBindDeltas"].tobytes()).hexdigest(),
        "unrelated_files_exact":True,
        "scope_rows":int(mask.sum()),"fully_protected_rows":int((scope==1).sum()),
        "transition_rows":int(((scope>0)&(scope<1)).sum()),
        "fully_protected_raw_neutral_exact":True,
        "neutral_change_max_vector_m":float(np.linalg.norm(a["positions"]-b["positions"],axis=1).max()),
        "glb":glb_compare(old.files["gnm_body.glb"],new.files["gnm_body.glb"],m["morphs"])}


def strict_skin(asset0,asset1,body0,body1):
    from arm_source_contact import strict_skin_pairs,face_categories
    from diagnose_rest_arm_stage_causes import pair_labels,count_pairs
    tri=asset0["indices"].reshape(-1,3)
    skin=tri[asset0["masks"]["skin"][tri].all(1)]
    coarse=face_categories(asset0,skin);detail=pair_labels(asset0,skin)
    a=strict_skin_pairs(body0,skin);b=strict_skin_pairs(body1,skin)
    x,aa=count_pairs(a,coarse,detail);y,bb=count_pairs(b,coarse,detail)
    return {"old":x,"new":y,"shared_arm_pairs":len(aa&bb),
            "new_arm_pairs":len(bb-aa),"removed_arm_pairs":len(aa-bb),
            "new_all_pairs":len(b-a),"removed_all_pairs":len(a-b)}


def seam_edges(a,b,scope):
    tri=a["indices"].reshape(-1,3)
    e=np.unique(np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]),axis=0),axis=1),axis=0)
    sel=(scope[e]>0).sum(1)==1;e=e[sel]
    p=a["positions"];q=b["positions"]
    x=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1);y=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1)
    if len(e)==0 or np.any(x<1e-8):raise ValueError("invalid material scope boundary")
    return {"boundary_edges":len(e),"candidate_old_edge_length_ratio_range":[float(np.min(y/x)),float(np.max(y/x))],
            "max_abs_material_edge_length_change_m":float(np.max(np.abs(y-x))),
            "no_seam_or_physical_strain_pass_claimed":True}


def material_transition(a,b,source,scope):
    """One common material edge set; don't hide a moved seam behind new boundary."""
    old_scope=official_distal_warp_scope(source)
    raw=source()
    old=a["positions"];prev=blend_legacy_warp(raw,old,old_scope);new=b["positions"]
    tri=a["indices"].reshape(-1,3)
    flat=np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]),axis=0),axis=1)
    edges,inverse,counts=np.unique(flat,axis=0,return_inverse=True,return_counts=True)
    def boundary(q):return (q[edges]>0).sum(1)==1
    def transition(q):return (((q>0)&(q<1))[edges]).any(1)
    old_boundary=boundary(old_scope);new_boundary=boundary(scope)
    common=transition(old_scope)|transition(scope)|old_boundary|new_boundary
    raw_len=np.linalg.norm(raw[edges[:,0]]-raw[edges[:,1]],axis=1)
    old_len=np.linalg.norm(old[edges[:,0]]-old[edges[:,1]],axis=1)
    prev_len=np.linalg.norm(prev[edges[:,0]]-prev[edges[:,1]],axis=1)
    new_len=np.linalg.norm(new[edges[:,0]]-new[edges[:,1]],axis=1)
    def measure(sel,l,ref):
        if not np.any(sel) or np.any(ref[sel]<=1e-9):raise ValueError("invalid transition material edges")
        d=l[sel]/ref[sel]
        return {"edges":int(sel.sum()),"ratio_range":[float(d.min()),float(d.max())],
                "relative_change_abs_peak":float(np.max(np.abs(d-1.))),
                "relative_change_abs_p95":float(np.quantile(np.abs(d-1.),.95)),
                "length_delta_abs_peak_m":float(np.max(np.abs(l[sel]-ref[sel])))}
    manifold=common&(counts==2)
    order=np.argsort(inverse)
    offsets=np.cumsum(counts)-counts
    face_ids=np.tile(np.arange(len(tri)),3)[order]
    e=np.flatnonzero(manifold)
    f0=face_ids[offsets[e]]
    f1=face_ids[offsets[e]+1]
    def norms(p):
        v=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]]).astype(np.float64)
        return v,np.linalg.norm(v,axis=1)
    rs=[norms(p) for p in (raw,old,prev,new)]
    good=np.ones(len(e),bool)
    for v,n in rs:good&=(n[f0]>1e-12)&(n[f1]>1e-12)
    if not np.any(good):raise ValueError("no nondegenerate transition dihedrals")
    def angle(v,n):
        u=f0[good];z=f1[good];dot=np.sum(v[u]*v[z],axis=1)/(n[u]*n[z])
        return np.rad2deg(np.arccos(np.clip(dot,-1.,1.)))
    d0,d1,dp,dn=[angle(*r) for r in rs]
    def deviation(a,b):return {"p95_deg":float(np.quantile(np.abs(a-b),.95)),"max_deg":float(np.max(np.abs(a-b)))}
    return {"previous_scope_rows":int(np.sum(old_scope>0)),"new_scope_rows":int(np.sum(scope>0)),
            "old_weight_scope_reconstructed_neutral_max_delta_m":float(np.max(np.linalg.norm(prev-old,axis=1))),
            "prior_outer_boundary_vs_main":measure(old_boundary,prev_len,old_len),
            "geodesic_outer_boundary_vs_main":measure(new_boundary,new_len,old_len),
            "common_transition_edges_previous_vs_main":measure(common,prev_len,old_len),
            "common_transition_edges_geodesic_vs_main":measure(common,new_len,old_len),
            "common_transition_edges_previous_vs_raw":measure(common,prev_len,raw_len),
            "common_transition_edges_geodesic_vs_raw":measure(common,new_len,raw_len),
            "common_transition_manifold_nondegenerate_edges":int(good.sum()),
            "common_transition_manifold_excluded_degenerate_edges":int((~good).sum()),
            "previous_dihedral_deviation_vs_raw":deviation(dp,d0),
            "geodesic_dihedral_deviation_vs_raw":deviation(dn,d0),
            "main_dihedral_deviation_vs_raw":deviation(d1,d0),
            "not_sewn_cloth_or_dynamic_strain_acceptance":True}


def audit(base,candidate,source,weights,license_path,clip,*,cloth=True):
    from lib.hold_bvh_intake import reference_id_for_clip
    from lib.authored_rest_arm_probe import derive_rest_arm_pose
    from diagnose_authored_rest_arm_probe import prepare,garment,sleeve_material_geometry
    if reference_id_for_clip(clip)!="004":raise ValueError("expected fixed prior quiet source")
    old=export_memory(base,source,weights,license_path)
    default=export_memory(candidate,source,weights,license_path,research=False)
    if old.files!=default.files:raise ValueError("default exporter differs from exact b337")
    del default
    new=export_memory(candidate,source,weights,license_path,research=True)
    scope,geodesic=official_geodesic_distal_warp_scope(source)
    result={"exact_main_default_all_files_bytes":True,"geodesic":geodesic,"pack":pack_compare(old,new,scope,source),
            "whole_gait_or_arm_shape_accepted":False}
    a=read_memory(old);b=read_memory(new)
    result["boundary"]=seam_edges(a,b,scope)
    result["same_material_transition"]=material_transition(a,b,source,scope)
    print("PACK "+json.dumps(result,allow_nan=False),flush=True)
    result["neutral_skin"]=strict_skin(a,b,a["positions"],b["positions"])
    print("NEUTRAL "+json.dumps(result["neutral_skin"],allow_nan=False),flush=True)
    # One fixed actual old quiet-reference pose. No candidate angle changes.
    pa,qa=derive_rest_arm_pose(clip,a);pb,qb=derive_rest_arm_pose(clip,b)
    if any(not np.array_equal(pa.local[n],pb.local[n]) for n in pa.local):
        raise ValueError("distal shape altered the skeletal reference pose")
    d0,f0=prepare(a,pa);d1,f1=prepare(b,pb)
    result["same_rest_arm_numeric"]={"old_new_partial_gate":[d0["partial_kinematic_gate"],d1["partial_kinematic_gate"]],
        "all_per_side_reports_exact":d0["sides"]==d1["sides"],
        "same_root_height":d0["root_height_range_m"]==d1["root_height_range_m"],
        "sampled_joint_matrices_exact":all(np.array_equal(f0[i][k],f1[i][k]) for i in f0 for k in ("joints","rotations")),
        "old_new_strict_skin":strict_skin(a,b,f0[0]["body"],f1[0]["body"])}
    print("POSE "+json.dumps(result["same_rest_arm_numeric"],allow_nan=False),flush=True)
    result["cloth"]={}
    if cloth:
        for preset,sleeve in (("sport_set",.35),("business_suit",1.)):
            top0,g0,_=garment(a,f0[0],preset,sleeve);top1,g1,_=garment(b,f1[0],preset,sleeve)
            x={"old":g0,"new":g1,"sleeves":{s:sleeve_material_geometry(a,top0,top1,f0[0]["joints"],f1[0]["joints"],s) for s in ("left","right")}}
            result["cloth"][preset]=x
            print("CLOTH "+preset+" "+json.dumps(x,allow_nan=False),flush=True)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_main_exporter",type=Path)
    p.add_argument("verified_hold_checkout",type=Path)
    p.add_argument("official_weights",type=Path)
    p.add_argument("official_license",type=Path)
    p.add_argument("verified_004",type=Path)
    p.add_argument("--skip-cloth",action="store_true")
    args=p.parse_args()
    base=load_exact_baseline(args.verified_main_exporter)
    add_hold_research(args.verified_hold_checkout)
    from lib.hold_bvh_intake import parse_hold_reference
    source=base._load_gnm(args.official_weights)
    clip=parse_hold_reference(args.verified_004.read_bytes(),"004")
    print("FINAL "+json.dumps(audit(base,candidate_exporter,source,args.official_weights,args.official_license,clip,cloth=not args.skip_cloth),allow_nan=False),flush=True)


if __name__=="__main__":main()
