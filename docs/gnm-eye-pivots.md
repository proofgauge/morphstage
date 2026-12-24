# Eye-only morph-aware bind (opt-in candidate)

On the legacy Body 4.0 pack a tall or long-limbed actor's eyes move with the
morphed head, but gaze still rotates them about the neutral skeleton. Matching
the eye material or hiding the sclera does not fix the displaced pivot.

## Contract

The source is the pinned [official GNM revision](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781)
and [official Body 4.0 weights](https://huggingface.co/google/gnm-v4), SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
The optional last chunk `eyeBindDeltas` is [morph, left/right, xyz] f32:
20 × 2 × 3, 480 data bytes plus alignment. Ordering follows manifest.morphs;
joints are looked up by names, not assumed indices. Use the same identity
endpoints and the same neutral slouch endpoint as the geometry. Slider values
blend endpoint deltas, not the slouch angle. **No vertex, corrective, garment or
nonocular joint is modified by the exporter change.**

The loader rejects a combination with the experimental full-joint pack,
non-leaf eye joints, nonocular influence, a mask/part mismatch, nonfinite
deltas and invalid array layout. Active actors evaluate FK and inverse bind
against the same actor-specific bind. The cached neutral bind stays unchanged.
Packs without the extension take exactly the existing runtime path.

## Reproduce locally

Prepare two **private local** directories outside version control. With the
already documented official source on PYTHONPATH, call
`tools.export_gnm.export(out_dir, weights, license_file=source_license)` for
the legacy pack and the same function with `eye_pivots=True` for the candidate.
The normal studio-installing CLI also accepts `--eye-pivots`; it copies the
assets to Studio as usual. Do not commit raw weights, exported geometry or packs.

```sh
python tools/check_eye_pivot_gaze.py --legacy /private/legacy --candidate /private/ocular --studio
```

This verifies the entire original pack, byte-identical except for the append,
then tests both runtime load paths. `--studio` uses Node 22.18+; only profile
settings and comparison hashes are sent to a local Node process. No external
service or new package is required.

## Actual evidence (25 December 2026 JST)

Real Body 4.0, 37,105 vertices, 64 joints. Fitted corneal sphere centers are
measured in millimeters in a fixed idle pose, not estimated from pictures.
Eight profiles × five fixed yaw/flex pairs: (0,0), (5,3), (−5,−3), (8,−8),
(−8,8). Max neutral-gaze pivot offset: athletic **126.102 → 0.280 mm**, tall
**208.006 → 0.280 mm**. Tall center travel across the five gazes dropped from
**29.201 → 0.055 mm**. The unmodified neutral profile is the control (0.282 mm
offset). Across all profiles center travel was at most 0.056 mm. Every nonocular
vertex and nonocular joint was byte-identical to legacy at all sampled gazes.
The real Studio loader and Python produced identical f32 bind bytes for all
eight profiles. The Blender-side character entry point preserved the athletic
actor's rest geometry, hair, beard, and two garment layers at (5,3).

**Not a production blink or an artistic pass.** Worst outstanding limitations:

1. Eyelid animation is separate. Pivot alignment does not make the existing
   automatic blink anatomically correct across arbitrary expressions and motion.
2. The test samples fixed gazes in one pose; head turns, animated gaze changes,
   extremes and combinations over long shots need their own temporal checks.
3. Sphere fitting tests pivot stability, not wet eye materials, emotional gaze,
   or the visual judgment of independent viewers. No commercial score is assigned.
