"""Read-only scoped civilian loomcloth audit at fixed upstream revision."""
from __future__ import annotations
import argparse, base64, contextlib, hashlib, io, json, sys, time, types
from pathlib import Path
from unittest.mock import patch
import numpy as np

SOURCE_REV="e5ef9ea53d57106ec90fda76b560c4fb88263f38"
BLOBS={
  "src/loomcloth/physics.py": "cefd08bcd47a06e57036f45b2e9526a9f471fde5",
  "src/loomcloth/fabrics.py": "fdc8002b7edc5e6b672d04b3f2c970b828eac720",
  "src/loomcloth/props.py": "fdeebc65562f7c79be65f84c79964e56652a6278",
  "src/loomcloth/render.py": "f2f06d381c181184d4fb7e6d879d52c3f5aa3f1d",
  "src/loomcloth/scene.py": "00a99eed7dbed271359dc2d916ebd20a4bccf088",
  "tests/test_physics.py": "4eaa88a9df229303c348461d232036af1559957b",
  "tests/test_render.py": "8b8e2432738aeeb82b09d38b1c18f86e6c4c5ce8"
}

def verify(sources):
    for path,expected in BLOBS.items():
        b=sources[path]
        actual=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
        if actual!=expected:raise ValueError((path,actual,expected))

def load_sources(sources):
    verify(sources)
    pkg=types.ModuleType("loomcloth");pkg.__path__=[]
    sys.modules["loomcloth"]=pkg
    def load(name,path):
        m=types.ModuleType(name);m.__file__=path;m.__package__=name.rpartition(".")[0]
        sys.modules[name]=m
        if name.startswith("loomcloth."):setattr(pkg,name.rpartition(".")[2],m)
        exec(compile(sources[path],path,"exec"),m.__dict__)
        return m
    for name in ("physics","fabrics","render","props","scene"):
        load("loomcloth."+name,"src/loomcloth/"+name+".py")
    t=load("loomcloth_audit_physics_test","tests/test_physics.py")
    tr=load("loomcloth_audit_render_test","tests/test_render.py")
    return pkg,t,tr

def length(p,edges):
    return np.linalg.norm(p[edges[:,1]]-p[edges[:,0]],axis=1)

def cloth_metrics(c):
    p,r=c.pos,c.rest;T=c.tris
    E=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1),axis=0)
    out=dict(vertices=len(p),faces=len(T),pins=int(c.pinned.sum()),colliders=len(c.colliders),max_stretch_api=c.max_stretch())
    for name,batches in c.constraints.items():
        a=np.concatenate([x[0] for x in batches]);L=np.concatenate([x[1] for x in batches]);v=length(p,a)/L
        both=c.pinned[a].all(1)
        out[name]=dict(edges=len(a),min_ratio=float(v.min()),max_ratio=float(v.max()),abs_log_p95=float(np.quantile(abs(np.log(v)),.95)),abs_log_max=float(abs(np.log(v)).max()),
            pinned_pairs=int(both.sum()),pinned_min_ratio=float(v[both].min()) if both.any() else None,pinned_max_ratio=float(v[both].max()) if both.any() else None,
            pinned_edges_off_1e_5=int((abs(np.log(v[both]))>1e-5).sum()))
    normal=lambda x:np.cross(x[T[:,1]]-x[T[:,0]],x[T[:,2]]-x[T[:,0]])
    ar=np.linalg.norm(normal(p),axis=1)/np.linalg.norm(normal(r),axis=1)
    er=length(p,E)/length(r,E)
    out.update(face_area_ratio_min=float(ar.min()),face_area_ratio_max=float(ar.max()),face_area_abs_log_p95=float(np.quantile(abs(np.log(ar)),.95)),
               triangle_edge_ratio_min=float(er.min()),triangle_edge_ratio_max=float(er.max()),triangle_edge_abs_log_p95=float(np.quantile(abs(np.log(er)),.95)),
               finite=bool(np.isfinite(p).all()))
    return out

def audit(sources,preview=False):
    start=time.monotonic();pkg,t,tr=load_sources(sources);p=pkg.physics;scene=pkg.scene
    result=dict(source_rev=SOURCE_REV,blob_shas=BLOBS,existing_physics_tests={},civilian_render={},finite_contact_counterexample={},time_partition={})
    # Execute the existing no-fixture generic hanging-cloth tests as written.
    # This invokes the test functions directly, not pytest collection.
    for name in sorted(x for x in vars(t) if x.startswith("test_")):
        fn=getattr(t,name);a=time.monotonic()
        try:
            fn();result["existing_physics_tests"][name]=dict(pass_=True,seconds=time.monotonic()-a)
        except Exception as exc:
            result["existing_physics_tests"][name]=dict(pass_=False,exception=repr(exc),seconds=time.monotonic()-a)
    print(json.dumps(dict(physics_test_count=len(result["existing_physics_tests"]),all_pass=all(x["pass_"] for x in result["existing_physics_tests"].values()),seconds=time.monotonic()-start)),flush=True)
    # Keep the exact audited preview-render test and API. The subclass only
    # records already-created states/image for after-the-fact metrics.
    old=scene.Scene;captured={}
    class CaptureScene(old):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            assert self.spec.preset=="silk-curtain"
            captured["scene"]=self
            c=self.panels[0].cloth
            captured["initial"]=cloth_metrics(c);captured["pin_before"]=c.pos[c.pinned].copy()
        def render(self,*a,**kw):
            out=super().render(*a,**kw)
            captured["render_test_img"]=out.copy()
            return out
    try:
        with patch.object(scene,"Scene",CaptureScene):
            tr.test_preset_still_renders("silk-curtain")
        ss=captured["scene"];c=ss.panels[0].cloth;im=captured["render_test_img"]
        result["civilian_render"]=dict(existing_function="test_preset_still_renders(silk-curtain)",pass_=True,preset="silk-curtain",quality="preview",
            frame_shape=list(im.shape),rgb_std=float(im.std()),image_min=float(im.min()),image_max=float(im.max()),
            initial=captured["initial"],after_one_second=cloth_metrics(c),
            pin_unchanged_exact=bool(np.array_equal(c.pos[c.pinned],captured["pin_before"])),
            pin_max_rest_disagreement_mm=float(np.linalg.norm(c.pos[c.pinned]-c.rest[c.pinned],axis=1).max()*1000),
            time_s=ss.time)
        if preview:
            from PIL import Image
            img=ss.render(480,360)
            b=io.BytesIO();Image.fromarray((np.clip(img,0,1)*255+.5).astype(np.uint8)).save(b,format="JPEG",quality=85,optimize=True)
            result["preview_jpeg_b64"]=base64.b64encode(b.getvalue()).decode("ascii")
            result["civilian_render"]["inspection_preview_shape"]=list(img.shape)
    except Exception as exc:
        result["civilian_render"]=dict(pass_=False,exception=repr(exc))
    # A simple civilian cloth laid across a finite round rod. Every vertex
    # is outside; the true interior barycentric witness is inside the rod.
    rest=np.array([[-.2,.2,0.],[.2,.2,0.],[-.2,-.2,0.],[.2,-.2,0.]])
    col=p.Collider("cylinder",(0.,0.,0.),radius=.1,half=(.3,0.,0.))
    cc=p.Cloth(rest,2,2,p.ClothParams(gravity=0,wind=(0.,0.,0.),turbulence=0.),colliders=[col])
    oldpos=cc.pos.copy();q=cc.pos.copy();cc._collide(q)
    T=cc.tris[0];w=np.array([.375,.5,.125])@q[T]
    result["finite_contact_counterexample"]=dict(vertex_radial_min_m=float(np.min(np.linalg.norm(q[:,1:],axis=1))),cylinder_radius_m=.1,
       unchanged_exact=bool(np.array_equal(q,oldpos)),strict_face_interior_barycentric=[.375,.5,.125],
       witness=np.asarray(w).tolist(),witness_inside=bool(np.linalg.norm(w[1:])<.1 and abs(w[0])<.3))
    # Keep six equal integration substeps over the same elapsed time, but
    # partition the outer calls differently. Record actual sampled wind times.
    class TraceCloth(p.Cloth):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);self.samples=[]
        def wind_field(self,pos,t):
            self.samples.append(float(t));return super().wind_field(pos,t)
    def make(sub):
        col,row=12,16
        return TraceCloth(t.grid(col,row),col,row,p.ClothParams(wind=(0.,0.,3.),turbulence=.6,gravity=0.,seed=3,substeps=sub),pinned=p.pin_mask(col,row,"top-edge"))
    a,b=make(6),make(3)
    a.step(1/30);b.step(1/60);b.step(1/60)
    result["time_partition"]=dict(elapsed_s=[a.time,b.time],internal_steps=[len(a.samples),len(b.samples)],substep_dt_s=1/180,
        sampled_wind_times_one=a.samples,sampled_wind_times_two=b.samples,
        max_position_diff_mm=float(np.linalg.norm(a.pos-b.pos,axis=1).max()*1000),
        exact_position_equal=bool(np.array_equal(a.pos,b.pos)))
    result["seconds"]=time.monotonic()-start
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--loom-root",type=Path,required=True);ap.add_argument("--preview-base64",action="store_true")
    args=ap.parse_args();sources={p:(args.loom_root/p).read_bytes() for p in BLOBS}
    print(json.dumps(audit(sources,args.preview_base64),allow_nan=False))
if __name__=="__main__":main()
