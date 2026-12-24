# Three authentic HOLD human recordings and explicit anatomical hinge math

Independent follow-up to source intake and actual neutral-GNM transfer
NO-GO `9f6dcc9a4b46aac7fd6d6c888c3a87c00ed9997b`. We compared only
two additional authorized original human recordings (three total), and
tested a proposed explicit geometry-axis hinge representation. **No
source/target raw geometry, motion asset, weighted skin/contact motion,
video, actual actor path or production change.** No target ROM changed.

## Exact first-party reference set

Credit RAI Institute and Boston Dynamics,
[HOLD: Humanoid Omniskill Loco-manipulation Dataset](https://github.com/rai-opensource/hold/tree/f80b04d384d4ec8922c88deada878c88597a3cf9)
(CC BY 4.0, Oct 2026, [license](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE)).
All are unmirrored **100% original human** Vicon BVH recordings, no
80%/robot retarget data. Their official individual LFS pointers/media at the
same fixed revision were verified (HTTP 200, exact size and SHA ETag);
locally acquired under the explicit 4 MiB/file limit and independently
checked byte count/SHA256/ASCII. Only the source registry, numeric parser
and scalar diagnostics are committed; original source files and derived
poses remain private local. No external code executed or other source
downloaded.

| Official original path (under data/bvh/100_percent_scale) | bytes | SHA-256 | frames |
| --- | ---: | --- | ---: |
| [Walk_Random_Take_002.bvh](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_002.bvh) | 3,113,381 | 4b8c308a98816e31fca3b735d1c027b15e318b355d48d547dcc8e0c0762cbc9f | 3900 |
| [Walk_Random_Take_004.bvh](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh) | 3,052,341 | b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576 | 3824 |
| [Walk_Random_Take_007.bvh](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_007.bvh) | 3,053,134 | a9313b4f054054dfbd2779da404b63ec3ede4b305394521b6cedd1a059043df4 | 3816 |

All actual files passed the same strict 29-joint/11 End Site/90 channel
native BVH grammar, exact .008333 s sample interval, and common lower
chain/estimated sole parents, L=.85108 native segment sum. The parser's
reference registry explicitly permits only these three exact identities.
No generic unlabeled file accepted as authenticated source. Time spans
32.490367, 31.857059, 31.790395 seconds, respectively. Native length
units remain unconfirmed; target conversion stays explicitly morphology-
relative target length / source native length.

## Actual source calibration and geometry screening, unchanged method

The existing quiet kinematic-reference and approximately straight path
diagnostics use the same thresholds as 004. No selecting alternative
limits or deleting failed frames to make a candidate appear successful.
Source world calibration is a fixed coordinate choice with the actual
quiet candidate floor shown separately from official Z=0. Estimated
sole bones are postprocessed approximations, not measured GRF/contact.

| Reference | First quiet frames (span s) | Estimated floor Z native | Proper stage basis det / sole X median alignment | Geometric moving windows |
| --- | --- | ---: | --- | ---: |
| 002 | 0–211 (1.758263) | +.001762308 | 1 / .982412 | 52 |
| 004 | 0–114 (.949962) | -.007692947 | 1 / .966749 | 43 |
| 007 | 0–117 (.974961) | -.005196651 | 1 / .980386 | 0 |

002 strongest geometric window 2197–2342: 1.208285 s, chord/arc .997133,
mean speed 1.340612 L/s, forward median .995023. Candidate right/left/right
source estimated contact onsets 2200→2294→2349, span 1.241617 s, inferred
cadence 1.610803/s, displacement 1.650933 L. But even this source window
has no simultaneous conservative candidate supports: height/speed
threshold .01 L/.03 L/s gives 146/146 neither; .02 L/.06 L/s gives 79
neither; .03 L/.06 L/s gives 25 neither. This is source contact-estimate
uncertainty, not flight, definite ground truth or allowable target glide.
004's previous strongest window/candidate repeat remain unchanged.
007 has a valid quiet reference but **no** geometric forward window
under the independently declared selection rule; no source gait cycle
was invented, and no transfer attempted.

## Knee calibration ambiguity across THREE actual files

Source per-joint canonical relative knee rotation is a pure X hinge
numerically in all three files (max canonical off-axis below 2e-14°).
The independently signed geometry segment angle agrees within 1.18e-13°
and the zero pose is collinear. Thus negative angles are present in the
solved source model, not a mistaken Euler order. Same scalar reference
diagnostics on actual initial quiet frames:

| reference | quiet median left/right flex (deg) | full trial negative flex frames left/right |
| --- | --- | --- |
| 002 | -3.23515 / -1.78945 | 607 / 643 |
| 004 | +.98140 / -4.00990 | 387 / 726 |
| 007 | -1.72025 / -3.34850 | 157 / 169 |

Same performer/model proportions do not prove identical standing
posture or a constant physical knee-zero offset. Side/recording
variation is substantial, and original marker/static anatomical
calibration is not provided. These observations cannot establish
genuine anatomical hyperextension versus source optical/solve zero
ambiguity; [earlier primary Vicon calibration and clinical reference
notes](https://github.com/proofgauge/morphstage/blob/9f6dcc9a4b46aac7fd6d6c888c3a87c00ed9997b/docs/hold-gnm-transfer-diagnostic.md)
remain applicable, not evidence of a specific source calibration.
**Do not subtract quiet median, clamp negative source angles, timewarp
or relax existing target 0–150° flexion.**

## Proposed explicit anatomy-axis hinge (math, not target evaluator)

Existing target world-X knee SIGN is incompatible with the geometry-
aligned local rotation (real neutral GNM geometric knee axis around
5.36237° away from production world X). An explicit representation
can preserve the measured canonical hinge angle instead of implicitly
treating a tilted anatomical hinge as world-X Euler:
`explicit_anatomical_hinge(rotation, target_axis, existing_flex_limits)`
requires a proper pure-X canonical source rotation, a unit declared
target axis and the **same existing ROM**; extracts the principal flexion
angle, rejects negative/out-of-range/other DOFs and builds the explicit
proper Rodrigues rotation about that target axis. Independent
`Q_target R_x Q_target^T` oracle checks the same rotation. Unlike the
old world-hinge contrast it preserves the geometry-declared axis, but
does not automatically become supported by existing semantic SIGN/FK
input path. This is an explicitly new matrix-aware diagnostic contract.
The geometric lateral axis is a rest-segment-based *candidate*, not a
verified clinical knee-axis measurement. An actual GNM evaluation
path, true source/target dynamic hinge alignment, correctives, shape
variants, collision/contacts and regression gates are required before
production adoption. No hidden axis projection, limit widening or
new knee yaw/roll.

Real source knee matrix experiment with actual neutral target geometric
axes (scalar results only) agrees with direct geometry rotation by
<=1e-15 where source flexion passes the unchanged ROM:

| Reference | Explicit axis math pass left/right (all frames) | candidate-cycle left/right |
| --- | --- | --- |
| 002 | 3293/3900, 3257/3900 | 143/150, 141/150 |
| 004 | 3437/3824, 3098/3824 | 118/145, 134/145 |
| 007 | 3659/3816, 3647/3816 | no candidate cycle |

This isolates the representation mismatch mathematically, but **does
not** eliminate the source negative flexion problem or prove real
target hinge kinematics. Existing production world-X knee contrast
has the same passing angle counts. No target skinning was performed.

## Strict actual-source → actual rated neutral GNM transfer result

Source transfer uses previously validated source anatomical frames,
target bind/official bone basis and one actual chord-derived road yaw
separate from local pelvic ROM. Fixed morphology-relative scale
.940447766 target m per native source unit. Current target ROM and SIGN
unchanged, neither source timing nor angles clamped.

| Candidate repeat | local hips | L/R legs | L/R feet | geometry knees | semantic world-hinge contrast L/R | all rated hinge-contrast frames |
| --- | ---: | --- | --- | --- | --- | ---: |
| 002 2200–2349 (150 frames) | 150 | 150/150 | 137/94 | 0/150 each | 143/141 | 78 |
| 004 2859–3003 (145 frames) | 145 | 127/145 | 131/88 | 0/145 each | 118/134 | 54 |
| 007 | no forward repeat | — | — | — | — | — |

002 proposed root height .863931–.892163 m, displacement 1.321401 m,
stage heading +.23650° on its candidate chord. 004 root proposal
.871262–.907083 m, displacement 1.241080 m. Neither is target
root/contact acceptance. Scanned all 52/43 independent geometric
windows: geometry all-rated whole-window passes **0/52 and 0/43**, and
explicit world-hinge contrast all-rated whole-window passes **0/52
and 0/43**. Maximum contiguous rated contrast interval for 002
2319–2367 (.399984 s), 004 3337–3382 (.374985 s); maximum
knee/ankle-only interval .399984 and .591643 s respectively. No
full unchanged-gate walking cycle. Current toe ROM missing both,
upper body motion unvalidated, true target weighted contacts/sole
patch and cloth not executed. **Retarget NO-GO.** The proposed explicit
hinge representation does not make a source cycle pass.

## Verification and use

Exact candidate before note `c10076faa5aa9286828c8f84a1d229b4ad84c5a5`;
parser registry blob `e5584653854aa418504c1bbb09a9cf233497fb34`,
analysis reference identity `1c7c09692bfad77a7829027c46f74d3ae3f4fefb`,
comparison `447f84e6f54b6fb4f848492d6e303a45166acaea`,
tests `604500f380c7b0626fdbe971195ca077d76cda65`,
CLI `6ae2b3a50ac71a513aee5288562b9938cab53854`.
Readbacks exact. RO direct exact prior/new synthetic assertions
**38/38 passed** (not formal file-based pytest); actual three private
pinned source files and authorized existing GNM target metadata ran
the above numeric diagnostics. No raw positions/rotations or clips
are published. No target LBS, contact validation, full motion or CI.
Formal explicit local commands:

```sh
python -B -m pytest -p no:cacheprovider tests/test_hold_bvh_intake.py tests/test_hold_gnm_transfer_diagnostic.py tests/test_hold_reference_comparison.py -q
python -B tests/diagnose_hold_reference_comparison.py --reference 002 /private/local/Walk_Random_Take_002.bvh /private/local/verified_gnm_pack
```

Use only 002/004/007 with exact matching file and reference ID.
No mass acquisition or additional source downloads. Next work must
address explicit GNM anatomical hinge axes, toe ROM and faithful
source contact uncertainty without relaxing verified target gates,
then evaluate actual complete retarget with weighted geometry and
stage continuity before anything is adopted.
