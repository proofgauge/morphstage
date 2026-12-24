"""Data-free containment regressions for source-aware distal warp scope."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from distal_arm_warp_scope import distal_arm_warp_scope,blend_legacy_warp,retain_legacy_endpoint_offset


def fixture():
    names=("hips","left_arm","left_elbow","left_hand","right_arm","right_elbow","right_hand")
    w=np.zeros((7,6),np.float32)
    w[3,0]=1.;w[5,1]=1.;w[1,2]=.5;w[2,2]=.5
    w[1,3]=.8;w[2,3]=.2;w[0,4:]=1.
    skin=np.ones(6,bool);head=np.zeros(6,bool);head[-1]=True
    distal=np.array([1,1,0,0,0,0],bool)
    return w,names,skin,head,distal


def test_official_distal_scope_only_and_exact_endpoints():
    w,n,s,h,d=fixture()
    q=distal_arm_warp_scope(w,n,s,h,d)
    assert np.array_equal(q[:2],np.ones(2))
    assert 0.<q[2]<1.
    # Float32 .2 is represented just above .2: near-zero transition
    # numerical tail is checked, not used to admit torso material.
    assert q[3]<1e-14
    assert q[4]==q[5]==0.
    raw=np.arange(18,dtype=np.float32).reshape(6,3)
    legacy=raw.copy();legacy[:,0]+=4.
    a=blend_legacy_warp(raw,legacy,q)
    assert a[:2].tobytes()==raw[:2].tobytes()
    assert a[4:].tobytes()==legacy[4:].tobytes()
    assert raw[2,0]<a[2,0]<legacy[2,0]


def test_scope_fail_closed_unrelated_dominance_and_missing_source_group():
    w,n,s,h,d=fixture()
    bad=w.copy();bad[:,4]=0.;bad[0,4]=.6;bad[2,4]=.4
    with pytest.raises(ValueError):distal_arm_warp_scope(bad,n,s,h,d)
    for k in (float("nan"),-1.,5.):
        bad=w.copy();bad[3,0]=k
        with pytest.raises(ValueError):distal_arm_warp_scope(bad,n,s,h,d)
    bad=w.copy();bad[:,0]=0.;bad[3,0]=.5;bad[1,0]=.5
    with pytest.raises(ValueError):distal_arm_warp_scope(bad,n,s,h,d)
    d=d.copy();d[:]=False
    with pytest.raises(ValueError):distal_arm_warp_scope(w,n,s,h,d)


def test_preserve_existing_downstream_offset_and_outer_bytes():
    w,n,s,h,d=fixture();q=distal_arm_warp_scope(w,n,s,h,d)
    raw=np.arange(18,dtype=np.float32).reshape(6,3)
    legacy=raw.copy();legacy[:,0]+=8.
    newer=blend_legacy_warp(raw,legacy,q)
    final=legacy.copy();final[:,2]+=2.
    endpoint=retain_legacy_endpoint_offset(final,legacy,newer,q)
    assert endpoint[q==0].tobytes()==final[q==0].tobytes()
    np.testing.assert_array_equal(endpoint[:2],raw[:2]+[0.,0.,2.])
    with pytest.raises(ValueError):blend_legacy_warp(raw,legacy,np.full(len(q),float("nan")))
