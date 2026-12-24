"""Invented BVH/channel fixtures; measured source is only in a local diagnostic."""
from __future__ import annotations

from pathlib import Path
import hashlib
import sys
from unittest.mock import patch

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib import hold_bvh_intake as intake  # noqa: E402
from lib.hold_source_analysis import (  # noqa: E402
    _geometric_windows, _source_window_contacts, stationary_reference,
)


# Entirely invented, including duplicated endpoint and nonleaf endpoint
# structure; no coordinates/angles from HOLD.
TEXT = """HIERARCHY
ROOT World {
 OFFSET 0 0 0
 CHANNELS 3 Zrotation Xrotation Yrotation
 JOINT Hips {
  OFFSET 1 0 0
  CHANNELS 6 Xposition Yposition Zposition Xrotation Zrotation Yrotation
  JOINT Knee {
   OFFSET 0 1 0
   CHANNELS 3 Xrotation Yrotation Zrotation
   End Site { OFFSET 0 1 0 }
   End Site { OFFSET 0 1 0 }
   JOINT Toe {
    OFFSET 0 0 1
    CHANNELS 0
    End Site { OFFSET 0 0 1 }
   }
  }
 }
}
MOTION
Frames: 2
Frame Time: 0.01
0 0 0  0 0 0  0 0 0  0 0 0
90 0 0  2 0 0  90 90 0  0 0 0
"""
RAW = TEXT.encode("ascii")


def test_strict_fixture_preserves_channels_endpoint_variants_and_hash():
    clip = intake.parse_bvh_native(RAW)
    assert clip.sha256 == hashlib.sha256(RAW).hexdigest()
    assert clip.original_bytes == len(RAW)
    assert clip.frame_count == 2 and clip.channel_count == 12 and clip.frame_time_s == .01
    assert [j.name for j in clip.joints] == ["World","Hips","Knee","Toe"]
    assert [j.parent for j in clip.joints] == [-1,0,1,2]
    assert clip.joints[1].channels == ("Xposition","Yposition","Zposition","Xrotation","Zrotation","Yrotation")
    assert clip.joints[1].first_channel == 3 and clip.joints[2].first_channel == 9
    assert len(clip.joints[2].end_offsets) == 2 and clip.joints[2].end_offsets[0] == clip.joints[2].end_offsets[1]
    assert not clip.values.flags.writeable
    with pytest.raises(intake.BvhIntakeError, match="size/hash"):
        intake.parse_hold_reference(RAW)


def test_declared_intrinsic_order_child_translation_and_parent_accumulation():
    clip = intake.parse_bvh_native(RAW)
    p,r = intake.evaluate_native_fk(clip)
    assert p[0] == pytest.approx(np.array([[0.,0,0],[1,0,0],[1,1,0],[1,1,1]]))
    # World Rz(90) moves Hips translation (1+2,0,0) to world y=3.
    # Hips local Rx(90)@Rz(90) maps Knee +Y to -X, world -Y,
    # while the Toe's +Z is mapped by Hips to world +X.
    assert p[1] == pytest.approx(np.array([[0.,0,0],[0,3,0],[0,2,0],[1,2,0]]), abs=1e-12)
    assert r[1,1] == pytest.approx(np.array([[0,0,1],[0,-1,0],[1,0,0]]), abs=1e-12)
    assert np.max(np.abs(np.swapaxes(r,-1,-2)@r-np.eye(3))) < 1e-12
    assert intake.parse_bvh_native(RAW.replace(b"\n",b"\r\n")).sha256 != clip.sha256


@pytest.mark.parametrize("old,new", [
    ("ROOT World", "JOINT World"),
    ("JOINT Toe", "JOINT world"),
    ("OFFSET 1 0 0", "OFFSET 1 nan 0"),
    ("OFFSET 1 0 0", "OFFSET 1 1e999 0"),
    ("OFFSET 1 0 0", "OFFSET 1 2 3 4"),
    ("CHANNELS 3 Zrotation Xrotation Yrotation", "CHANNELS 3 Zrotation Xrotation Zrotation"),
    ("CHANNELS 6 Xposition Yposition Zposition Xrotation Zrotation Yrotation",
     "CHANNELS 6 Xposition Yposition Xrotation Zposition Zrotation Yrotation"),
    ("CHANNELS 3 Xrotation Yrotation Zrotation", "CHANNELS 3 Xposition Yposition Zposition"),
    ("CHANNELS 0", "CHANNELS 9"),
    ("End Site { OFFSET 0 1 0 }", "End Site { OFFSET 0 1 0 JUNK }"),
    ("JOINT Toe {", "UNKNOWN Toe {"),
    ("MOTION\nFrames:", "MOTION\nMOTION\nFrames:"),
    ("Frames: 2", "Frames: 1"),
    ("Frames: 2", "Frames: 3"),
    ("Frame Time: 0.01", "Frame Time: 0"),
    ("Frame Time: 0.01", "Frame Time: nan"),
    ("90 0 0  2 0 0", "90 0  2 0 0"),
    ("90 0 0  2 0 0", "90 0 0  2 0 0 99"),
    ("90 0 0  2 0 0", "NaN 0 0  2 0 0"),
    ("90 0 0  2 0 0", "1e309 0 0  2 0 0"),
    ("90 0 0  2 0 0", "__import__(x) 0 0  2 0 0"),
])
def test_bad_grammar_and_motion_rejected(old,new):
    with pytest.raises(intake.BvhIntakeError):
        intake.parse_bvh_native(TEXT.replace(old,new,1).encode("ascii"))


def test_byte_and_complexity_guards():
    for bad in (bytearray(RAW),RAW+b"\0",RAW+b"\xff",RAW+b"\v",
                RAW+b"x"*intake.MAX_BYTES,RAW+b"\n"*intake.MAX_LINES,
                RAW+b"x"*intake.MAX_LINE):
        with pytest.raises(intake.BvhIntakeError):
            intake.parse_bvh_native(bad)
    for key,cap in (("MAX_JOINTS",2),("MAX_DEPTH",2),("MAX_CHANNELS",6),
                    ("MAX_VALUES",12),("MAX_FRAMES",1),("MAX_FK_TRANSFORMS",2)):
        with patch.object(intake,key,cap),pytest.raises(intake.BvhIntakeError):
            intake.parse_bvh_native(RAW)


def _stationary():
    n = 61
    hips = np.tile([0.,0.,1.],(n,1))
    left = np.tile([0.,.1,.92],(n,1));right = np.tile([0.,-.1,.92],(n,1))
    sole = np.tile([[-.05,.1,-.01],[.15,.1,-.01],[-.05,-.1,-.01],[.15,-.1,-.01]],(n,1,1))
    axes = np.tile([1.,0,0],(n,4,1))
    return hips,left,right,sole,axes


def test_source_calibration_requires_reference_and_proper_anatomical_basis():
    hips,left,right,sole,axes = _stationary()
    cal,report = stationary_reference(hips,left,right,sole,axes,.01,.85)
    assert cal and report["first_quiet_window"] == [0,60]
    assert cal.stationary_floor_native == -.01
    assert cal.source_to_stage == pytest.approx(np.array([[0,1,0],[0,0,1],[1,0,0]]))
    assert np.linalg.det(cal.source_to_stage) == pytest.approx(1)
    assert cal.morphology_scale(.9) == pytest.approx(.9/.85)
    with pytest.raises(intake.BvhIntakeError):
        cal.morphology_scale(0)
    bad,info = stationary_reference(hips,left,right,sole,-axes,.01,.85)
    assert bad is None and "calibration_rejected" in info
    moving = hips.copy();moving[:,0] = np.arange(len(hips))*.01
    absent,info=stationary_reference(moving,left,right,sole,axes,.01,.85)
    assert absent is None and info["quiet_windows"] == 0


def test_geometric_straight_selection_does_not_require_tiny_pelvis_yaw_rate():
    t=np.arange(301)*.01
    hips=np.stack([t,np.zeros_like(t),np.ones_like(t)],axis=1)
    # A synthetic straight path with large within-stride pelvis yaw rate, but
    # small heading span and strong forward alignment.
    heading=.10*np.sin(2*np.pi*2*t)
    alignment=np.cos(heading)
    count,candidates=_geometric_windows(hips,np.ones_like(t),alignment,heading,.01,1.)
    assert count>0 and candidates
    assert candidates[0]["chord_arc_ratio"] == pytest.approx(1)
    assert candidates[0]["heading_span_degrees"] < 12
    # Never claim a source candidate has foot contact when all points are high.
    cal,_=stationary_reference(*_stationary(),.01,.85)
    assert cal
    soles=np.ones((len(t),4,3));speeds=np.zeros((len(t),4))
    result=_source_window_contacts(soles,speeds,cal,hips,heading,.01,candidates[0])
    assert result["candidate_same_side_repeat"] is None
    assert all(q["both_frames"]==0 and q["neither_frames"]>0 for q in result["contact_thresholds"])
