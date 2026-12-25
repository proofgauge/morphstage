# Binocular fixation for authored poses

Status: research branch. Check the rendered eyes and eyelids at shot distance
before using any gesture. No assets or new animation schema fields are required.

This integrates the explicit-axis priority experiment from
[9fe584e](https://github.com/proofgauge/morphstage/commit/9fe584ebdb34c500fbd0014d9001d622c72ef7bf)
with the per-actor eye pivots already in the current renderer. A zero yaw or
pitch is an intentional direction. The idle gaze only fills missing axes.
The authored override affects neither the other eye's uncontrolled axes nor
the breathing or blink clocks.

## Work in a single space

Use the current actor's matched bind for both skinning and forward kinematics
(FK). Pass the two current eye pivots, their parent's rotation and the target
in the same FK space before orientation, planting and scene placement.
Left is positive X, up is positive Y and forward is positive Z. If a target
is stored in scene space, undo all later transforms first.

`fixation` independently aims each pivot at the mark. A target at close range
typically needs different yaw angles. The default ray is local +Z. For a
calibrated result, pass `axes` with a vector from each eye's bind pivot to
that eye's neutral pupil centroid. Both vectors belong to this identity in
the bind pose. Do not use an already rotated pupil as the rest axis.

The inverse solves the existing zero-roll Ry(yaw) Rx(flex) convention.
Angles are degrees. Yaw over 32° or pitch over 28° rejects the mark. These
are conservative staging limits for this experiment. They do not estimate
individual human ranges. Move the head, shift the mark or stage a new shot.
On a moving head recompute the eye rotations at each sample.

## Python

After applying the current actor's eye bind and constructing the same
animation dictionary as the character evaluator (including posture, gait
and pose), overlay both eyes on one sample.

```python
from lib.fixation import focus_frame
from lib.motion import evaluate_animation, solve_pose

# Example of an actor-relative mark, 60 cm in front of the head.
def mark(joints):
    return joints["head"] + [.06, .04, .60]

sample = focus_frame(actor_asset, animation, time, mark)
posed = evaluate_animation(sample, time)
joints, rotations, local, weights = solve_pose(actor_asset, posed)
```

A constant 3-vector is also accepted in place of the callable. The helper
evaluates the base clip with no retained time state. Pass the original
animation on each call. Resolve external motion first. Sleeping poses are
excluded. Do not write a sparse pair of eyes into `animation.pose_keys`.
Pose keys replace the sampled clip. The override belongs in this frame's
`pose` alongside the other controls. For a static scene document this
corresponds to `character.pose`.

## TypeScript

Use `fixation(target, head, left, right, axes?)` from
`packages/studio/src/motion/fixation.ts`. Supply the row-major 3×3 head
rotation, then left and right pivot triples. Merge the result into the
frame's pose. Pass the same overrides to `evaluateAnimation` and the last
argument of `applyLife` before evaluating the final FK. The Studio renderer
already forwards static pose overrides. This helper does not add automatic
target tracking to the UI or a new keyframe importer.

## Verification

The focused Python tests exercise near and far marks, pupil calibration,
head motion, out-of-order samples, the base clip, zero axes and invalid
geometry. Studio tests cover reprojection, explicit zero and invalid inputs.
Local checks used 432 shared FK configurations in both solvers. The sampled
angle difference was under 0.00001°. The two solvers shared inputs. This
does not assert that the two animation engines produce identical body poses.

A pupil ray test cannot establish visibility through lids or glasses,
emotional readability, eyelid closure, skin contact or gaze as seen through
the final camera. These still need independent inspection. No elbow or
clothing experiments are enabled here.

Reference for separate eye, head and trunk motion:
[Pejsa et al., gaze shift model](https://graphics.cs.wisc.edu/Papers/2015/PAGM15/tiis15-pejsa.pdf).
