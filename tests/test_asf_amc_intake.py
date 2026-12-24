"""Invented channel tables for parser guards; not data from any capture."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.asf_amc_intake import (  # noqa: E402
    CaptureMetadata, IntakeError, MAX_BYTES, MAX_LINE, MAX_LINES,
    METRES_PER_SOURCE_UNIT, diagnose_lower_mapping, parse_asf, parse_cmu_pair,
)


META = CaptureMetadata("synthetic", "invented-two-frames", 120)
HEAD = """# independent invented example; no captured data
:version 1.10
:name invented
:units
mass 1.0
length 0.45
angle deg
:documentation
Invented for format validation only.
:root
order RZ TX TY RX TZ RY
axis YZX
position 0 0 0
orientation 0 0 0
:bonedata
"""


def _bone(key, bid, dof, *, direction="0 -1 0", length="5.0"):
    fields = f"begin\nid {bid}\nname {key}\ndirection {direction}\nlength {length}\naxis 0 10 0 ZXY\n"
    if dof:
        fields += "dof " + " ".join(dof) + "\nlimits (-20 30)\n"
        fields += "(-30 40)\n" * (len(dof) - 1)
    return fields + "end\n"


# Root and one offset dummy on each side. Independent known channel sequences.
ASFTEXT = HEAD + "".join(
    _bone(key, i, dof, direction="0 0 0" if not dof else "0 -1 0",
          length="0" if not dof else "5")
    for i, (key, dof) in enumerate((
        ("lhipjoint", ()), ("lfemur", ("rz", "rx", "ry")), ("ltibia", ("rx",)),
        ("lfoot", ("rx", "rz")), ("ltoes", ("rx",)),
        ("rhipjoint", ()), ("rfemur", ("rx", "ry", "rz")), ("rtibia", ("rx",)),
        ("rfoot", ("rz", "rx")), ("rtoes", ("rx",)),
    ), 1)
) + """:hierarchy
begin
root lhipjoint rhipjoint
lhipjoint lfemur
lfemur ltibia
ltibia lfoot
lfoot ltoes
rhipjoint rfemur
rfemur rtibia
rtibia rfoot
rfoot rtoes
end
"""

AMCTEXT = """#!OML:ASF invented.asf
:FULLY-SPECIFIED
:DEGREES
10
root 2 3 4 5 6 7
lfemur 8 9 10
ltibia 11
lfoot 12 13
ltoes 14
rfemur 15 16 17
rtibia 18
rfoot 19 20
rtoes 21
11
rtoes 31
rfoot 29 30
rtibia 28
rfemur 25 26 27
ltoes 24
lfoot 22 23
ltibia 21
lfemur 18 19 20
root 12 13 14 15 16 17
"""
ASF = ASFTEXT.encode("ascii")
AMC = AMCTEXT.encode("ascii")


def test_synthetic_pair_preserves_order_units_time_and_raw_hashes():
    capture = parse_cmu_pair(ASF, AMC, META)
    assert capture.metadata.coordinate_system == "asf-native-unverified"
    assert capture.asf_sha256 == hashlib.sha256(ASF).hexdigest()
    assert capture.amc_sha256 == hashlib.sha256(AMC).hexdigest()
    assert capture.asf_bytes == len(ASF) and capture.amc_bytes == len(AMC)
    assert capture.skeleton.version == "1.10"
    assert capture.skeleton.root_order == ("rz", "tx", "ty", "rx", "tz", "ry")
    assert capture.skeleton.root_axis_order == "yzx"
    assert capture.skeleton.angle_unit == "deg" and capture.skeleton.length_unit == .45
    assert capture.skeleton.bones[1].dof == ("rz", "rx", "ry")
    assert capture.skeleton.bones[1].axis_order == "zxy"
    assert capture.skeleton.bones[1].axis_degrees == (0, 10, 0)
    assert capture.skeleton.bones[1].length_metres == pytest.approx(5 * .0254 / .45)
    assert capture.skeleton.bones[1].limits_degrees == ((-20, 30), (-30, 40), (-30, 40))
    assert len(capture.skeleton.bones) == 10 and len(capture.skeleton.channels) == 9
    assert [f.id for f in capture.frames] == [10, 11]
    assert [f.time_seconds for f in capture.frames] == [0, 1 / 120]
    assert capture.root_translation_metres(0) == pytest.approx(
        (3 * METRES_PER_SOURCE_UNIT, 4 * METRES_PER_SOURCE_UNIT, 6 * METRES_PER_SOURCE_UNIT))
    assert capture.frames[1].values == ((12, 13, 14, 15, 16, 17),
                                          (18, 19, 20), (21,), (22, 23), (24,),
                                          (25, 26, 27), (28,), (29, 30), (31,))


def test_crlf_comments_and_non_clamping():
    alternate = AMC.replace(b"ltibia 11", b"ltibia 999 # recorded, not clamped")
    alternate = alternate.replace(b"\n", b"\r\n")
    result = parse_cmu_pair(ASF, alternate, META)
    assert result.frames[0].values[2] == (999,)
    assert result.amc_sha256 == hashlib.sha256(alternate).hexdigest()


@pytest.mark.parametrize("fps", [None, 30, 120.0, True, 0])
def test_missing_or_wrong_catalogue_fps_rejected(fps):
    with pytest.raises(IntakeError):
        CaptureMetadata("synthetic", "invented", fps)


def test_unknown_coordinate_assumption_rejected():
    with pytest.raises(IntakeError):
        CaptureMetadata("synthetic", "invented", 120, "stage-y-up")


@pytest.mark.parametrize("old,new", [
    ("length 0.45", "length 1.0"),
    ("angle deg", "angle rad"),
    ("axis YZX", "axis XXZ"),
    ("RZ TX TY RX TZ RY", "RZ TX TY RX TX RY"),
    ("position 0 0 0", "position 1e999 0 0"),
    ("orientation 0 0 0", "orientation nan 0 0"),
    ("name rfemur", "name LFEMUR"),
    ("id 7", "id 2"),
    ("dof rz rx ry", "dof rz rx rx"),
    ("dof rz rx ry", "dof tz rx ry"),
    ("limits (-20 30)", "limits (-inf 30)"),
    ("limits (-20 30)", "limits (30 -20)"),
    ("limits (-20 30)", "limits (-20, 30)"),
    ("limits (-20 30)", "limits"),
    ("direction 0 -1 0", "direction 0 -2 0"),
    ("length 5\naxis", "length -5\naxis"),
    ("lfemur ltibia", "lfemur unknown"),
    ("root lhipjoint rhipjoint", "root rhipjoint\nltoes lhipjoint"),
    ("root lhipjoint rhipjoint", "root lhipjoint rhipjoint lfemur"),
    ("rfoot rtoes", "rfoot rfoot"),
    (":hierarchy", ":unknown\n:hierarchy"),
    ("axis 0 10 0 ZXY", "axis 0 10 0 ZXY\ncustom 1"),
])
def test_bad_asf(old, new):
    assert old in ASFTEXT
    with pytest.raises(IntakeError):
        parse_asf(ASFTEXT.replace(old, new, 1).encode("ascii"))


@pytest.mark.parametrize("old,new", [
    (":FULLY-SPECIFIED", ":PARTIALLY-SPECIFIED"),
    (":DEGREES", ":RADIANS"),
    (":DEGREES", ":DEGREES\n:UNKNOWN"),
    ("\n11\n", "\n10\n"),
    ("\n11\n", "\n12\n"),
    ("\n10\n", "\n0\n"),
    ("\n10\n", "\n-1\n"),
    ("root 2 3 4 5 6 7", "root 2 3 4 5 6"),
    ("lfoot 12 13", "lfoot 12 13 0"),
    ("ltibia 11", "ltibia NaN"),
    ("ltibia 11", "ltibia 1e400"),
    ("ltibia 11", "ltibia 1000000001"),
    ("ltibia 11", "ltibia 11\nltibia 11"),
    ("ltibia 11\n", ""),
    ("ltibia 11", "lhipjoint 11"),
    ("ltibia 11", "unmapped 11"),
    ("rtoes 21", "rtoes 21\n__import__(1)"),
])
def test_bad_amc(old, new):
    assert old in AMCTEXT
    with pytest.raises(IntakeError):
        parse_cmu_pair(ASF, AMCTEXT.replace(old, new, 1).encode("ascii"), META)


def test_byte_count_control_line_limits_and_non_bytes():
    for bad in (ASF + b" " * MAX_BYTES, ASF + b"\n" * MAX_LINES,
                ASF + b"#" + b"x" * MAX_LINE, ASF + b"\0",
                ASF + b"\xfe", ASF + b"\x0b", bytearray(ASF)):
        with pytest.raises(IntakeError):
            parse_asf(bad)
    with pytest.raises(IntakeError):
        parse_cmu_pair(ASF, AMC + b" " * MAX_BYTES, META)


def _invented_rig():
    return {"jointNames": ["hips", "left_leg", "left_knee", "left_foot", "left_toe_base",
                           "right_leg", "right_knee", "right_foot", "right_toe_base"],
            "parents": [-1, 0, 1, 2, 3, 0, 5, 6, 7]}


def test_mapping_checks_names_parentage_and_rigid_intermediate():
    good = diagnose_lower_mapping(parse_asf(ASF), _invented_rig())
    assert good.lower_schema_compatible and len(good.matches) == 9 and not good.issues
    assert not good.unmapped_animated_source
    rig = _invented_rig()
    rig["parents"][3] = 0
    wrong_target = diagnose_lower_mapping(parse_asf(ASF), rig)
    assert not wrong_target.lower_schema_compatible
    assert "unexpected target parent: left_foot" in wrong_target.issues
    rig = _invented_rig()
    rig["jointNames"][8] = "other"
    missing = diagnose_lower_mapping(parse_asf(ASF), rig)
    assert not missing.lower_schema_compatible and "rtoes" in missing.unmapped_animated_source
    with pytest.raises(IntakeError):
        rig["parents"][3] = 3
        diagnose_lower_mapping(parse_asf(ASF), rig)


def test_mapping_reports_animated_intermediate_without_claiming_composition():
    animated = ASFTEXT.replace("axis 0 10 0 ZXY\nend", "axis 0 10 0 ZXY\ndof rx\nlimits (0 1)\nend", 1)
    result = diagnose_lower_mapping(parse_asf(animated.encode("ascii")), _invented_rig())
    assert not result.lower_schema_compatible
    assert "animated intermediate link needs composition: lfemur" in result.issues
    assert result.unmapped_animated_source == ("lhipjoint",)

def test_internal_complexity_budgets():
    # Exercise the actual guards without allocating near the production caps.
    import lib.asf_amc_intake as intake

    for key, limit in (("MAX_BONES", 2), ("MAX_FRAMES", 1), ("MAX_VALUES", 10)):
        with patch.object(intake, key, limit):
            with pytest.raises(IntakeError):
                parse_cmu_pair(ASF, AMC, META)


def test_truncated_last_frame_or_missing_headers_rejected():
    for bad in (AMC[:-4], b"\n".join(AMC.split(b"\n")[3:]),
                AMC.replace(b"lfoot 22 23\n", b"")):
        with pytest.raises(IntakeError):
            parse_cmu_pair(ASF, bad, META)
