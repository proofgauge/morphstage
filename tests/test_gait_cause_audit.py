"""Numerical gait-cause audit primitives, not actual source or a body model."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.gait_cause_audit import choose_speed_window,hull_distance,proxy_center,geometric_root_lowering_witness,PROXY_WEIGHTS
from lib.authored_one_step_diagnostic import one_step_plan


def test_fixed_speed_window_only_matches_if_original_profile_and_path_agree():
    route,_,t=one_step_plan()
    q=np.array([route.at(float(x))["position"] for x in t])
    r=choose_speed_window(q,1./120.,q,1./120.)
    assert r["strict_match_count"]==1
    assert r["matched"]["source_ticks"]==[0,240]
    s=q.copy();s[:,2]*=3.
    r=choose_speed_window(s,1./120.,q,1./120.)
    assert r["strict_match_count"]==0 and r["matched"] is None
    assert r["nearest_speed_only_not_accepted"]["source_ticks"]==[0,240]


def test_geometric_hull_does_not_invent_area_for_point_or_line_or_unknown():
    p=np.array([[0.,0.],[0.,1.],[1.,1.],[1.,0.]])
    assert hull_distance(p,[.5,.5])==(0.,4,True)
    assert hull_distance(p,[2.,.5])==pytest.approx((1.,4,False))
    assert hull_distance(p[:2],[.5,.5])==pytest.approx((.5,2,False))
    assert hull_distance(p[:1],[.3,.4])==pytest.approx((.5,1,False))
    assert hull_distance(np.empty((0,2)),[0.,0.])==(None,0,False)


def test_proxy_is_explicit_and_translation_equivariant():
    p=np.array([[1.,2.,3.],[.4,.5,.6]])
    keys=["hips","neck","head"]
    for s in ("left","right"):
        keys.extend(s+"_"+j for j in ("hip","knee","ankle","heel","toe","shoulder","elbow","wrist"))
    body={k:p.copy() for k in keys}
    assert sum(PROXY_WEIGHTS.values())==pytest.approx(1.)
    np.testing.assert_allclose(proxy_center(body),p,atol=1e-14)
    body={k:v+np.array([.2,-.1,.3]) for k,v in body.items()}
    np.testing.assert_allclose(proxy_center(body),p+[.2,-.1,.3],atol=1e-14)


def test_geometric_height_witness_reports_unreachable_not_angle_clamp():
    h=np.array([[0.,.76,0.]])
    f=np.zeros((1,3))
    k=np.array([[0.,.38,np.sqrt(.40**2-.38**2)]])
    b={s+"_"+x:v for s in ("left","right") for x,v in (("hip",h),("knee",k),("ankle",f))}
    r=geometric_root_lowering_witness(b)
    assert r["left"]["current"]["geometric_knee_bend_deg"]>0.
    assert r["left"]["without_authored_50mm_lowering"]["geometric_knee_bend_deg"] is None
