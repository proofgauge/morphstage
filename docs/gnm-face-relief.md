# GNM face relief isolation

**Separate exporter correction, not a source-model replacement.** The
actual source is GNM Body 4.0, official revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, official NPZ SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
[Official model documentation](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781/docs/body)
distinguishes skeletal scales, body residual identity and localized
head/face identity/expressions. No original model file is committed or
changed.

## Root cause

The matched actual athletic close-up at time 0 (idle, 58mm portrait
camera, head center, yaw 15°) appears to have opaque skin-colored eyes
and exaggerated cheek/brow relief. The actual blink weight at time 0
is zero. The real GNM pack has disjoint 770 eye-interior vertices
(1,488 triangles), 772 exterior vertices (1,536 triangles) and 290 iris
vertices (528 all-iris triangles); eyelids are part of the actual skin.
A perspective depth calculation with the corneal shell omitted **only
for geometric visibility diagnosis** finds all 332 projected iris pixels
occluded by skin in the athletic morph. In the GNM mean, both eyes are
visible without the corneal shell. Ablating muscle alone restores
both; ablating age, gender, height, weight, limb size and other single
controls does not. Isolating the muscle control reproduces the blockage.

At export, `landmark_relief` adds procedural normal-direction displacements
to actual GNM PCA identity shapes. The old body muscle channel includes
the facial expression region; the old landmark channel includes forehead,
brow, zygomatic and mandibular regions. Applying global muscle to facial
skin adds up to 10.5 mm over the actual source delta (raw orbital-region
muscle PCA max 2.70 mm; old exported orbital delta max 11.52 mm). This
artificial protrusion almost covers both eyes. It is not an eyelid
geometry supplied by GNM and not an expression or material issue alone.

## Minimal change

Preserve the existing full anatomy visualization maps, all true official
GNM identity, skeleton, expression, rig, source vertex groups and
original proportional shape path. Separate only the inputs to the
procedural **body** relief for muscle, weight and age: trunk and limb
landmarks/muscles, original trunk/hip/thigh fat field. The actual source
head identity PCA controls are untouched, including real changes that
body identity may introduce. Do not remove or replace the eye, iris, face,
teeth or tongue geometry. No runtime API, manifest layout, native source,
workflow or dependency is added. Existing Blender and Studio both use
the same regenerated pack.

## Actual read-only reconstruction before regeneration

Using exact official local model data and the current exported pack, the
old `weight`, `muscle` and `age` morph deltas were reconstructed byte for
byte. Restricting procedural relief changes only 5,507 candidate skin
sources, all inside the official head group (1.420–1.661 m bind Y).
Actual non-head/body, eye interiors/exteriors and other non-skin vertices
remain exactly unchanged. Individual column changes: muscle 4,332
vertices, weight 2,761, age 5,507; max synthetic removal respectively
10.50, 7.20 and 4.14 mm.

A fixed camera based on the original actor, with the same authored morphs
and same idle pose, yields the following actual geometric eye opening
counts when the exterior shell is ignored:

| Actual actor / condition | Old visible sclera / iris px | Body-relief-scope candidate |
|---|---:|---:|
| Athletic actual | 0 / 0 | 339 / 268 |
| High muscle | 0 / 0 | 338 / 269 |
| Higher weight | 0 / 0 | 347 / 268 |
| Higher age | 0 / 0 | 296 / 261 |
| Moderate explicit facial controls | 0 / 0 | 359 / 288 |
| Neutral shape | 289 / 311 | 289 / 311 |

Both left and right eye apertures must pass the source projection test;
a single total is not sufficient. The exact candidate source was executed
read-only against the verified official model: reconstructed neutral
basis, normals and **all** anatomy arrays byte-identical to the current
pack, exactly the same three old morph deltas reconstructed, all changes
inside skin/head. Seven actor conditions × three yaw views (0°, ±15°)
passed the actual prospective-pack aperture gate in a direct in-memory
harness. For the matched old-camera athletic case the left/right visible
iris fractions are approximately 0.79–0.82; reported higher muscle,
weight and age across these three views stay at or above 0.76. The parent then regenerated the candidate and the unchanged current-main
exporter separately with the same environment/thread settings and exact
verified source/weight/license. Fresh baseline vs candidate body chunk
descriptors are byte equal; the only differing body.bin chunks are
morph_weight, morph_muscle and morph_age. parts.bin, rig.json and license
bytes are identical. Fresh baseline compared to the older earlier official
export has three 3.72529e-9 float32 X-component differences in
morph_face_depth, also present in the candidate versus that older run;
this is not a difference between the matched fresh baseline and candidate.
Official export/license/hash/structural preflight passed. Formal targeted
pytest for this branch passed 2/2. Full release CI and visual rendering
remain independent acceptance stages. This geometric diagnostic is **not an
eye rendering**. Actual outer eye shader is still opaque in Blender and
the interior uses one iris color on all sclera triangles in both Studio
and Blender. Also existing peak blink was observed *increasing* aperture
rather than closing it. Those are distinct problems: this correction
does not modify eye materials, pupils or actual expression PCA sign.
Do not present this as a finished face or a visual quality pass.

## Regeneration and independent QA

Use an isolated checkout; the existing exporter regenerates assets and
copies them into its Studio public directory. Use exact existing verified
local source/weight/license, do not upload the raw NPZ or alter CI.
For example:

```bash
PYTHONPATH=/path/to/verified/gnm/source python tools/export_gnm.py \
  --weights /path/to/verified/gnm_body.npz \
  --license-file /path/to/verified/gnm/source/LICENSE
python tools/check_gnm_pack.py
python -m pytest tests/test_face_relief.py -q
```

Compare correct pack to verified previous pack: fixed counts, chunk names,
offsets, dtypes, shapes, body/face source masks, rig, license and part
buffers unchanged. Only three body.bin morph chunk payloads may differ;
their changes must be only inside authorized anatomical skin/head regions.
Full GNM GLB morph payload and Studio copy reflect the same updated
deltas. Keep all existing regressions. Actual front/oblique portrait
render with exact same source/camera/light/morphs and no other effect
changes is required before assessing appearance. Current opaque cornea
may show as a pale shell; test eye optics separately, do not erase the
actual eye geometry or artificially paint over the eyelid.
