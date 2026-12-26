# Motion wardrobe v5

## Fit and material controls

Use GNM Body 4.0 point order. Each input is a finite floating array of shape (frames, 37105, 3), in metres, +Y up, facing +Z at rest, sampled at 24 Hz. The input body stays fixed during dressing. The optional `--lead 0.9` fits a separate articulated transition and checks its negative frame numbers before the requested clip. The bench spans X from −0.245 to +0.245 m and Z from −0.69 to −0.30 m. Give its top as a world height. The chair and bench have different heights and the same footprint.

The table uses `belt_width` in metres, `knot` from 1 to 3, `wrist` from 0 to 1 and `cuff` as a scale. A zero width selects the legacy automatic size. Use rows 30 to 32 to change only the width. The measured distance from one lip to the other varies with local gathering. The path follows all thirteen rows, including the folded lips. See [nine poses and widths](widths.csv). `robe.py` exports the ties separately and accepts `--belt-width .06`.

| fabric | material | thickness in mm | g per square metre | relative bending resistance |
|---|---|---:|---:|---:|
| 1 | light linen | 0.72 | 155 | 0.43 |
| 2 | everyday wool | 1.85 | 320 | 1.00 |
| 3 | heavy wool | 2.85 | 490 | 1.82 |

Use the numeric `fabric` and `outer_fabric` columns. An outer code of zero inherits the base preset. Positive `mm`, `gsm` and `bend` override preset values for that layer. The corresponding outer columns start with `outer_`. Set those overrides to zero to use the whole preset. Look 11 uses a light 1.22 mm wool wrap at 236 g per square metre with 0.56 bending resistance. The legacy `weight` value still scales skirt loading relative to 0.32. For heavy outer cloth the solver splits each explicit elastic step into two when the mass-normalized bending factor exceeds 1.12. This controls alternating high-curvature patches where the cloth rolls off the arm. The model uses effective artistic coefficients. The numbers do not constitute laboratory measurements. Both separate entry points accept `--fabric`, `--mm`, `--gsm` and `--bend`. Render thickness is read from the archive. The material checks report RMS vertex changes in mm relative to preset 2 on the same pose.

## How the cloth moves

- `wear.py` and `contact.py` thread the garment around the moving skeleton, through the spaces on either side of a resting arm and over the top of the thigh. In the palm contact region solve first for a span between opposing surfaces, then permit slip around a thumb. Rethread a wide turn under a cuff when necessary.
- `loom.py` integrates gravity, tension, compression, bending and reciprocal pressure at the sash. The pressure field stores extra length just above the upper turn. The crown of a heel spreads the reaction over several warp rows. Stride changes the shear of the pleats released under the band. The rear collar has a short free travel toward the neck. The final garment is dynamic, including when a single pose is settled.
- `ties.py` releases two ribbons from the solved band. A downward path bends into a sliding path over the actual thigh. A second contact solve checks all affected triangles.
- `mantling.py` traces the shoulder, forearm, chest, back and lap of the dressed figure. A folded rectangular grid takes its support from separate directions over the two knees. The left edge starts to travel outside the chair before the pelvis reaches the seat. The edge solve shares tension between the two runs at the loaded elbow and rechecks contact along the edge. `sheet.py` integrates the outer sheet with inertia, warp and weft strain, bias shear, contact, bending and friction between the two ends at the arm. `outer.py` registers the veil to the head axes, spreads the back turn over the neck and starts two long ridges below the crown. Four asymmetric fold loads continue down the back. The profile over each arm spreads support toward the wrist.
- `checks.csv` uses the recorded samples before render subdivision and thickness. They include same-layer intersections, every clothing pair, body versus each layer, the bench and floor. They exclude intersections of the GNM body with itself. Triangle-pair counts refer to the tested mesh representation. These are discrete checks and cannot certify unsampled instants or unseen inputs.
- The reversal limit is 30 mm times body scale. The metric is half the excess of the two-step path over its chord. The midpoint limit is 65 mm times scale. Loop tests include the seam. Mean warp and weft path lengths must each stay within 5 percent of the requested dimensions and the frontal width ratio must be below 1.35 for the mantle. Local stretch can differ from the mean.

## Visible cloth

Rendering in Blender with subdivision and thickness can introduce new contacts. In the v5 previews, `facing.py` evaluates the one-level Catmull-Clark and centred Solidify modifiers. It tests the two-sided garment against the body, applies the same translation to the paired front and back vertices and spreads the impulse over nearby stitches. The separation of the two faces stays unchanged. Across a fingertip, opposing surface normals can separate a patch. In that case the previously fitted garment supplies a common direction for the contacting face. An unresolved contact stops the render.

The [draw surface report](shells.csv) counts skin contacts before and after this step and the lowest point of each thickened layer. A blank field means that this layer is absent. The shift column is the maximum corrective motion in a single frame. Cloth against cloth, self-contact, seat contact and temporal validation use the exported mesh in [checks.csv](checks.csv). The additional draw surface report only covers skin and floor. The raw arrays remain reusable. Third-party renderers need their own contact pass if they smooth or thicken them. To repeat the Blender check use `-P inspect_render.py -- new visible.csv chair down stoop` or provide the full list of motions.

The [timing log](timings.csv) separates an initial run under concurrent workloads from retests of slow clips while image rendering was idle. It includes body loading, fitting, contact, dynamics and the export gate divided by the frame count. It excludes disk compression, preview-only subdivision, the second inspection and image synthesis. Values are clip means on one CPU host. They are not maximums or a latency guarantee. The repeated archives are compared array by array, excluding only the timer.

## Reproduction

Use the tools listed in the [README](README.md) with the same local GNM assets for both versions. Run in the directory containing these scripts. Each output path must be new. The optional FFmpeg step is only needed for movies.

1. Run `python examples.py all new` to generate and fit all 20 examples. Add `--film` for clips. Run the v4 examples in their own directory to produce a sibling folder called old. The three additional poses use the same v5-generated actor on both sides.
2. Run `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P previous.py -- V4_SOURCE new diagnostic`. This records unapproved poses in a separate folder so a failed fit can still be compared. See diagnostic/original.csv before using a plate.
3. Run `python comparison.py old new plates --extra diagnostic` for side-by-side 2560-pixel plates. Each pair shares the actor, frame, lighting, pose, dye and camera. For the walking and seated studies the plates use the blue dye, and for prayer the brown dye. Only the dyes change. V4 uses its original render thickness. The output of `compare.py -- --view four.png` shows four locally generated GNM bodies from the rear.
4. Run `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P inspect_cloth.py -- new walk sit prayer lift offer pick turn mantle-walk mantle-sit mantle-kneel mantle-reach veil-walk veil-weep veil-kneel clasp lead breeze down chair stoop --frames all.csv --summary summary.csv`. The inspector reopens each archive and calculates the checks from the vertices. The timing column is the measured mean elapsed seconds per exported frame including preparation and QA, excluding image rendering.
5. In the same Blender command replace the script and arguments with `-P test_stop.py -- new assets/gnm`, `-P materials_test.py -- new fibres.csv`, `-P compare.py -- --report bodies.csv` or `-P fit_review.py -- new --original new --clips new --widths spans.csv --measure fit.csv` for the separate rejection, material, cast and fit checks. The distance readings in [fit-review.csv](fit-review.csv) use the nearest undecorated mesh surface. A small gap alone does not establish that the cloth looks natural.

The generated bodies, rendered media and comparison assets stay outside this source distribution.
