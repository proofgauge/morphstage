"""Pinned prior actual gaze fixture adapter. No candidate or asset changes.
Uses exact source predicates in-memory, avoiding a rewritten contact gate.
"""
from __future__ import annotations
import argparse,hashlib,sys,textwrap
from pathlib import Path
import numpy as np

def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def load_fixture(a):
    driver=a.fixture.read_bytes();helper=a.helper.read_bytes()
    if blob(driver)!="c1e3941bc632f4545b1fef5c296e2fa396403e77" or blob(helper)!="5c0d95052d84375bbfe6347d304ef4169bb5c412":
        raise ValueError("Unexpected exact prior world-target research source")
    if a.helper.name!="diagnose_world_gaze_fixture.py" or a.helper.parent.resolve()!=a.fixture.parent.resolve():
        raise ValueError("Require pinned colocated helper and fixture driver")
    sys.path.insert(0,str(a.helper.resolve().parent))
    if "diagnose_world_gaze_fixture" in sys.modules:raise ValueError("Unexpected preloaded gaze source")
    src=driver.decode("utf8")
    marker="    # Exact rounded body checks."
    assert src.count(marker)==1
    initial=src.split(marker)[0].replace("def main():","def prepare():",1)+"    return locals()\n"
    ns={"__name__":"exact_prior_world_gaze","__file__":str(a.fixture.resolve())}
    exec(compile(initial,str(a.fixture),"exec"),ns)
    restore=sys.argv[:]
    try:
        sys.argv=[str(a.fixture)]
        for name in ("runtime","weights","asset_dir","ray_source","lighting_source","scene_source"):
            x=getattr(a,name,None)
            if x:sys.argv += ["--"+name.replace("_","-"),str(x)]
        ctx=ns["prepare"]()
    finally:sys.argv=restore
    assert blob(Path(sys.modules["diagnose_world_gaze_fixture"].__file__).read_bytes())=="5c0d95052d84375bbfe6347d304ef4169bb5c412"
    ns.update(ctx)
    # Exact previous contact, classification and aperture routines.
    start=src.index("    iris_faces=[];pupil_faces=[]")
    end=src.index("    initial=None;",start)
    exec(compile(textwrap.dedent(src[start:end]),"pinned previous contact functions","exec"),ns)
    start=src.index("    def pupil_visibility(g,yaw):")
    end=src.index("    for t,(p,j,R,jh,Rh,target) in full.items():",start)
    exec(compile(textwrap.dedent(src[start:end]),"pinned previous pupil gate","exec"),ns)
    return ns

def arguments():
    p=argparse.ArgumentParser()
    for n in ("runtime","weights","asset-dir","ray-source","fixture","helper"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--lighting-source",type=Path);p.add_argument("--scene-source",type=Path)
    return p
