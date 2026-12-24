# Actual ocular-pivot pack: why a linear WINK replacement cannot pass (HOLD)

This source-only diagnostic is based on main
`6dbea3ac5936777a7155c223e513bf612f831d08` (new CLI exports select verified
ocular pivots). It compares the **current baked blink** and one unamplified
previously studied official bilateral WINK sample. No renderer, export,
shape, normal, eye rotation policy, runtime, or time curve is changed.
The experiment is a rejection/causal isolation, not a blink implementation.

## Exact source and methods

Official [GNM Body 4.0](https://huggingface.co/google/gnm-v4), source revision
[69a73d4](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781),
weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353` and
bundled semantic decoder
`c49f8c409bb179ead7765aaea1606eaf3b7d2220064f8bdfe3db4a1b833eec4a`.
Use existing verified local files only, no downloads or new packages.
Actual accepted eye-pivot pack `body.bin`, 20,186,304 B, SHA-256
`5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7`.
Main runtime `gnm_io.py`, `motion.py`, `lbs.py`, `export_gnm.py`,
`test_face_relief.py` and athletic preset local Git blob hashes were checked
against the exact main revision. Python 3.12.16, one BLAS thread.

The earlier raw WINK fit, shell, self-contact and margin projects were
nonproduction and made on a previous pack/fixed pose. Rather than treat one
old partial result as current production quality, load the actual verified
new body pack and use the same actor-specific eye bind as production in
**both FK and inverse-bind LBS**. Actual fixed eye angles are explicitly
set after pose evaluation, before solve_pose; printed local eulers confirm
both neutral gaze and +5° yaw/+3° flex. There is no eyeball rotation during a
tested blink. No source file/asset data is copied into this repository.

Active support is the actual nonzero region of the 200 official eye
expression basis rows. The old baked blink is required to lie within that
same region (3,466 nonzero baked vertices; zero outside). 3,652 source skin/head vertices, 7,580 affected real skin
faces, 11,512 source edges. Every other source position, including the
ocular shell/interior, teeth, tongue and unaffected face/body, is
bit-identical in posed arrays. Use the same actor, rest shape, pose, actual
cornea, source weights, camera and openness reference for both alternatives.

1. Old `blink` in `body.bin` uses the current exporter positive
   `left_eye_region_001` and `right_eye_region_001` coefficients 2.6.
   Compare the actual baked path, not a reconstructed substitute.
2. Official semantic sample 138 from prior research: same reproducible
   WINK_LEFT/WINK_RIGHT samples (96 each, seed 63019), average of sample 42
   on the two eye basis blocks, unit amplitude. Actual PC001 coefficient
   -2.3926706314; largest coefficient 2.8448653221, below the usual
   magnitude 3 guidance. No amplified coefficient or additional eye
   movement.

At phases .25/.5/.75/1, measure existing edge .25–2 and area .15–3
ratios; actual posed float32 geometry; inspect true corneal triangle rays
relative to existing source embedding. The radial check includes all
movable official eye_socket vertices plus fixed open exterior orbital
skin near the front of each real globe. This includes internal tissue;
counts are **relative geometry deficits**, not estimates of anatomical
tissue thickness. Report >.2mm deficit counts and the max, without
changing the prior solver's stricter relative constraint. Report sampled
strict nonadjacent skin triangle intersections with at least one affected
face, as in the prior strict triangle predicate; the new chunked complete
AABB search rejects no possible pair besides disjoint closed AABBs and
intentional shared vertex/edge exemptions. This does not check coplanar,
tangent, contained-surface or continuous swept collision.

At frontal 1536 equivalent perspective raster, count real corneal
surface visible in front of actual skin, separately left/right. At peak,
repeat ±15° and measure actual iris/sclera at the existing 768 reference
raster. No opacity adjustment or concealment; actual posed geometry only.
For central 30–70% of each original exposed cornea width, where there is
a single visible run in both original and current column, measure median
upper descent and lower rise in projected pixels. Fully covered columns
have no detectable margins and are not substituted by fabricated lid
points. The result is observable silhouette displacement, not a clinical
three-dimensional tissue landmark trajectory.

### Why changing timing, or merely inspecting peak, cannot remedy it

For any linear scalar blink endpoint, posed edge vector is
approximately (float32 rounding only) `e(w) = e0 + w*(e1-e0)`.
Its minimum squared length is attained at
`w* = clamp(-dot(e0,de)/dot(de,de),0,1)`. Compute the minimum exactly in
float64 for every affected edge, and evaluate the worst witness again
with actual float32 FK at that phase. This is a geometric property of
the fixed-pose scalar line; **any continuous scalar schedule reaching
the same endpoint must pass through these phases**. No changes to
timing, FPS or the number of sampled keys can remove that failure.
It may evade a test checking only peak or sparse frame samples.

## Measured evidence

Two fixtures: athletic actual preset, fixed gaze 0/0; tall same preset
height/limb_length 1, fixed actual +5/+3 gaze. Both have 0 strict
local skin pairs initially; remaining results do not claim general
multi-actor or gaze independence. Profile and gaze are not separately
varied in the second fixture. Three-view closure checks are sampled
visibility, not rendered art or continuous surface contact.

| Actor, method | Initial frontal cornea L/R pixels | Peak frontal cornea L/R | Peak actual iris L/R & sclera (768) | Strict *new* skin pairs at peak |
|---|---:|---:|---:|---:|
| athletic, baked | 1069/1087 | 1596/1616 | 165/166 & 465 | 0 |
| athletic, semantic 138 | 1069/1087 | 0/0 | 0/0 & 0 | **366** |
| tall gaze, baked | 1009/1019 | 1500/1523 | 147/143 & 458 | 0 |
| tall gaze, semantic 138 | 1009/1019 | 0/0 | 0/0 & 0 | **366** |

Both unscaled semantic cases also have zero sampled cornea at ±15°
(1536), whereas the baked blink increases exposure at all three views.
Different visibility from the previous older-pose diagnostic at other
resolutions is not proof of improvement in a matched experiment.

| Fixture/method | Continuous min ratio | Phase of worst | Actual float32 witness | Edges failing anywhere | Interior-only fails that peak misses |
|---|---:|---:|---:|---:|---:|
| athletic baked | .162062 | .395143 | .162055 | 8 | **8** |
| tall gaze baked | .162069 | .395061 | .162050 | 8 | **8** |
| athletic semantic | .077896 | .605349 | .077907 | 6 | **4** |
| tall gaze semantic | .077893 | .605348 | .077904 | 6 | **4** |

Baked worst athletic edge .574551mm -> .093113mm; all 8 failures on
outer-only edges. Semantic worst .405668mm -> .031600mm; failing edges
2 outer-only and 4 socket-touch. This is **not** repaired by the
physiologically more plausible closing direction. In each semantic
fixture, midpoint .5 has 2 edges below .25 and 2 area ratios below .15;
peak still has 2 short edges, 1 overly long edge, 1 collapsed-area
violation. Peak strict crossing is 366 despite zero visible real eye
elements, and midpoint strict crossing is 0. Direction alone cannot be
the acceptance criterion.

Actual observed geometric closure motion at 1536 frontal, median upper
downward/lower upward pixel shifts among still visible central columns:

| Actor/method | .25 L/R shifts | .5 L/R shifts | .75 L/R shifts |
|---|---|---|---|
| athletic baked | (-5,1)/(-5,1) | (-9,1)/(-9,1) | (-9,2)/(-9,2) |
| athletic semantic | (5,2)/(5,2) | (11,3)/(11,3) | (16,4)/(16,4) |
| tall gaze baked | (-4,1)/(-5,0) | (-8,1)/(-8,1) | (-9,2)/(-9,2) |
| tall gaze semantic | (5,1)/(5,1) | (10,3)/(10,3) | (16,4)/(15,4) |

Thus the current baked positive-PC1 movement is directly inverted:
upper lid raises as closure increases and peak aperture increases about
49% in both fixtures. The official semantic prior moves upper lid down
much more than the lower lid rises, and bilateral normalized frontal
coverage is close: athletic .5 remaining 0.394761/0.401104, tall .5
0.404361/0.407262. But a plausible silhouette motion **cannot** supersede
the strict contact gates. At semantic .5 the relative new actual exterior
cornea deficits >.2mm occur at athletic 2/2 and tall gaze 5/1 vertices;
overall inspected deficits max 1.186mm (athletic) and 1.258mm (tall).
Past the peak, internal tissue still demonstrates relative penetration even
when the exterior reported severe deficit count is zero. Neither case has
an accepted radial/contact/shape path.

## Actual human data and future geometry/time separation

Primary references read 2026-12-25 JST; no copyrighted video or images
copied.

- [Doane, 1980, hidden high-speed recording of unforced human blinks](https://pubmed.ncbi.nlm.nih.gov/7369314/):
  upper lid descends, generally with peak speed 17–20 cm/s; lower lid
  has an important nasal horizontal motion. In ordinary unforced blinks,
  appreciable upward globe rotation was not observed. This supports
  checking upper-down/lower-up direction, not hiding an incomplete lid
  behind a gaze change. Real tissue dynamics include depth and horizontal
  displacement not fully measured by this frontal raster.
- [Two-dimensional video analysis of upper eyelid motion during
  spontaneous blinking, 2014](https://pubmed.ncbi.nlm.nih.gov/24481511/):
  simultaneous search-coil and high-speed video in 21 healthy adults
  confirmed two-dimensional lid movement; horizontal amplitude about 40%
  of vertical descent in that measurement. The direct primary article
  supports material correspondence in both directions, not one vertical
  strip pushed down or a universal imposed ratio.
- [Stava et al., 1994, bilateral search-coil measurement](https://pubmed.ncbi.nlm.nih.gov/7928197/):
  spontaneous blink timing is tightly linked, while amplitudes/peak
  velocities can differ. Identical expressive coefficients are not proof
  of biological bilateral symmetry, nor should subject asymmetry be
  erased to manufacture symmetry. Test temporal conjugacy and actual
  normalized motion on each side separately.
- [Nakamura et al., 2008, 1kHz spontaneous blink measurement](https://pubmed.ncbi.nlm.nih.gov/19157026/):
  11 male volunteers, 39 complete and 70 incomplete blinks; closing and
  reopening durations averaged about 100 and 220ms (both types).
  [Videonystagmography study, 2007](https://pubmed.ncbi.nlm.nih.gov/17598124/):
  independent eight-volunteer measurement reported about 100ms down and
  210ms up for spontaneous blinks. The current runtime `blink_amount`
  instead makes closing/reopening time-symmetric on the scalar ease curve
  (90ms/90ms, no deliberate closed dwell). These are examples of spontaneous
  timing, not a fixed prescription across age or type. A future validated
  closure curve should separate geometry path from time mapping.
- [Kwon et al., 2013, high-speed voluntary closure](https://pmc.ncbi.nlm.nih.gov/articles/PMC4043155/):
  all 25 volunteers achieved zero aperture briefly, with asymmetric opening
  stages. Voluntary closure and sustained sleeping closure are not
  interchangeable with spontaneous blinking (the full article's figures
  were referenced in the text but image fetch was blocked; no visual
  inspection of those figures is asserted here).
  [Godfrey et al., 2019, spontaneous 240 fps video](https://pubmed.ncbi.nlm.nih.gov/30893187/):
  actual incomplete blink proportions varied widely in a ten-subject
  sample, mean ~50%. Therefore not all natural blinks must be full; a
  requested full closure must nevertheless be capable of safe complete
  coverage, and partial blinks must follow the same safe physical path.

## Reproduction and disposition

```sh
PYTHONPATH=/approved/local/GNM OPENBLAS_NUM_THREADS=1 \
OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
python tools/diagnose_blink_linear_failure.py \
  --weights /approved/local/gnm_body.npz \
  --decoder /approved/local/GNM/gnm/shape/data/semantic_sampler/expression_decoder_model.npz \
  --asset-dir /approved/local/verified-eye-pivot-pack \
  --actor athletic --gaze 0 0
# Repeat with --actor tall --gaze 5 3
```

Fixed pose, exact same actor eye binds for both layouts. No image output,
runtime writes, pack rewrite, new dependency or network. Earlier limited
curved contact paths and margin correction remain independent research:
they must be re-evaluated against the actor-matched eye bind, more
geometries and gaze, in the presence of actual exterior upper/lower
material trajectories. Any future correction must keep the true
eye/interior/cornea and official nonocular source unchanged, avoid new
radial penetration and nonadjacent strict skin contact throughout,
preserve local edge/area and both-sided anatomy, enforce closure in
actual geometry at multiple angles/resolutions, inspect matched
rendered portraits and motion, and demonstrate real Python/Studio
parity. A single endpoint, coefficient sign, amplified WINK, timing
change, or hidden cornea is not an accepted blink.

**HOLD** on both direct baked and raw semantic replacement. The present
diagnostic explains why a seemingly right endpoint or better bilateral
appearance still fails, not how to bypass the gate.
