from pathlib import Path
import sys,json
import numpy as np
import pytest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'blender'))
from lib.facial_diffuse import diffuse_ratio
FIX=json.loads((ROOT/'tests/fixtures/facial_diffuse.json').read_text())
def test_fixture():
    p=np.array(FIX['positions'],np.float32).reshape(-1,3)
    f=np.array(FIX['indices'],np.uint32)
    h=np.array(FIX['head'],bool);s=np.array(FIX['skin'],bool)
    r=diffuse_ratio(p,f,h,s)
    assert np.allclose(r.ravel(),FIX['expected'],atol=2e-7,rtol=0)
    assert np.array_equal(r[~(h&s)],np.ones_like(r[~(h&s)]))
    q=p[f.reshape(-1,3)].astype(float)
    area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*.5
    w=np.zeros(len(p));np.add.at(w,f,np.repeat(area/3,3));w[~(h&s)]=0
    assert np.max(np.abs((r*w[:,None]).sum(0)/w.sum()-1))<2e-7
    assert np.all(r>0) and np.any(r[h&s]!=1)
def test_invalid_rejected():
    p=np.zeros((3,3))
    with pytest.raises(ValueError): diffuse_ratio(p,[0,1,2],[1,1,1],[1,1,1])
    with pytest.raises(ValueError): diffuse_ratio(p,[0,1,4],[1,1,1],[1,1,1])
