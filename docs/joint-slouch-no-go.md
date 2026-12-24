# Whole-rig slouch endpoint alignment: rejected experiment

**NO-GO. Do not merge, export new production packs, enable it in Studio, or
claim a clinically valid posture range.** This branch preserves a small source
candidate and its failure, not a shipped improvement. The current official
joint morph candidate was itself not globally accepted. The eye-only leaf
joint alignment is independent and must never apply this endpoint a second
time to a whole-joint pack.

## Hypothesis and exact material semantics

The existing GNM exporter uses an authored upper-body full endpoint: rotate
points with neutral y > 1.05 m around (0, 1.05, 0) about X by 0.28 rad. The
runtime adds the exported full endpoint difference multiplied by slouch
control. The official GNM identity function returns the neutral bind joints
for this particular procedural control, so the old optional posture joint
chunk is all zero. This leaves mesh/rig positions mismatched, notably eyes.
The candidate reuses precisely the existing float32 mesh endpoint arithmetic
for the neutral official joint endpoint, preserving all other morph weights,
skin/runtime data, local ROM and pose controls. Do not perform a second
partial-angle rotation at runtime. The explicit experimental marker
`jointMorphSlouch: "mesh-full-endpoint-v1"` requires the matching data;
unmarked prior packs and their zero endpoint remain unchanged.

Actual official source GNM Body 4.0 revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, file SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Recomputed official endpoint arrays verified the original mesh slouch bytes
and other 19 joint endpoints exactly. The new endpoint moves 12/64 joints,
max 157.881 mm; seven actual Python/TypeScript joint combinations have
identical float32 bytes. Source assertions compile and two direct Python
contract tests pass. Node extracted validator checks reject absent, unrelated
and unknown marked endpoints. Full export-to-files, full Studio tests,
browser, render and formal CI are **not** acceptance evidence for this
branch. No actual model geometry/weights are published here.

## Why it was rejected

The original conditional mapping itself is discontinuous at neutral
y = 1.05 when z is nonzero. Matching only joints cannot repair it. In the
actual unchanged official morph pack, 6 profiles × 4 slider values were
sampled at time .36; 36 nonzero posed observations and 6 exact zero
comparisons. Same-side arm↔torso, upper arm↔shoulder, and neutral y±25 mm
pivot-band triangles versus the entire skin were compared using the exact
non-adjacent segment-to-triangle strict crossing witness. Tangential and
coplanar contact is not covered. The same source face IDs must not acquire
a new strict crossing. Important failures (counts shown within each region):

- Neutral walk .5 pivot 45→41 but 1 new pair; 1.0 pivot 131→133, 5 new.
- Athletic 1.0 walk pivot 112→114, 7 new.
- Tall feminine 1.0 walk pivot 144→145, 6 new; raised-arm 133→135, 2 new.
- Default .5 walk pivot 24→25, 3 new; 1.0 pivot 108→106 yet 10 new.
- Short heavy .04 walk already has 3 new left arm/torso, 2 new left shoulder
  and 4 new right arm/torso pairs. At .5 and 1.0 further large sets occur.
- Broad muscular .04 walk new 6 right arm/torso pairs, 39→44 total.
  At full 1.0 right 19→50 (43 new), pivot 117→121 (10 new).

Normal neutral/athletic/tall/default .04 idle/walk/raised observations were
clean only in the five checked scopes. This is not permission to restrict
the user slider silently or to adopt the endpoint for selected identities.
The extreme-body baseline already contains intersections; a smaller sum
does not cancel a newly introduced pair. The exact neutral zero case is
byte-identical body and joints across all six profiles. Actual eye sphere
center error improves, e.g. neutral full 159.89→2.138 mm (old eye shape;
not the separately corrected optical pack). Full neutral bind waist
spine_2 segment shortens 5.678 mm; left elbow→hand shortens 5.123 mm.
Those effects cannot be interpreted as validated human biomechanics.

Foot diagnostic: each profile and 0/.04/.5/1, 11 samples per full walk/run
cycle, isolated stance state. The old existing solver's stance-anchor
contract persists: max stance height deviation from 12 mm ≤0.000001759 mm,
max sole anchor drift ≤0.00155 mm, paired maximum swing-height difference
0 mm. Root travel difference ≤0.04115 mm. This is an inherited planted-foot
check, not proof of natural walking or flight. Existing clip local ROM/
rotation tables remain exact in the sampled body and locomotion observations.
The selected legacy body/layer clothing gates passed in both variants on
the completed sport and overcoat cases; the stricter skin crossing evidence
overrules them. The optional Roman toga kneel observation was interrupted after the other
seven completed cases because the independent skin crossing gate had already
rejected the candidate; there is no toga result. Full old test suite and
continuous whole-body anatomy are unverified.

## Reproduction

Use the previously verified morph-aware **unmarked** old pack of the fixed
official source, not a newly exported marked pack. Run the read-only
`python tools/diagnose_joint_slouch.py --mode body`, `--mode foot`,
or `--mode cloth`. The tool constructs its candidate endpoint in memory,
with original bind positions and source IDs. It prints measured rows only;
no files are written. Source-level numeric checks:
`pytest tests/test_joint_slouch_contract.py` and
`npm --prefix packages/studio test -- joint-slouch-contract.test.ts`
(using the project's existing installed dependencies). See
`joint-slouch-no-go-evidence.json` for endpoint, cloth, parity and provenance; see
`joint-slouch-no-go-body.jsonl` and `joint-slouch-no-go-foot.jsonl` for the
full measured body and foot observations. Other
wording in the old branch is not retroactive validation.

A future independent candidate should replace the hard cutoff with a smooth
region-wise thoracic deformation shared by mesh and joint endpoint, e.g.
a C1 smooth transition or a curve-based centerline model. Preserve the
legacy head endpoint if physically justified; independently check strain,
normal reversals, pair sets, eye placement, motion, clothing, full slider
range and multiple identities. A nice render alone cannot overrule a new
intersection. Do not reuse unrelated face/hair/cloth branch source.
