# Sampled shape-fit preflight (optional, offline)

A failed shape fit can be a body self-intersection before any clothes, wind or
collision solver run. Do not infer arbitrary slider limits or automatically
shrink a user’s body. This preflight checks the actual GNM body skin at bind
rest and explicitly sampled animation times. It does not edit the requested
scene, the asset pack, rig, morph values, garment, animation or renderer.
It is independent of the rejected semantic mass correction.

Use the existing local GNM pack; this tool does not download or render anything.
Run from the repository root:

```sh
python tools/check_shape_fit.py presets/studio_turntable.json
python tools/check_shape_fit.py my_scene.json --time 0 --time .36 --time .72
python tools/check_shape_fit.py my_scene.json --samples 12 --asset-dir /path/to/gnm
```

Output is one JSON object. Exit 0 = `no_crossing_found_in_checked_scope`;
exit 2 = `invalid_in_checked_scope`; exit 1 = `preflight_error`.
The report includes cast index/id, exact loaded morph values, phase, seconds,
left/right checked-region pair count and up to three sorted face-ID examples
per region/time. Bind rest is a distinct observation even if the animated
body has no crossings. The status applies to the complete report. On a
detected crossing, show the actor, phase/time and affected region to the
caller so they can inspect the shape or select another requested combination.
Do not rewrite the original values. A preflight error must not be treated
as a clean observation.

By default the first/last and evenly spaced actual render frame timestamps
are included (five samples, or fewer if the clip contains fewer frames).
Set an explicit number 1–120 or repeat `--time` for exact timestamps inside
the scene duration. These are discrete samples, not swept-volume detection;
a clean report is not proof that an animation is clear between samples.

Library callers can use:

```python
from lib.gnm_io import load_gnm_asset
from lib.shape_fit import analyze_scene_shape

report = analyze_scene_shape(scene_doc, load_gnm_asset(), times=[0., .36])
```

The report uses the same morph coefficient, joint binding, pose, correctives
and linear blend skinning as `evaluate_character` before rigid actor
orientation/plant/placement. It does not touch stateful wind/plant caches.
Legacy fixed-bind packs are explicitly labelled, and findings apply to that
pack alone. The weight hash is manifest-declared provenance, not a new
verification of asset origin. A legacy asset can show intersections a
morph-aware pack avoids. The renderer currently does not apply
`animation.morph_keys` to GNM shapes; the preflight explicitly warns if
they are present. Unsupported/missing local BVH source is also warned when
fallback motion is evaluated. Nonfinite/out-of-range known morph values,
including partial cast overrides, are input errors, not clamped.

## Checked scope and limitations

Face ids are zero-based triangle rows in `asset["parts"]["skin"]`.
Selections use fixed neutral skin weights and the neutral side of the body,
not arbitrary position-dependent source cuts:

- left/right same-side arm+elbow dominant (mean face weight ≥0.5) against core
  hips/spine1–3 dominant (≥0.5), same-side limb weight <0.15;
- pure upper-arm mean face weight ≥0.99 against mixed shoulder faces with
  upper-arm weight >0.15 and <0.99 and shoulder weight >0.25.

Both triangle edge-to-interior crossing directions are tested; shared
vertices, coplanar/edge/vertex tangencies, degeneracy and full enclosed
surfaces without an intersection are outside this strict witness. AABB
buckets preserve complete candidate coverage, including oversized triangle
fallback; canonical pair ids prevent double counting. No new collision
response, shape fitting, anatomy or clinical analysis is implied.
No continuous motion, whole-body geometry, hands/face, skin–clothing or
interactor contact, support, hair, audio jaw movement or artistic quality
certification. A valid scene file can still have an invalid checked shape;
a no-crossing result is not a global validity guarantee.

## Actual official test observations (joint-aware candidate fd3324)

Official GNM Body 4.0 fresh pack created from verified published weights
SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
source revision `69a73d4e70c0daacdb2af9e71cc8e52260868781`. Same loaded
base controls, rest, walk .36 and pray_orans .36 (no reshaping):

| Shape | Rest L torso/shoulder | Rest R | Walk L | Walk R | Orans L/R |
|---|---:|---:|---:|---:|---:|
| Neutral/default/athletic/tall-feminine | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 each |
| Short-heavy | 53/20 | 43/28 | 57/19 | 51/17 | 0/0 each |
| Broad-muscular | 0/0 | 17/0 | 0/0 | 39/2 | 0/0 each |
| Heavy weight only / low weight high belly | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 each |

These selected observations argue against blanket caps on either slider
and reveal some interacting combinations in this model. They do not
establish the valid parameter volume. Previous joint-aware sport short-heavy
strict garment clearance still had 14 deficits and 4 inside boundary
samples. A failed regional mass-relief experiment (separate diagnostic)
introduced 137 new rest face pair crossings and 2 face-normal reversals;
it was rejected. This preflight does not implement that correction.

The exact candidate module was executed in a read-only local source overlay
with the official pack: synthetic reverse/order/bucket/oversized and
brute-force oracle, invalid geometry and time bounds, actual mixed cast,
rest-vs-raised distinction, invalid cast no-clamp and exact byte-equal body
FK/LBS capture from the renderer. The CLI was directly exercised on valid,
detected-invalid and malformed-input scenes. The original scene and asset
position array remained unchanged. Formal branch CI and production
integration are separate gates; no actual cloth or new human motion quality
is claimed.
