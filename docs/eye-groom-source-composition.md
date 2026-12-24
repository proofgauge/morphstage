# Eye / groom neutral-source composition — independent research HOLD

This research combines exactly ocular input hardening `8a9c873`
(PR23 candidate, itself from `2f0b961`) and native-groom verified
`34852fe` (PR18 candidate). Their common ancestor is `363f564`.
The accepted route/color changes from `930b272` are retained. No main,
PR18 or PR23 reference is changed, and neither candidate is approved
for production by this combination.

## Why source identity and actor transforms are separate

A morph-aware ocular view is a new shallow asset dictionary on every Python
evaluation. The old facial runtime treated that transient view as the source
identity and rebuilt all native regions even with identical authored controls.
The scalp and facial binding algorithms also measured neutral vertices
against the actor's displaced eye landmarks; the tall/athletic profile
would change root admission before skinning.

* Character evaluation now returns the immutable-in-use cached
  `source_asset` as well as the transient `asset` used by FK and inverse-bind
  skinning. `groom_source_asset` verifies the complete shared non-bind object
  identity and the original neutral bind before using it.
* Native scalp and facial runtime cache the actual source object, not the
  transient actor dictionary. A genuinely changed source or density still
  requires replacement. Neutral root construction and actual evaluated
  rest/body deformation remain separate.
* Python `hair_groom._scalp` (cap landmarks), `facial_groom.facial_region_masks`
  and `prepare_facial_binding` (admission and flow), and
  `eyebrow_eye_clearance` / `eyebrow_eye_surface_check` (partitioning neutral
  source left/right) use `neutral_joint_bind`. The collision triangles
  themselves remain the actual actor-posed cornea and oral geometry.
* Studio `hairGroom.buildHairGroom`, `facialPreview.facialPreviewMasks`
  and `bindFacialPreview` use `neutralJointBind`; Humanoid passes the stable
  source to its scalp preview, but retains the actor bind for FK/LBS. Its
  prior memoized facial binding already used the stable source.
* No full-joint pack is allowed with `eyeBindDeltas`. Existing eye-only
  loader and overflow rejection, facial semantic groups, wardrobe colors
  and diagnostics retain their checks. Valid cast shape is established
  before iterating members for color checks (an actual merged test
  exposed the previously reversed order). Explicit JSON import attributes
  allow the existing local Node eye parity probe to read the added group
  specification; Vite and existing Studio tests continue to work.

## Combined pack, local only

The pinned original GNM revision, SHA-256 and full license are unchanged.
The normal verified exporter now accepts BOTH independent optional flags;
the existing facial groups append first, the 480-byte ocular extension
last, with standard four-byte alignment. A formal fresh export must use
the already authorized official source/weights/license, then run the
unmodified structural and runtime checks:

```sh
PYTHONPATH=/private/pinned/GNM python tools/export_gnm.py \
  --weights /private/verified/gnm_body.npz \
  --license-file /private/pinned/GNM/LICENSE \
  --facial-groom-masks --eye-pivots
python tools/check_gnm_pack.py
python tools/check_eye_pivot_gaze.py \
  --legacy /private/current-facial-only --candidate assets/gnm --studio
```

To avoid a duplicate CPU-heavy re-export, the actual experiment joined
two already generated official packs *locally only*, after independently
requiring all 71 common chunk descriptors and bytes, all common manifest
fields, parts.bin, rig.json, GLB and full LICENSE to match byte-for-byte.
The newer face-only pack was the base (older face exports with differing
shape were refused). Copy the sole eyeBindDeltas data from the ocular-only
pack after facial data, padding with three zero bytes and moving just the
eye chunk offset; exactly 483 bytes appended. No other manifest delta.
Both local runtime pack copies passed structural and duplicate checks.
This is evidence for the runtime contract, not a newly executed formal
exporter round trip. No pack, weights or generated assets are committed.

## Observed bounded evidence (2026-12-25 JST)

* Python 43 targeted tests passed: checker, eye, native scalp/face control
  and business sleeve correspondence. Studio 73 targeted tests and
  typecheck passed after the cast-color order fix. Subsequent lightweight
  eye/facial loader and private actual-pack Studio test 11/11 passed after
  the JSON import attribute fix.
* Eight actual official profiles × five gazes passed the existing eye
  pivot comparison (maximum center offset 0.2824 mm, center travel
  0.0556 mm, both pupils moved 11.18–11.30 degrees, nonocular vertices
  and joints byte-identical). Direct Node loader/Python bind hashes
  matched for neutral, athletic-like and tall states.
* The neutral scalp and all three facial regions' root IDs, selected
  triangles, barycentrics and radii matched exactly for actual athletic
  and tall states versus the compatible face-only pack. Counts at the
  sampled density: 54,000 scalp, 114 brow, 903 jaw, 84 moustache.
  The private Studio actual-pack parser and neutral guide comparison
  likewise preserved source rows/indices/positions and facial bindings in
  two morph states; its first attempt reached Vitest's incidental 5 s
  runner limit, and the readback completed under a declared 20 s local
  runner limit. These are not browser performance or visual scores.
* Actual Blender bpy 5.3.1 CPU, athletic walk: t=0 and t=.125 passed the
  unchanged existing scalp local point/radius-gap and arc gates, plus
  facial cornea and oral centerline gates. Every native object's actual
  readback root error <=0.239 micrometres; material colors matched.
  At .125 all four object pointers and original binding objects were
  retained while authored scalp length .035→.040m/color and brow length
  .006→.008m/color changed. Native curve counts stayed fixed.
  The largest scalp arc deviation was about 6.35e-6 from 1.0.
  The measured cumulative wall was 45.1 s for frame 0 and 99.0 s for
  frame .125 during concurrent lab work. The external hard limit of
  170 s expired (exit 124) before the .25 density/absence frame reported.
  No .25 or .375 native object result, no full executed four-frame pass.
  No further large repeat. The source/binding mock orchestration covers
  intended density and removal transitions without claiming actual render.
* The tall case completed the real-pack root-only comparison; tall native
  object lifecycle, arbitrary lengths, continuous interpolation, physical
  finite-radius triangle/curve intersections, clothing/wind interactions,
  and visual QA are not accepted. Existing local scalp nearest-vertex
  normal proxy and corneal/oral centerline tests are narrower than those
  requirements.

Reproduce the actual fixed-clock conditional diagnostic only with the
same compatible local packs and existing bpy (absolute finite budget;
stop on a failing gate):

```sh
timeout 170s python tools/diagnose_eye_groom_source_identity.py \
  --face-pack /private/current-facial-only --profile athletic
python tools/diagnose_eye_groom_source_identity.py \
  --face-pack /private/current-facial-only --profile tall --roots-only
```

**HOLD.** Worst remaining limitations, most serious first: (1) true
continuous strand/radius intersections and full style/motion visualization
not proven; (2) combined CPU budget and actual density/removal lifecycle
not passed; (3) full combined CI not executed; independent fresh two-flag export now reproduced (see below). The branch is source plus evidence only. No renderer production
change, main integration, paid services, raw assets or workflow changes.


### Independent fresh formal export (25 December 2026 JST)
The root ran the actual exporter at the recorded research source with the pinned official Body 4.0 NPZ and exact upstream LICENSE, enabling both `--eye-pivots` and `--facial-groom-masks`. Structural pack verification and duplicate hashes passed. Compared with the earlier private append pack, all 93 chunk descriptors, offsets, and payload bytes are identical, as are the entire body.bin, parts.bin, rig.json, GLB and full LICENSE. The local combined body.bin SHA-256 is `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`. No model data was published. This establishes independent exporter reproducibility only; it does not approve the two-frame lifecycle, remaining density/absence steps, actual interpolated finite-radius curve contact, or full combined CI. HOLD unchanged.


### Independent actual four-time lifecycle on the fresh formal pack
Root re-ran the exact diagnostic with the official freshly generated combined pack and the verified matching facial-only pack, using existing CPU bpy. The process completed `LIFECYCLE_SAMPLED_PASS athletic`, 84.75 s measured by the diagnostic, within the earlier 170 s sample budget under this particular concurrent execution (separate process cap 360 s; no altered geometry gate). At 0/.125 s the same scalp/facial objects and binding identities survived length and color changes: 54,000 scalp, 114 brow, 903 jaw, 84 moustache. At .25 s scalp grew to 60,000, jaw to 1,807, brow remained 114, moustache absent; the expected object replacement/continuity and binding prefix checks passed. At .375 s all four explicit absences removed their native objects. Maximum sampled root error 0.2404 µm; color, actual actor ocular bind, source identity and existing local scalp/cornea/oral checks passed at the sampled times. This is a limited lifecycle success, **not** a 120,000-strand combined rendering/contact pass, natural whole motion, or full combined CI. Separate actual interpolated-curve audit still found radius contacts in selected strands. Keep the experimental groom and composite HOLD until physical and visual gates pass.
