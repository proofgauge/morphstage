# Experimental cache for actor-specific eyelid shape (HOLD)

This is a diagnostic/preview follow-up to the verified official-source
head and eye work, the actual curved-shell local constraint experiment,
and the exact Python/TypeScript cornea ray index. It modifies diagnostic
scripts only. No production GNM pack, corrective, pose, Studio, renderer
or animation clock is changed.

## Why interpolation alone is insufficient

In the same actual athletic actor and pose, we solved source-constrained
blink shapes at phases 0/.25/.5/.75/1. Three or five fixed solved keys
are **not** by themselves a safe animation: linear interpolation
between points still follows chords into the actual shell and can collapse
source skin triangles between otherwise acceptable endpoint shapes.

On 61 evenly spaced normalized phases, three-key linear interpolation
failed 58 phases (maximum new radial floor violation .339mm); five-key
linear interpolation failed 56 (maximum .130mm). A single exact
radial shell projection removed contact failures, but still left
15/61 and 12/61 phases respectively with failing source edge/area
ratios. Therefore do not substitute static keyframes or one radial
clamp for the full physical gate.

The next experiment uses the same source-derived posed geometry keys
and small continuous local constraints at every intermediate phase:
actual shell radial floor, original source edge length and original
triangle area. The activation thresholds equal their target limits
so starting a correction does not prescribe a finite position jump.
All strict acceptance limits, source and camera stay unchanged.
Coordinate-wise PCHIP (shape-preserving cubic Hermite) provides C1
interpolation of the five key deltas; this alone is not a guarantee
of physical contact or triangle safety, so the small local projection
still runs and the original validation gate is retained.

The dirty-vertex optimization performs the initial exact source
cornea ray query for the entire contact set, then only rechecks
vertices actually changed by an edge or area projection; others'
positions cannot change. The final dense numerical comparison is
not skipped. No approximate contact proxy replaces the actual ray
and no failed phase is accepted for preview.

## Actual athletic fixed-pose cache evaluation

On the verified local GNM Body 4.0 face-calibrated pack, fixed official
semantic sample 138, actor amplitude 1.0, exact idle pose: all 61
shape/contact checks passed after the continuous local solve with
both 3 and 5 keys, using either linear or PCHIP interpolation.

| Keys / interpolation | maximum additional correction | maximum normalized phase second difference | active key storage float32 |
|---|---:|---:|---:|
| 3 / linear | .344mm | .0843mm | 131,472 B |
| 3 / PCHIP | .265mm | .0808mm | 131,472 B |
| 5 / linear | .135mm | .0534mm | 219,120 B |
| 5 / PCHIP | .101mm | .0586mm | 219,120 B |

The final five-key PCHIP candidate had source edge ratios
.3000–1.8461, triangle area ratios .1900–1.6676, no out-of-bounds
edges/areas, zero new shell-floor deficit across sampled phases and
zero outside-eye-supported source coordinate modification. The
219kB figures are for 3652 active vertices × 3 float32 components ×
key count, not a full avatar scene or peak process memory claim.
Five keys preserve more of the physically solved path and substantially
reduce correction magnitude compared with three.

Actual true exterior shell exposure at 9 normalized phases across
all three fixed views (0°, -15°, +15°) decreased monotonically
for each eye and reached zero at peak. This was verified for both
3/5 keys and both interpolation types, with the local solve.
A sampled depth diagnostic is not the same as a moving-picture
quality evaluation, surface self-contact proof or evidence of
real-time throughput.

## Actual dirty-vertex parity and performance

The full versus dirty constrained five-key PCHIP solver was compared
at all 61 phases on two actual actors. The tall actor uses the
separately calibrated official symmetric sample 104 / scale 1.15;
the athletic actor uses sample 138 / scale 1.0. All sampled edge,
area and relative contact gates passed, source coordinates outside
the eye support were identical, and dirty-vs-full maximum coordinate
difference was **exactly zero for both actors**.

| Actor | Full rays | Dirty rays | Full CPU median / p95 | Dirty CPU median / p95 | Max additional local correction |
|---|---:|---:|---:|---:|---:|
| Athletic | 297,891 | 60,861 | 48.85 / 217.90ms | 20.13 / 93.66ms | .101mm |
| Tall | 327,981 | 61,177 | 42.80 / 336.84ms | 15.14 / 102.24ms | .058mm |

Measured same-process wall times include interpolation plus local
constraint solving but not the following full diagnostic/raster checks;
surrounding CPU workload can vary. No real-time Studio claim. Tall
actual shell exposure after the dirty solve also decreased
monotonically at all three fixed views over the nine sampled phases
and reached zero for both eyes at peak.

## Reproduce and use as a fixed-pose preview

With the already verified local source and face-calibrated assets:
```
PYTHONPATH=/path/to/pinned/GNM OPENBLAS_NUM_THREADS=1 \
  python tools/diagnose_gnm_blink_cache.py --weights /path/to/verified/gnm_body.npz \
    --decoder /path/to/pinned/GNM/gnm/shape/data/semantic_sampler/expression_decoder_model.npz \
    --asset-dir /path/to/face-calibrated/assets/gnm --actor athletic \
    --candidate 138 --scale 1.0 --phase 0 .25 .5 .75 1
```
For tall use `--actor tall --candidate 104 --scale 1.15`.
Optional `--compare-keys` repeats expensive 3/5-key linear/PCHIP
comparison, and `--no-visibility` skips extra raster comparisons
when testing numerical solver parity. Do not interpret either
flag as a production acceptance shortcut.

The script keeps the five solved keys in memory; a caller using
runpy may use `cache_preview_delta(phase)` only after the sampled
cache gate, and it checks the requested phase's strict shape/contact
conditions before returning a delta. The original rendered body must
match its fixed diagnostic preview base up to a verified constant
translation (or an explicitly matching placement transform); otherwise
do not apply. Do not apply legacy blink simultaneously. These are
fixed-pose Y-up deltas, not a production runtime API, and have not
driven the actor's complete pose/gaze/eyebrow/cloth animation.

## Remaining acceptance

A real actor-specific cache must be invalidated on morph, pose/gaze,
contact surface or asset changes until safe range and transforms are
proved. Shared Python/TS ray parity is verified, but full local
constraint solver parity and actual end-to-end frame cost are not.
Measure skin self-intersection and physical exterior lid–globe
contact, hair/brow binding, continuous timing including close/reopen,
different eyes and actor controls, fixed source geometry and real
moving images. Do not claim runtime integration, clinical eye
biomechanics or photographic realism from this diagnostic.
