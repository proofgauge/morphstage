"""Ours-only schedule/anchor tests; no mesh or capture asset required."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.authored_one_step_diagnostic import (
    one_step_plan,authored_swing,material_reference,_targets,DT,LIFT,FLOOR)


def test_one_step_all_support_states_and_event_clock():
    route,plan,t=one_step_plan()
    assert route.duration_s==pytest.approx(2.)
    assert len(t)==241
    e=plan.events[0]
    assert e.lift_time_s==pytest.approx(.95)
    assert e.land_time_s==pytest.approx(1.75)
    assert e.previous.position==(.1,0.,0.)
    assert e.target.position==(.1,0.,.25)
    assert plan.at(0.)["support"]=="double"
    assert plan.at(1.1)["support"]=="right"
    assert plan.at(2.)["support"]=="double"
    for x in t:
        eps=plan.at(float(x))
        assert eps["feet"]["right"]["state"]=="stance"
        assert eps["feet"]["right"]["anchor"]["position"]==(-.1,0.,0.)


def test_authored_swing_continuous_and_bounded():
    a=np.array([authored_swing(x) for x in np.linspace(0,1,1001)])
    np.testing.assert_array_equal(a[[0,-1]],[[0.,0.],[1.,0.]])
    assert np.all(np.diff(a[:,0])>=0.)
    assert np.all(a[:,1]>=0.)
    assert a[:,1].max()==pytest.approx(LIFT)
    # Endpoint velocities and accelerations are zero analytically (cubic
    # endpoint factors). Check small-u convergence without importing assets.
    for u in (1e-3,1e-4):
        p,h=authored_swing(u)
        assert max(p,h)/u**2<11.*u
    with pytest.raises(ValueError):authored_swing(-.001)
    with pytest.raises(ValueError):authored_swing(float("nan"))


def test_patch_reference_keeps_fixed_material_and_height_offsets():
    foot=np.array([[0., .001,0.],[.02,.002,0.],[0.,.004,.03],[0.,.01,.04]])
    low,patch,off,offsets=material_reference(foot,np.array([.01,.08,.01]))
    assert low==0
    np.testing.assert_array_equal(patch,[0,1,2])
    np.testing.assert_allclose(offsets,foot[patch]-foot[0])
    np.testing.assert_allclose(off,[.01,.079,.01])
    with pytest.raises(ValueError):material_reference(foot[:2],np.zeros(3))


def test_immutable_stance_and_left_swing_exact_endpoints():
    _,plan,t=one_step_plan()
    records=plan.record()
    ref=(0,np.array([0]),np.array([0.,.08,0.]),np.zeros((1,3)))
    q,contact,support=_targets(plan,t,{"left":ref,"right":ref})
    np.testing.assert_array_equal(q["right"],np.tile(q["right"][0],(len(t),1)))
    lift,land=[round(x/DT) for x in (plan.events[0].lift_time_s,plan.events[0].land_time_s)]
    np.testing.assert_allclose(q["left"][:lift+1],np.tile([.1,.08+FLOOR,0.],(lift+1,1)),atol=1e-12)
    np.testing.assert_allclose(q["left"][land:],np.tile([.1,.08+FLOOR,.25],(len(t)-land,1)),atol=1e-12)
    assert q["left"][:,1].max()==pytest.approx(.08+FLOOR+LIFT)
    assert all(s in ("double","right") for s in support)
    assert plan.record()==records
