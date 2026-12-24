# Fixed validated blink: one asymmetric event clock (research; HOLD for production)

**Scope:** exact previous athletic fixed-pose, gaze 0°/0°, official WINK138 amplitude 1, early validated ocular-pivot body pack. No live actor, general gaze, current Studio cache, swept contact, exposure integration, or new eye geometry. Source-only research branch based on b33712c8 (lighting option). No edits to runtime or earlier accepted source. Reviewed 2026-12-25 JST.

## What the clock is and where its timing comes from

- Nakamura et al., 2008, [original Japanese paper, Table 2 and Fig. 4](https://www.nichigan.or.jp/Portals/0/JJOS_PDF/112_1059.pdf), [PubMed 19157026](https://pubmed.ncbi.nlm.nih.gov/19157026/). The study sampled 11 male volunteers, dominant eye, at 1 kHz during primary gaze. It recorded 39 complete, 70 incomplete and 12 irregular spontaneous blinks. For complete blinks: 98 ± 18 ms lowering, 219 ± 31 ms raising, 317 ± 35 ms total; speeds 186 ± 53 and 59 ± 18 mm/s (peak speed ratio 3.2 ± 0.9). The paper used the mean vertical position over a central 11.5 mm image region; its Fig. 4 is one distinct observed example, not an average waveform. The reopening tail of measured traces can be slow.
- Baker et al., 2005, [original study](https://doi.org/10.1177/074880680502200105), distinguished spontaneous from deliberate blinks in seven subjects; voluntary lid-closure dwell and dynamics were greater. This fixed complete spontaneous-blink illustration does not use a voluntary-blink dwell.
- Doane 1980, [original high-speed study](https://pubmed.ncbi.nlm.nih.gov/7369314/): normal unforced upper-lid descent generally peaks near the visual axis; globe motion is not necessarily negligible. Our fixed eye/cornea coordinates remain byte-identical, so the full biological mechanism is **not** modeled.
- Stava et al. 1994, [original bilateral kinematics study](https://pubmed.ncbi.nlm.nih.gov/7928197/) supports tightly linked timing of the two lids, not necessarily identical amplitude. One shared clock selects the independently existing bilateral geometry.

Use 98 ms close and 219 ms reopen, with **no extra closed hold** because the chosen empirical study's mean durations already exhaust the total. This is one complete event, not a recommendation that all natural blinks be complete, periodic, or this duration. The shape of the scalar phase clock is ours: seventh-order smootherstep for closure, cubic smoothstep for reopening. Both functions are zero-speed at both endpoints, and the relative analytic peak scalar-speed ratio is ~3.26 (not a measured lid speed). This is a hypothesis for rapid closure and slower reopening; it is not a fitted original recording or a muscle simulation. Existing main blink_amount remains the symmetric 90/90 ms path and has **not** been changed or called with nonzero corrective during this study.

Only integer ordinal 0…60 may be selected. At each frame evaluate the scalar clock at the exact rational instant, then select the nearest previously verified ordinal (ties toward closure). No interpolation of geometry, no interpolation between two cache samples, no new solver invocation at the selected scalar time. Start and end use ordinal 0 exactly, as does all time outside the event. For the authored demonstration peak is at presentation frame 0, not an automatic forced closure of otherwise arbitrary events. Event duration and asymmetry remain unaltered. All other gaze/shape/time changes are out of scope.

## Reproduction and exact-source protection

The research script `tools/diagnose_fixed_blink_clock.py` requires the exact adapter from 71509212486e8319d1362899855afb8dcd622273 (adapter Git blob aa35e889cf85a4a3a00c770306fcd630a235c6da), its pinned old 9ec47b33… research scripts (margin blob 9a89d505e667fead6461ddedaca7e507c2bc9dbe), and the original verified 6dbea3ac… runtime source. It is deliberately not a new exporter or the latest-main knee-source pack. The prior root-rendered local NPZ is required and checked against the actual open/mid/closed row bytes. The official GNM source and local decoder/asset are checked against the prior exact source identities. See the adapter and earlier fixed cache contract e74448e7c3293fde41121344e0cd16bb09b0d38b for the full hashes and acquisition requirements.

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
PYTHONPATH=/authorized/official-gnm/source python -u tools/diagnose_fixed_blink_clock.py \
  --adapter /authorized/research/diagnose_current_pivot_blink_margin.py \
  --runtime /authorized/verified-6dbea-runtime \
  --research /authorized/verified-9ec47b33-research \
  --weights /authorized/official-gnm/gnm_body.npz \
  --decoder /authorized/official-gnm/source/gnm/shape/data/semantic_sampler/expression_decoder_model.npz \
  --asset-dir /authorized/verified-old-eye-pivot-pack \
  --render-base /authorized/private-current-blink-poses.npz
```

The script first reruns the old exact gates, then reconstructs the 61 rounded absolute coordinate rows from `new_positions` and exact source membership. It rechecks each reconstructed row (strict and sensitivity contact, prior edge/area bounds, original exterior/radial tolerance, zero outside-eye changes), byte-checks all non-target coordinates including both eye/cornea, and compares the three already independently rendered rows. Visibility is additionally measured at **all 61** rounded rows for -15°, 0°, +15°, both eyes, 1536 px diagnostic depth raster. The previous peak check at 768/1536/3072 px is left intact. It reports actual dense pixel-count reversals rather than assuming old nine coarse check points imply monotonicity everywhere.

A source-socket upper/lower margin proxy uses three central material samples of the old seven contour-measurement points for each eye in the fixed upright Y-up portrait. Those points are measured only; no geometry is changed. Their displacement increments are divided by the scalar clock's ordinal crossing time intervals (48-iteration numerical bisection of the scalar clock only). These are proxy interval-average velocities, not clinical camera upper-lid velocity at the same 11.5 mm region, or continuous derivative estimates of an unverified geometry path.

## Actual fixed-fixture result (local, exit 0)

| Exact old geometry / readback gate | Result |
|---|---|
| Rounded absolute sample rows | 61 / 61 old full numerical gates pass |
| Skin outside original 3652 source IDs, eye/cornea/teeth/tongue | Byte-identical for every row |
| Previously actual-rendered open/mid/closed source arrays | 3 / 3 byte-identical |
| Worst edge ratio min,max | 0.2965364494, 1.8502539615 |
| Worst area ratio min,max | 0.1841325929, 1.7528630076 |
| Worst extra relative radial deficit | 1.3792271077e-8 m; original 1e-7 m bound |
| Full peak cornea exposure | zero in 18 old resolution/angle/eye cases (768/1536/3072 × 3 × 2) |
| 1536 px frontal visible cornea L/R open → 30 → 60 | 1069/1087 → 440/454 → 0/0 |
| 1536 px dense visibility | one single-pixel positive step across the 360 view-wise consecutive comparisons; **not strictly monotone at all 61 ordinals** |
| First full zero cornea across all six 1536 px cases | ordinal 59 (also 60) |

The actual central three-point source contour proxy has these results (eye order matches the existing diagnostic):

| Fixed material-margin measure | First eye | Second eye |
|---|---:|---:|
| Upper descent (mm) | 5.5667 | 5.4804 |
| Lower rise (mm) | 1.9449 | 1.9398 |
| Open vertical gap (mm) | 7.8010 | 7.8538 |
| Closed vertical gap (mm) | 0.2893 | 0.4335 |
| Largest lowering interval-average speed (mm/s) | 129.886 | 129.881 |
| Largest reopening interval-average speed (mm/s) | 39.914 | 39.919 |
| Ratio of those maxima | 3.2542 | 3.2536 |

No upper-descent reversal among these ordinal measurements, and largest adjacent source-vertex displacement is 0.169546 mm. The ratio is close to the study's aggregate ratio by construction of the trial clock; it is not independent clinical validation. The two absolute proxy velocities are lower than the study means. Different geometric amplitude and measurement region, absence of physiological globe motion, and absence of an original time-resolved human fit prevent a claim of measured-human reproduction. The positive closed **vertical contour gap** also shows why zero visible cornea is **not proof of actual lid-to-lid contact** (nor is this vertical proxy a true 3D closest surface separation). No gap was silently erased.

### Video-clock sample and aliasing

With peak at frame 0 (not an arbitrary authored timestamp), the full padded frame sequences are:

| fps | Frame range | Actual source ordinal sequence | Max closing / reopening source-point step (mm) |
|---:|---|---|---:|
| 24 | -4…7 | 0,0,1,40,60,54,41,24,9,0,0,0 | 6.3643 / 2.8173 |
| 30 | -4…8 | 0,0,9,49,60,56,47,34,20,9,1,0,0 | 6.5279 / 2.3185 |
| 60 | -7…15 | 0,0,1,9,29,49,59,60,59,56,52,47,41,34,27,20,14,9,4,1,0,0,0 | 3.3017 / 1.1768 |

Both outside padded endpoints exactly equal the independently validated open pose; no latent state, backward playback changes, or forced terminal interpolation. All three schedules contain the exact closed ordinal 60 at frame 0; all selected rows retain the original geometry proof. The sampled central upper proxy lowering / reopening peak interval speeds are about 87.56 / 39.73 (24), 114.46 / 40.64 (30), 116.18 / 41.13 (60) mm/s; moving from frame rates is not equivalent to measuring a human blink at high speed. The large inter-frame steps at normal video rates are real sampling differences, not a claim of a smoothly evaluated surface between frames.

An exhaustive-for-this-grid 1000 equally spaced phase offsets of the closure peak relative to each camera frame interval (not population frequency or probability) yielded:

| fps | No sampled ordinal 60 | Maximum sampled ordinal distribution | Worst remaining cornea pixels at maximally closed sampled ordinal (six views) | Count of ordinal-60 frames, offset cases |
|---:|---:|---|---|---|
| 24 | 399/1000 | 58:72, 59:327, 60:601 | 1,0,0,0,0,1 | zero:399; one:601 |
| 30 | 250/1000 | 59:250, 60:750 | 0,0,0,0,0,0 | zero:250; one:750 |
| 60 | 0/1000 | 60:1000 | 0,0,0,0,0,0 | one:499; two:501 |

Maximum scalar rounding error was 0.0083327944 / 0.0083316757 / 0.0083329904 respectively, all below 1/120. That bounds scalar ordinal rounding, not continuous surface or contact error. Ordinal 59 is also geometrically fully occluded at measured views. In the aligned 60-fps sample, ordinals 59/60/59 are three consecutively fully occluded sampled frames, i.e. 33.3 ms from first to last sample or 50 ms if displaying each full frame interval. The clock includes **no physiological closed hold**. Even a visually plausible full closure therefore has sampling-dependent apparent duration. No artificial extension to guarantee full closure at 24/30 fps. Actual 24/30/60-fps imagery was not newly rendered here; the earlier root 3 matched actual-rendered rows prove only those spatial samples.

### Decision and three worst remaining defects

**HOLD for production or an assertion of a natural human blink.** This demonstrates only exact, asymmetric timing of a fixed validated discrete geometric fixture. Elapsed approximately 11 minutes of implementation and source checks in a shared CPU environment, costs zero. No workflow/dependencies/runtime edits.

1. Actual complete biological closure remains unproven: central vertical-margin gap ~0.29/0.43 mm although cornea occlusion passes, absolute lid velocities lower than the primary-study means, frozen globe, no measured person-specific trajectory, and one +1-pixel dense visibility reversal. Retiming cannot fix this anatomy.
2. 24/30 fps can miss the strict closure ordinal and low-rate frames jump by up to ~6.5 mm. 60 fps reduces but does not resolve temporal quantization; apparent full-close dwell varies, and no continuous swept contact, exposure or rolling-shutter result exists. No unverified subframe interpolation or fake dwell is allowed.
3. Fixed athletic t=0/gaze=0 open source only. This is neither a general spontaneous-blink scheduler (incomplete/irregular events, individual timing variation, gaze, motion) nor a live cache accepted by actual Studio/Python. Existing verified source identity limits and current inter-engine mismatch remain HOLD.

No asset, photograph, recording, cache payload, image, mesh or externally copied waveform was uploaded. The published additions are source and aggregate measurements only.