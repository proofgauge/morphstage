"""Asset-independent checks for binocular authoring."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from lib.fixation import fixation, fixation_from_fk
from lib.lbs import euler_xyz_matrix
from lib.motion import evaluate_animation


def test_fixation_reprojects_and_keeps_authored_values():
    head = euler_xyz_matrix(.08, -.17, -.14).astype(float)
    point = np.array([.03, 1.55, -.05])
    pivots = [point + head @ [side * .032, 0., 0.] for side in (1, -1)]
    eyes = ("left_eye", "right_eye")
    axes = dict(zip(eyes, ([.002, -.009, 1.], [-.001, -.006, 1.])))
    for depth in (.27, .7, 3.):
        target = point + head @ [.04, -.07, depth]
        controls = fixation(target, head, *pivots, axes=axes)
        lookup = fixation_from_fk(target, ["right_eye", "head", "left_eye"],
                                  [pivots[1], point, pivots[0]], [None, head, None], axes=axes)
        assert controls == lookup
        pose = evaluate_animation({"clip": "talk", "pose": controls}, .91)
        for eye, pivot in zip(eyes, pivots):
            joint = pose.joint(eye)
            direction = head @ euler_xyz_matrix(*np.radians([joint.flex, joint.yaw, joint.roll])) @ axes[eye]
            ray = target - pivot
            assert ray @ direction > 0
            assert np.linalg.norm(np.cross(ray, direction)) < 2e-6


def test_near_convergence_and_zero_axes():
    pivots = ([.032, 0., 0.], [-.032, 0., 0.])
    near = fixation([0., 0., .32], np.eye(3), *pivots)
    far = fixation([0., 0., 2.], np.eye(3), *pivots)
    assert near["left_eye"]["yaw"] < far["left_eye"]["yaw"] < 0
    assert near["right_eye"]["yaw"] == -near["left_eye"]["yaw"]
    pose = evaluate_animation({"clip": "stand", "pose": near}, .6)
    assert pose.joint("left_eye").flex == pose.joint("right_eye").flex == 0


def test_reject_unstageable_geometry():
    left, right = [.03, 0., 0.], [-.03, 0., 0.]
    for target in ([0., 0., -1.], [np.nan, 0., .5], [1., 0., .1], [0., .7, .4]):
        with np.testing.assert_raises(ValueError):
            fixation(target, np.eye(3), left, right)
    for matrix in (np.diag([1., 1., -1.]), np.diag([.5, 2., 1.]), np.zeros((2, 2))):
        with np.testing.assert_raises(ValueError):
            fixation([0., 0., .5], matrix, left, right)
    for pair in ((left, left), (right, left)):
        with np.testing.assert_raises(ValueError):
            fixation([0., 0., .5], np.eye(3), *pair)


def test_focus_frame_retains_clip_and_posture_without_stale_eyes():
    from lib.fixation import focus_frame
    from lib.motion import solve_pose

    names = ["hips", "neck", "head", "left_eye", "right_eye"]
    bind = np.array([[0,0,0], [0,.4,0], [0,.5,0], [.032,.6,.08], [-.032,.6,.08]], dtype=np.float32)
    asset = {"manifest": {"jointNames": names}, "joint_bind": bind,
             "joint_parent": [-1, 0, 1, 2, 2],
             "rig": {"rom": {}, "scapulohumeral": {"onset_deg":30, "ratio":.33}}}
    anim = {"clip":"sit", "posture":{"lumbar_bend":.1}, "pose":{"head":{"yaw":5.}}}
    def mark(positions):
        return positions["head"] + [.1, .06, .8]

    for t in (.8, .02, .8):
        keyed = focus_frame(asset, anim, t, mark)
        posed = evaluate_animation(keyed, t)
        assert posed.support == "sit" and posed.joint("head").yaw == 5
        assert np.isclose(posed.joint("spine_1").flex, 2.4)
        joints, rotations, _, _ = solve_pose(asset, posed)
        target = mark(dict(zip(names, joints)))
        for i in (3, 4):
            ray = rotations[i, :, 2]
            assert np.linalg.norm(np.cross(ray, target - joints[i])) < 1e-6
        assert set(anim["pose"]) == {"head"}
    for invalid in ({"clip":"sleep_side"}, {"motion_source":"unresolved.bvh"}):
        with np.testing.assert_raises(ValueError):
            focus_frame(asset, invalid, 0., mark)
