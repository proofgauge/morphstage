# Bilateral support check and private local frame hook

Builds on the verified left-only short fit `a5bccefb32260a0c7cdb2deade4a53552484d51a`.
No new data, no main change, no production actor. See
[original fit](hold-constrained-retarget.md) for source/rights/official
neutral pack metadata, numeric gates, and limitations.

Independently mirror the same simulated flat support method to the
actual 004 moderate right heel estimate 2929–2971 and toe estimate
2933–2991. Their declared intersection 2933–2971, 39 original frames
(.316654 s), pelvis displacement .303451109 m, Y .879584645–.907083337
m; fixed material patch 279. No source root/clock/ROM change.
Measured right flat hypothesis **NO-GO**: pelvis 39/39, left kinematic
swing 39/39, right exact reach and ROM twist 25/39. Actual failure
frames 2958–2971 require maximum hip-to-ankle .804743110m vs target
right total bone length .801044955m. No weighted skin evaluation or
render for failed right hypothesis. This is flat-hypothesis rejection,
not a proof that source walking is infeasible.

Source foot orientation and estimated heel/toe heights provide a
specific alternative: right sagittal pitch (relative to the declared
flat yaw) +6.385998 to +10.881129 degrees; estimated heel height
-.000233539 to +.011181557 m, toe range -.001549798…+.000615189 m
relative to the same scaled estimated source floor. Source solved
skel/estimated contact points are not force measurements. The actual
heel rise contradicts treating this whole interval as rigid flat
support. Test measured heel-off / forefoot pivot separately; no
root or ROM modification.

## Exact accepted left-only local hook

`diagnose_constrained_hold(clip, asset, support_side="left", frame_callback=callback)`
uses the exact same `_partial_pose_frame` builder as actual weighted
contact. Optional callback is called ONLY if the final smooth
short-fit passes the five limited contact gates and source-relative
jerk guard, with immutable float32 posed joints and rotations plus
corrective weights (same inputs as the foot LBS). Each callback:
`(source_frame_index, relative_seconds, posed_joints_64x3,
posed_rotations_64x3x3, corrective_dict)`. Arrays are local
in-process data, never serialized by this module. No actor render, file
publication or raw dataset redistribution is implemented here.
Caller controls local rendering, must preserve the verified root/pose
and clearly label the partial result: upper body/toes neutral, support
hypothesis, no true gait, wardrobe, full-body collision or art score.

RO actual hook test: indices 2862–2893, exactly32 callbacks, last
relative time .258323 s, dtype float32 and finite/read-only, original
left smooth contact/jerk results identical. Right failed fit does not
qualify for any callback. Formal original 10/10 pytest independently
reproduced by root plus actual source/target contact numerical
result. Added mirrored source overlap pure test; local new direct
11 checks (see reproduction below; original 10 unchanged).

```sh
python -B -m pytest -p no:cacheprovider tests/test_constrained_retarget_prototype.py -q
python -B tests/diagnose_hold_constrained_retarget.py --support right /private/local/Walk_Random_Take_004.bvh /private/local/verified_gnm_pack
```

Full gait remains HOLD; actual right heel-off not yet solved, no
unsupported gap/double-support ground truth, no full source cycle
or actor path. No raw source/target geometry emitted.
