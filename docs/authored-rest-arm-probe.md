# Fixed measured quiet direction, rest-arm research (HOLD)
 
Source-only independent candidate; full walking, skin and garment acceptance
not asserted. Existing main unchanged. This branch is not the prior
rejected lateral-pelvis variant. Base `a30de87a862d69a74898777f7fd20c189df37942`;
same reachable root height, zero-twist lower solver, two-second clock,
foot anchors, scoped knee correctives and original GNM body hierarchy.

The existing authorized frozen HOLD 004 reference (SHA256
`b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`)
supplies only median normalized upper/forearm segment directions in its
original pelvis-local frames 0–30, native dt .008333 s. No captured
motion array, data, model, output mesh or image is published here.
Upper rotations are the single minimal rotation from target bind
direction to that median reference direction. Axial twist is not
observed. Existing elbow only admits local Z geometry, so a single
projected forearm direction is used; left residual 9.50 degrees, right
0.59 degrees. All four local matrices pass existing semantic-axis
representation and ROM. Wrist, shoulder/clavicle, spine, root and all
lower joint matrices remain unchanged outside the arm subtrees.
No natural arm swing or source-matched walking claimed.

Actual 241 ticks old/new lower gate reports are exactly equal; both
pass. The strict lower skin material invariant fails: existing semantic
right arm flex 9.1975 degrees activates `raise_arm_r`, yielding up to
38.3 nanometres non-arm lower corrective displacement and actual sampled
lower skin float32 delta 59.6 nm. That is an explicit HOLD, not a
correction-field edit. Foot corrective delta is exact zero and lower
rig weights contain no arm influence.

An actual old/new 3-pair still entry uses the exact previous CPU common
camera and authored clock at 0, 150 and 240. No audio.

```sh
PYTHONPATH=OFFICIAL_GNM_SOURCE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/render_authored_rest_arm_probe.py VERIFIED_OLD_RUNTIME OFFICIAL_GNM_WEIGHTS VERIFIED_004 --out-dir PRIVATE_EMPTY_DIRECTORY --threads 2
```

`tests/diagnose_authored_rest_arm_probe.py` verifies actual body
self-crossings, existing collision/layer gates, and fixed-sleeve material
longitudinal graph paths and projected cuff width. The final executed
skin and garment result is recorded separately when these computations
finish. The local CPU render is diagnostic only, not a production
acceptance criterion.

Primary biomechanics context: Collins, Adamczyk, Kuo (2009), DOI
10.1098/rspb.2009.0664, author-hosted full paper
https://www.andrew.cmu.edu/user/shc17/Arm_Swinging/Collins_2009_PRSB.pdf
(read 2026-12-25 JST). Their ten-person experiment and dynamic modeling
support the importance of normal arm swing to whole-body mechanics; a
fixed quiet reference cannot establish this. No copyrighted study
figure or measured subject data copied.

No raw official asset or motion data, no new package, no paid service.
