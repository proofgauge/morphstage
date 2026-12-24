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


from distal_arm_warp_scope import geodesic_distal_scope,GEODESIC_FADE_M


def strip_fixture():
    # Source material graph, not a world-distance nearest-point lookup.
    p=np.array([[i*.02,j*.01,0.] for i in range(7) for j in (0,1)],dtype=np.float64)
    tri=np.array([[2*i,2*i+1,2*i+2] for i in range(6)]+[[2*i+1,2*i+2,2*i+3] for i in range(6)],dtype=np.int32)
    old=np.zeros(len(p));old[:2]=1.;old[2:4]=.5
    n=("hips","left_arm","left_elbow","left_hand","right_arm","right_elbow","right_hand")
    w=np.zeros((len(n),len(p)),np.float64);w[1,:]=1.;w[1,:2]=0.;w[3,:2]=1.
    w[1,-2:]=0.;w[0,-2:]=1.
    skin=np.ones(len(p),bool);head=np.zeros(len(p),bool)
    return p,tri,old,w,n,skin,head


def test_geodesic_fade_exact_core_and_material_support():
    p,tri,old,w,n,s,h=strip_fixture()
    q,d=geodesic_distal_scope(p,tri,old,w,n,s,h)
    assert np.array_equal(q[:2],np.ones(2))
    assert q[2]==pytest.approx(1-(.02/.06)**2*(3-2*.02/.06))
    assert q[4]==pytest.approx(1-(.04/.06)**2*(3-2*.04/.06))
    assert np.max(q[6:])<=1e-12
    assert d["nearest_forbidden_boundary_m"]==pytest.approx(.1)
    assert d["dominant_non_arm_support_rows"]==0
    assert d["geodesic_fade_m_ours"]==GEODESIC_FADE_M


def test_geodesic_rejects_forbidden_boundary_and_old_scope_too_far():
    p,tri,old,w,n,s,h=strip_fixture()
    bad=w.copy();bad[:,4:]=0.;bad[0,4:]=1.
    with pytest.raises(ValueError):geodesic_distal_scope(p,tri,old,bad,n,s,h)
    far=old.copy();far[8]=.01
    with pytest.raises(ValueError):geodesic_distal_scope(p,tri,far,w,n,s,h)
    malformed=tri.copy();malformed[0,0]=len(p)
    with pytest.raises(ValueError):geodesic_distal_scope(p,malformed,old,w,n,s,h)
