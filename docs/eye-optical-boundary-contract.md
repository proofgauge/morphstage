# Shared optional ocular boundary — independent research HOLD

25 December 2026 JST. Parent is exact final ocular candidate
`8a9c87347dd14fccd3dd29923533bedac2edec94`, not PR18/other runtime branches.
The calibration and motivating matched Blender image are the root study
[`11667453`](https://github.com/proofgauge/morphstage/commit/11667453d054c5ffae8d513d88fd425652d16b06).
Only its continuous pupil/iris boundary is carried forward. The prior
illustrative radial pigment experiment remains rejected; no copied photo,
texture, radial decoration, additional noise, new geometry or altered color
palette is in this candidate.

## Small shared local-pack contract

Optional last chunks in `morphstage.gnm.v1`:
`eyeOpticalDirs`, little-endian f32 [770,3] in ascending official eye-mask
vertex index order, and `eyeOpticalAngles`, f32 [2] pupil/iris boundary in
degrees. Total 9,248 data bytes with existing 4-byte alignment (no
vertex-sized copy in the stored pack, no row-index duplication). Both or
neither; no optical extension is inferred if absent. The existing optional
eyeBindDeltas remains independently selectable and unchanged. No joint
morph, source mesh, vertices, indices, shape/bind delta, material color,
cornea, pose or lighting is modified. Mask order, count, official source
SHA, verified mask concatenation SHA, width/tolerance are in one small
shared JSON specification. The hash commits verification metadata only;
neither masks nor fitted geometry/derived optical arrays are included.

The existing official 37,105-vertex pack's eye/cornea/iris/pupil source
masks are byte-hashed in that fixed order; swapped same-count pupil
vertices are rejected, rather than only checking count or containment.
Python/Studio require the pinned source-weights claim and exact mask
digest, binary values, actual separate rendered eye/cornea coverage,
no ocular indices in skin/teeth/tongue, sparse unit finite direction
vectors and both finite ordered angular thresholds. Full source labels
(including the fixed 0.08 degree smootherstep transition width) must
remain exactly one-hot at **all 770** authored eye vertices. Thresholds
must agree with their global source angular-gap midpoints to 0.0001
degree, allowing local f32 calibration rounding but not arbitrary
user-supplied boundary changes. Each original eye triangle's three
direction vectors have positive pairwise dot products; perspective
interpolation stays in an open hemisphere and cannot collapse to zero.
Partial, malformed, shifted or unsupported optical data fails explicitly
rather than substituting fallback eyes. The mask digest is a verification
of the official source groups, not cryptographic authentication of every
runtime mesh or calibrated coordinate; use the hash-pinned verified
official exporter and exact full source license. The feature requires
WebCrypto SHA-256 on the local Studio origin (localhost/secure context);
legacy packs do not invoke that verification.

The centered spherical fit and common circular caps reproduce the
root research, not a physical model of dilation, refraction, ancestry
or irregular crypt anatomy. Actual source f32 thresholds 13.736858° and
22.330833°; each eye's pupil/ring/sclera separation retained. Raw angle
ranges from the two eyes were respectively:
pupil max 11.7551°/11.7419°, ring min 15.7361°/15.7186°, ring max
22.0020°/21.9770°, sclera min 22.6852°/22.6596°. The width fits well
within both global gaps. The independently normalized midpoint differs
from the stored threshold by only 0.00000575° / 0.00000263°.

## Same weighting, unchanged existing material endpoints

Both renderers normalize interpolated rest-local optical direction
coordinates. Use two f32 cosine pairs (angle ±0.08°) and identical
clamped quintic smootherstep. Weights are sclera=(1-p)(1-i),
iris=(1-p)i, pupil=p. No shader data derived from posed positions.
The optional Blender eye material mixes the three existing Principled
BSDF closures with those weights, retaining their original material slots
and exact endpoint inputs (including existing sclera subsurface). Studio
uses one MeshStandardMaterial with the corresponding nested **linear**
color and roughness blending (source sclera #f4f1ea/.18,
authored iris color/.22, pupil #050505/.28), only in the
photoreal look with a validated extension. Studio's base BRDF differs
from Blender's existing shader and its transition interpolates color/
roughness parameters rather than three full BSDF closures. It is numeric
boundary/endpoint agreement, not a proof of optical reflectance identity.
The full per-vertex optical attribute is expanded only when creating the
eye mesh (445,260 CPU bytes/attribute for the existing global-indexed
layout), never computed per animation frame. Other looks, legacy
packs without the extension, and legacy packs with no pupil mask take the
unchanged original material-group path; no pupil is fabricated.

## Local validation, bounded scope

- A locally regenerated original eye-bind pack was read and calibrated
  without re-running GNM. Only the two computed chunks were appended
  locally (+9,248 bytes), all original chunk descriptors/body prefix,
  parts, rig, GLB and full LICENSE retained. Both local pack copies pass
  the normal structural/hash-copy checker including the optional
  numerical verification. Fresh formal `--eye-optical-boundary` official
  exporter execution was not duplicated in this task.
- Python 17 targeted checker/eye/optional tests, then all 3 new real-pack
  tests again after the strict midpoint check: pass. Studio 14 targeted
  eye/load/shader tests, followed by new boundary/material tests 3/3 and
  full typecheck: pass. Standard shader source hooks are inspected with
  actual Three ShaderLib and synthetic weight/material controls; they
  are not a live GPU compilation or visual comparison.
- Actual locally loaded Node Studio parser versus Python: four identical
  f32 hashes (sparse directions, two angles, corresponding cosine
  bounds, all 770 vertex region weights). Seven malformed cases rejected:
  NaN vector, excessive vector, out-of-range angle, shifted midpoint,
  partial extension, missing required pupil, same-count forged pupil.
  The original optional eye-bind pack without optical data still loads;
  genuine older pupil-less pack also retains no optical or pupil data
  and no material group for pupils.
- Independent legacy Python reading before/after this code used the
  same genuine pupil-less pack: position, eye triangle, and face-label
  hashes byte-identical, pupil faces 0. The existing local Blender
  detector used a genuine eye-only view: every original eye coordinate/
  face index remained byte-identical, actual native point optical
  attribute matched the expanded directions, both float32 MapRange
  bounds/SMOOTHERSTEP readback matched, and all three original material
  endpoints remained identical (including linear authored color,
  roughness, metallic and subsurface values). No actual render was
  repeated for this research runtime and no surrounding body was drawn.

Prepare a formal local pack with the existing authenticated official
source and full LICENSE; this explicit flag is experimental:

```sh
PYTHONPATH=/private/pinned/GNM python tools/export_gnm.py \
  --weights /private/verified/gnm_body.npz \
  --license-file /private/pinned/GNM/LICENSE \
  --eye-pivots --eye-optical-boundary
python tools/check_gnm_pack.py
python -m pytest tests/test_eye_optical_contract.py tests/test_eye_pivots.py tests/test_check_gnm_pack.py -q
cd packages/studio && npm test -- tests/eye-optical-boundary.test.ts
```

Optional local diagnostic scripts `tools/check_eye_optical_studio.mjs`
(reads only four allowed local pack files and hash expectations on stdin)
and `tools/check_eye_optical_blender.py` (actual bpy attribute and shader
readback, no pixel rendering) are included. All generated runtime packs
remain excluded from this research branch.

**HOLD.** Remaining worst limitations: (1) no live Studio shader render
or independent matched image judgement for this exact runtime; optical
material is still an idealized solid iris without accepted measured
microstructure; (2) Blender vs Studio full transition BRDF is not
identical, and arbitrary eye poses/eyelid/expressions remain unverified;
(3) fresh formal combined exporter and complete CI/review are outstanding.
No PR23/24/main change, new dependency, paid computation, raw asset,
or unsupported visual score.
