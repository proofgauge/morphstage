"""Display-only sport hem: synthetic material ring and optional real pack."""
from pathlib import Path
import sys
import hashlib
import json
import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.sport_continuous_hem import build_plan, apply_plan, sport_hem_surface


def fixture():
    n=12; angle=np.arange(n)*2*np.pi/n
    points=np.concatenate([np.column_stack((.18*np.cos(angle),y+.010*np.sin(3*angle),.14*np.sin(angle)))
                           for y in (.89,.926,.946,.974,1.02)]).astype(np.float32)
    faces=[]
    for level in range(4):
        for i in range(n):
            j=(i+1)%n;a=level*n+i;b=level*n+j
            faces.extend(((a,a+n,b),(b,a+n,b+n)))
    faces=np.asarray(faces,np.uint32)
    threshold=.94
    asset={"positions":points,"parts":{"skin":faces.reshape(-1)}, "manifest":{"jointNames":["hips","spine_1"]},
           "joint_bind":np.array([[0,.895,0],[0,.995,0]],np.float32),"joint_morphs":{"test":True}}
    def layer(name,mask,r):
        tri=faces[mask];src,idx=np.unique(tri,return_inverse=True)
        p=points[src].copy();p[:,[0,2]]*=r
        return {"name":name,"sources":src.astype(np.int32),"indices":idx.astype(np.uint32).reshape(-1),"posed":p}
    return asset, layer("top",points[faces,1].mean(1)>threshold,1.08),layer("bottom",points[faces,1].mean(1)<.98,1.01)


def test_cut_is_one_material_ring_no_physical_vertices_modified():
    asset,t,b=fixture();before=t["posed"].copy();beneath=b["posed"].copy()
    p=build_plan(asset,t,b);out=apply_plan(p,t["posed"],b["posed"])
    assert p["patch_count"]>0 and len(p["loop"])>=12
    np.testing.assert_allclose(out[p["loop"],1],.94,atol=2e-7)
    np.testing.assert_array_equal(t["posed"],before);np.testing.assert_array_equal(b["posed"],beneath)
    delta=np.array([.10,.22,-.15],np.float32)
    moved=apply_plan(p,t["posed"]+delta,b["posed"]+delta)
    np.testing.assert_allclose(moved,out+delta,atol=2e-7)
    v,idx=sport_hem_surface(asset,{"preset":"sport_set"},[t,b])
    assert len(np.unique(idx))==len(v)
    np.testing.assert_array_equal(v,out[p["display_rows"]])
    assert sport_hem_surface({**asset,"joint_morphs":{}},{"preset":"sport_set"},[t,b]) is None
    assert sport_hem_surface(asset,{"preset":"casual_tee_jeans"},[t,b]) is None


@pytest.mark.parametrize("sleeve",[0.,.22,.55,1.])
def test_real_source_sleeve_changes_keep_exactly_one_hem(sleeve):
    from lib import wardrobe
    from lib.gnm_io import load_gnm_asset
    from lib.scene import load_scene
    a=load_gnm_asset()
    if not a["joint_morphs"]: pytest.skip("Requires verified morph-aware GNM pack")
    w=wardrobe.resolve_wardrobe(load_scene(ROOT/"presets"/"athletic_walk.json")["character"])
    w["sleeve_length"]=sleeve
    layers=wardrobe.build_wardrobe(a,a["positions"],w,bind_joints=a["joint_bind"])
    t=next(l for l in layers if l["name"]=="top");b=next(l for l in layers if l["name"]=="bottom")
    p=build_plan(a,t,b)
    assert len(p["waist"])==80 and len(p["loop"])==131 and len(p["ext"])==27
    assert len(p["display_rows"])==len(np.unique(p["display_indices"]))
    expected = next(row for row in json.loads((ROOT/"tests"/"fixtures"/"sport_continuous_hem_hashes.json").read_text())["cases"]
                    if row["sleeve"]==sleeve)
    for layer,phase in ((t,7),(b,28)):
        ids=layer["sources"].astype(np.int64)
        layer["posed"]=np.stack([(((ids*13+phase+c*123)%1024)-512)/256 for c in range(3)],axis=1).astype(np.float32)
    xyz,idx=sport_hem_surface(a,w,[t,b])
    assert hashlib.sha256(idx.astype("<u4").tobytes()).hexdigest()==expected["indices_sha256"]
    assert hashlib.sha256(xyz.astype("<f4").tobytes()).hexdigest()==expected["synthetic_xyz_sha256"]
