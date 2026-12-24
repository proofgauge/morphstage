"""Invented support weights, not a synthetic substitute for GNM."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from knee_corrective_scope import authored_knee_support,localize_authored_knees


def _sample():
    names=[s+"_"+j for s in ("left","right") for j in ("leg","knee","foot","toe_base")]
    b=np.array([[.1,1,0],[.1,.5,0],[.1,0,0],[.1,0,.15],
                [-.1,1,0],[-.1,.5,0],[-.1,0,0],[-.1,0,.15]],dtype=np.float32)
    p=np.array([[.1,.9,0],[.1,.5,0],[.1,.25,0],[.1,.1875,0],
                [.1,.125,0],[.1,0,0],[.1,.5,0],[.1,.1875,0],
                [-.1,.5,0]],dtype=np.float32)
    w=np.zeros((8,len(p)),dtype=np.float32)
    for i,k in enumerate([0,1,1,1,1,2,3,1,5]):w[k,i]=1.
    w[1,7]=.5;w[2,7]=.5
    return p,b,w,names


def test_proxy_has_smooth_distal_and_weight_taper_no_ankle_or_opposite_support():
    s=authored_knee_support(*_sample(),"left")
    np.testing.assert_array_equal(s,[1.,1.,1.,.5,0.,0.,0.,.25,0.])


def test_localization_preserves_all_other_bytes_and_never_increases_delta():
    p,b,w,names=_sample()
    left=np.tile(np.array([.002,-.003,.006],np.float32),(len(p),1))
    left[8]=[-0.,0.,-0.]
    right=np.array(left,copy=True);other=np.copy(left)
    old={"flex_knee_l":left,"flex_knee_r":right,"crouch_compress":other}
    snapshot={k:v.tobytes() for k,v in old.items()}
    new=localize_authored_knees(p,b,w,names,old,trained_pose_correctives=False)
    assert all(old[k].tobytes()==v for k,v in snapshot.items())
    assert new["crouch_compress"] is other
    assert left[8].tobytes()==new["flex_knee_l"][8].tobytes()
    for s in ("flex_knee_l","flex_knee_r"):
        assert np.all(np.linalg.norm(new[s],axis=1)<=np.linalg.norm(old[s],axis=1))
    np.testing.assert_array_equal(new["flex_knee_l"][:3],left[:3])
    np.testing.assert_array_equal(new["flex_knee_l"][4:7],np.zeros((3,3)))


def test_reject_trained_or_unknown_source_correction_and_invalid_weights():
    p,b,w,names=_sample();v=np.zeros_like(p)
    old={"flex_knee_l":v,"flex_knee_r":v}
    for trained in (True,None):
        with pytest.raises(ValueError):
            localize_authored_knees(p,b,w,names,old,trained_pose_correctives=trained)
    w[0,0]=2.
    with pytest.raises(ValueError):authored_knee_support(p,b,w,names,"left")

def test_malformed_finite_float32_axis_overflow_is_rejected_before_clipping():
    p,b,w,names=_sample()
    huge=np.finfo(np.float32).max
    b[1,1]=huge
    b[2,1]=-huge
    with pytest.raises(ValueError,match="unrepresentable"):
        authored_knee_support(p,b,w,names,"left")
    v=np.ones_like(p,dtype=np.float32)
    with pytest.raises(ValueError):
        localize_authored_knees(p,b,w,names,{"flex_knee_l":v,"flex_knee_r":v},
                                 trained_pose_correctives=False)


def test_finite_float64_axis_length_and_projection_overflow_fail_closed():
    p,b,w,names=_sample()
    p=p.astype(np.float64);b=b.astype(np.float64)
    extreme=np.finfo(np.float64).max
    b1=b.copy();b1[1,1]=extreme;b1[2,1]=-extreme
    with pytest.raises(ValueError):authored_knee_support(p,b1,w,names,"left")
    b2=b.copy();b2[2,1]=-1e200
    with pytest.raises(ValueError):authored_knee_support(p,b2,w,names,"left")
    b3=b.copy();b3[2,1]=-100.
    p3=p.copy();p3[0,1]=extreme
    with pytest.raises(ValueError):authored_knee_support(p3,b3,w,names,"left")


def test_nan_empty_and_unsupported_numeric_input_fail_closed():
    p,b,w,names=_sample()
    p[0,0]=np.nan
    with pytest.raises(ValueError):authored_knee_support(p,b,w,names,"left")
    with pytest.raises(ValueError):authored_knee_support(p[:0],b,w[:,:0],names,"left")
    with pytest.raises(ValueError):authored_knee_support(p.astype(str),b,w,names,"left")

def test_fresh_verified_body_pack_has_active_knee_proxy_but_no_foot_leakage():
    # Existing CI exports the official, verified local source before tests.
    # No mock body, download, or skip; this is a real runtime-pack contract.
    root=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root/"blender"))
    from lib.gnm_io import load_gnm_asset
    from lib.plant import foot_masks
    asset=load_gnm_asset()
    assert asset["manifest"]["sourceWeightsSha256"]==(
        "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353")
    for s,mask in zip(("l","r"),foot_masks(asset["positions"]),strict=True):
        delta=asset["correctives"]["flex_knee_"+s]
        assert int(mask.sum())>1000
        assert np.isfinite(delta).all()
        assert np.count_nonzero(delta[mask])==0
        assert int(np.count_nonzero(np.linalg.norm(delta,axis=1)>0.))>1000
        assert float(np.linalg.norm(delta,axis=1).max())>.007
