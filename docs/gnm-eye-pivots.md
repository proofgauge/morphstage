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
python tools/check_eye_pivot_gaze.py --legacy /private/legacy --candidate /private/ocular --studio --motion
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

For a manually specified gaze in a normal render, disable automatic saccades
(`animation.life.saccade: false`). By default the animation life pass
overrides both eye yaw/flex values after joint overrides. The audit verifies
that its requested eye angles actually reach FK and that both pupil directions
move (>7° acceptance floor; observed 11.18–11.30° across the eight profiles).
A motionless eye cannot pass just because its center is stable.

The two-second motion check samples 49 frames each for athletic/tall × walk/run,
with the neck and head turning and both eyes scanning. All 196 sampled frames
kept nonocular vertices and joints identical. After removing head translation
and ocular rotation, change of the fitted center offset from its initial local
value was at most **0.000026 mm** (numerical stability of rigid skinning, not a
human biological measurement). The actual legacy exporter and opt-in exporter
preserved all six existing pack files / data, except for the 480-byte data +
3-byte alignment and the corresponding manifest descriptor.

A separate, **diagnostic-only** eyelid solver at
[`cd3e6ac4`](https://github.com/proofgauge/morphstage/commit/cd3e6ac4a6cd9ca7ee90163cb64a51e40464f514)
was rerun with the actual candidate actor bind (without applying its own
matched-bind workaround). Athletic +5°/+3° and tall −5°/−3° both passed its
61 sampled phases, strict self-contact and rounded shape constraints. Worst
rounded radial deficits were 2.23e−9 m and 1.18e−8 m respectively, under the
unchanged 1e−7 m bound. At peak closure both eyes had zero visible corneal
samples at 768/1536/3072 pixels in each of three views. The athletic open and
closed f32 vertices matched those used for the earlier private render byte for
byte. The solver is not included in this runtime change.

**Human-reference caveat.** We visually inspected Fig. 1 of
[Demer & Clark 2019](https://escholarship.org/uc/item/3f84k8sr) (25 Dec 2026
JST). Their registered axial MR images overlay opposite gaze directions: the
lens/visual axes turn, but the globe outlines and indicated centers do not
coincide exactly. For large horizontal ductions their data show direction-
dependent globe translation. We do not extrapolate those large-angle results
to this ±8° fixture. Our stability bounds catch a wrong rig origin, **not** a
claim that real eyes rotate about a perfectly stationary sphere center. No
study image, texture or geometry is redistributed.

**Not a production blink or an artistic pass.** Worst outstanding limitations:

1. Eyelid animation is separate. Pivot alignment does not make the existing
   automatic blink anatomically correct across arbitrary expressions and motion.
2. Motion coverage is two short, controlled clips on two profiles. Long shots,
   unscripted turns, vergence and large eccentric gazes are not validated.
3. Sphere fitting tests pivot stability, not wet eye materials, emotional gaze,
   or the visual judgment of independent viewers. No commercial score is assigned.

### Independently reproduced renderer check

The final candidate was read back and exercised against locally re-exported
verified source weights. A separate CPU Blender render compared identical
athletic idle scenes at explicit left/right yaw +5°, flex +3°, with automatic
saccade, breath and blink disabled. Both builds confirmed those actual pose
angles before rendering. At 768×768 and 24 samples the legacy eyes visibly
protruded from the sockets, whereas the candidate kept them seated. The
nonocular evaluated body vertices remained byte-identical; the largest
ocular vertex change was 6.638548 mm. The pictures are private comparison
evidence, not redistributed source material or an artistic pass. The same
portrait still shows wax-like skin and an irregular collar, independent
remaining faults rather than an eye-pivot regression.

The real-pack regression also exercises the optional loader with a non-finite
ocular value, a nonocular vertex assigned an eye weight, and an ambiguous
full-rig extension. It requires rejection, without modifying the installed
pack. Its appended zero rows (when the ordinary legacy pack is installed)
test the binary contract only; they are not claimed to fix the eye pose.

### Optional runtime compatibility audit

A full optional-pack Python run exposed an existing business sleeve diagnostic
which required identical top-level asset dictionary objects across poses.
An actor-specific eye bind creates a shallow view over the same source pack;
the identity-only predicate rejected its view even when all source arrays
and garment measurements were unchanged. The diagnostic now requires every
non-bind source object to be identical, the complete actor bind array to have
identical dtype/shape/bytes, and every captured skinning bind snapshot to
match exactly. Different source objects, changed pivots, signed-zero byte
differences, dtype/shape differences and mutated captures are rejected.
Independent targeted execution on the actual optional official pack passed
11 tests (10 contract tests plus the original three-pose sleeve diagnostic).
The complete corrected optional pack suite and exact CI remain pending.

### Fresh-pack CLI default follow-up

The ocular-only runtime and source extension was accepted independently
after the full legacy and optional-pack CI lanes succeeded. This separate
follow-up proposes choosing the verified ocular extension automatically
for **fresh CLI exports**. The original explicit `--eye-pivots` remains
valid; use `--legacy-eye-pivots` to generate the old pack. The programmatic
`export(..., eye_pivots=False)` default and legacy loader behavior stay
unchanged. Existing installed packs are not rewritten automatically.
No source geometry is bundled or changed by this CLI selection; the new
default affects only the locally generated optional bind chunk. Its
specific CI must still pass before any adoption.
