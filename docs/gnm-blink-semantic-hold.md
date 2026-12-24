# Official semantic blink calibration: diagnostic HOLD after head restoration

Independent follow-up to the earlier failed two-PC blink. No production
corrective, asset, renderer, motion, animation or main changes here.

The pinned official google/GNM checkout includes its own local V3
ExpressionSampler decoder at `gnm/shape/data/semantic_sampler/expression_decoder_model.npz`
(SHA256 `c49f8c409bb179ead7765aaea1606eaf3b7d2220064f8bdfe3db4a1b833eec4a`).
No external data or new model download is required. The official
HEAD README states the V3/V4 383-component expression basis is unchanged;
the BODY README explicitly documents the shared expression order and
transferability (not identity coefficients). References are the fixed
official source:
https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_HEAD.md
and https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md.
The source uses `left_eye_region_000..099` and mirrored right-eye
components. Neither PC index is a named “blink”. The old arbitrary
+2.6 coefficient in mode001 opens the eyes.

The official body eye_sockets subset has 608 vertices and 1132 skin
triangles with **two closed 40-vertex boundary rings**, one on each eye
(each ring's two paths have 20/22 vertices, shared canthi). Full skin
is closed; the subregion's actual boundary, not a guessed full-skin
hole, permits a reproducible inner socket-boundary gap proxy, not a direct measurement of exposed eyelid contact. Canthus pairs in the fixed
topology are 19899/20390 and 26555/27041. Athletic idle center aperture
along the source margin was ~8.04/8.10mm before head recovery and
~8.07/8.13mm afterward. These are model geometry measurements, neither
human pathology measurements nor rendered iris measurements.

The diagnostic script runs on the already verified local source and
pack without writing or obtaining anything:
```
PYTHONPATH=/path/to/pinned/GNM python tools/diagnose_gnm_blink_semantic.py \
  --weights /path/to/verified/gnm_body.npz \
  --decoder /path/to/pinned/GNM/gnm/shape/data/semantic_sampler/expression_decoder_model.npz \
  --asset-dir /path/to/regenerated/assets/gnm
```
It uses fixed seed 63019, 96 genuine WINK_LEFT and WINK_RIGHT expression
samples; extracts each corresponding 100-component eye region only,
tests independently paired and symmetrized samples and a median, and
rejects parameters outside official typical ±3. The 12 nearest
source socket-boundary closure candidates are evaluated using exact source
skin mesh and the fixed 15° camera depth aperture, excluding the
corneal shader only for diagnostics. This is a semantic prior, not
evidence that a voluntary wink is a spontaneous blink.

## Actual tests and rejection

On the previous head pack candidate 103 exposed zero iris/sclera
pixels, but two edges exceeded 2× and one fell below .25×, twelve
areas exceeded 3× and one fell below .15×. After restoration of
official head from the hard coordinate-box warps (parent 282b0f1),
11 of 12 samples exposed zero iris and sclera pixels at 15°.
Candidate 104 (symmetrized sample pair index 8) exposed zero
at all -15/0/+15° views, no over-2× edge or out-of-bound area, yet
two inner-canthal edges compressed below .25× (min .218; ~0.11mm
remaining length from ~0.505mm). **This is not a PASS.**

A bounded regularized fit of that semantic coefficient vector to the
actual margin and edge lengths on the athletic actor reduced the minimum
ratio .218→.247, still one failing edge; it introduced one sclera pixel
in -15° view and retained no out-of-bound area. A subsequent joint fit
on 8 actual actors and four weights (0.25/0.5/0.75/1) remained
unacceptable: intermediate closure compresses/overstretches mesh in
several actor cases, and the moderate combined `face65` slider state
already has pathological baseline triangles. Its peak edge ratio
reached 4.007 and area ratio 32.96 under the prior; constrained
least-squares over official coefficients reduced area ratio to ~32.06,
still failing. No threshold was changed and no candidate was adopted.

The original face slider identity coefficients reach 9–12, beyond the
official typical ±3, unlike the fixed neutral .5 state. Separate
per-slider calibration is required before a single shared blink delta
can be validated across actor controls. The numerical evidence cannot
claim future eyelid visual quality, full geometric contact or motion
continuity.

## Anatomy and time gates

Primary human physiological observations: Doane 1980, PMID 7369314
https://pubmed.ncbi.nlm.nih.gov/7369314/ found spontaneous closure
primarily upper-lid descent, lower lid largely nasal-horizontal;
Sforza et al. 2008, PMID 18565090
https://pubmed.ncbi.nlm.nih.gov/18565090/ reported closing faster than
opening and variation by age/sex; Wambier et al. 2014, PMID 24481511
https://pubmed.ncbi.nlm.nih.gov/24481511/ measured an important horizontal
component. These inform direction and a future timing model, not
universal fixed human values. Adult palpebral aperture measurements
also differ across populations and gaze: PMIDs 18349663, 17041316,
36869978. Preserve individual source identity rather than enforcing one
eye slit size.

A subsequent actual ray/triangle check explains why the ring is only a proxy:
all 40 points per eye in the source socket ring are already inside the actual
posed cornea shell by about .88–1.86mm when open. Semantic prior 104
in mid-close (.5) deepens radial overlap by up to .926mm; 11/14 ring points
move at least .2mm further within the respective shells. The absolute gap
is not exposed eyelid contact because the official inner socket is intentionally
embedded. It remains a relative warning, not a claim of clinical penetration.
Do not use zero iris pixels or this inner ring alone as proof of physically
correct lid wrapping. Measure the visible outer skin/cornea contour separately.

Before adoption, verify actual upper/lower lid paths at fixed canthi,
skin/globe separation with the authentic cornea (no moving globe or
fake opacity), strict edge/area ratios at peak AND intermediate closure,
full close/reopen monotonicity and stable t0, distinct blink vs sustained
sleep, shape variants and gaze, actual multi-view 24fps visual sequence,
both runtime conventions and unchanged non-eye data. Natural eyelid
contact may involve small geometric margin overlap, but that does not
authorize weakening the existing acceptance gate.
