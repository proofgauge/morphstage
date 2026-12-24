# Sport shirt material wind: discrete nonregression, not clothing approval

Branch off `7213ef9e8de486a31dfeebbd8d01a134bb4e5ef0`; not a change to the production
pack, other garment presets or the underlying wind law. Do not merge it alone:
the earlier morph-aware joint/fit candidate is a prerequisite, not a production
dependency. No assets, arrays, weights, personal footage or new packages included.

The rest waist ease reduced a front roll, but a local rest edit changed the wind
envelope of the *entire* shirt. Reusing only its old vertical envelope
[failed the strong-wind test](https://github.com/proofgauge/morphstage/tree/5ad7723db2749549e7c23592d52ce75662af350f).
This candidate instead keeps the original material positions, indices and weights
of the 426 edited rows; after posing, it reconstructs the old posed material
with the same joints. It evaluates the existing wind **once** on that material.
Unchanged rows take the original blown coordinates exactly. Edited rows take
their newly fitted pose plus the old material displacement. The lower garment
inherits that displacement directly instead of estimating it by subtracting two
newly rounded coordinates. Each engine keeps its historical subtraction
precision (NumPy float32, JavaScript number). This does not make the two
pre-existing wind formulas equivalent.

## Run

Use the verified official GNM Body 4.0 pack with matched optional joint endpoints
(revision `69a73d4e70c0daacdb2af9e71cc8e52260868781`, published weights
SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`).
Enable only previously authorized local assets and existing Studio dependencies.

```sh
python -m pytest tests/test_sport_waist_ease.py tests/test_sport_material_wind.py
python tools/diagnose_sport_waist_ease.py
python tools/diagnose_sport_material_wind.py
node tools/diagnose_sport_material_wind_studio.cjs
cd packages/studio
npm run typecheck
npm test -- tests/sport-waist-ease.test.ts tests/sport-material-wind.test.ts
```

## Actual observations

At .36 s, all eight zero-wind comparisons to the prior waist fit retain the
complete body, all garment rest and final posed coordinates, indices and skin
weights. Those eight are six walk profiles plus athletic/tall raised arms. The
prior waist/ease baseline's rest and final 8-mm skin and 6-mm underlayer checks,
strict triangle pairs, source-layers, facings and front-poke checks were also
rerun separately. These are discrete pose samples, **not** continuous collision
or inertial simulation.

With the actual athletic preset and three wind/pose combinations, the shirt's
3,695 untouched material rows and the full shorts (before wind, after wind
transfer and final pose) are exact against the old unfitted configuration.
The body is unchanged. Strict self/skin/underlayer triangle-pair introductions
are all zero, as are reversed faces and new sampled 8/6-mm deficits. The
full 10,347-point lower-to-top probe is included separately in each case.

| Clip, wind strength/gust/turbulence, direction | Changed posed faces | Outer→body 8-mm deficits old→new | New 6-mm deficit both directions | Front poke old→new |
| --- | ---: | ---: | ---: | ---: |
| athletic preset walk_cycle, 0/.25/.20, 40° | 838 | 0→0 | 0 | 0→0 |
| same walk_cycle, .80/.35/.25, 40° | 834 | 50→46 | 0 | 0→0 |
| pray_orans, .85/.35/.30, 40° | 824 | 55→53 | 0 | 0→0 |

The earlier check initially marked 10/4/6 lower points as “became inside”.
Inspection found that **every one** changed from an *unoriented* nearest-edge
witness to a face interior on the expected underside. None switched from
below to above or vice versa. The raw orientation transitions remain in the
diagnostic. For lower points close enough to be reached by a moving triangle,
a separate conservative swept-triangle separation certificate checks the
linear transition between old and new meshes. In all three cases there were
zero uncertified lower points; that is **not** a claim about the animation
between frames. Remaining pre-existing body clearance deficits in the table
are not zero and should not be hidden.

Studio used its actual local loader, morphs, poses, FK/LBS, garment generation,
wind and source coupling on all eight profiles/poses with four wind levels.
The material reference reconstructed the untouched pre-fit shirt exactly and
the entire coupled shorts stayed exact. A fixed-bind (legacy) pack does not
enter the new path. This is not a WebGL viewport or browser animation test.

## Three worst remaining faults, worst first

1. **The free edge looks torn.** On the existing matched front Blender picture
   for the parent fit, repeated triangular notches remain conspicuous, including
   a picket-like cluster on the viewer's right. The actual 80-vertex waist loop
   on the neutral source has 46 vertices whose vertical departure from the mean
   of their two neighbours exceeds 5 mm; the maximum is 17.50 mm. This is a
   pattern-cut issue, not something a wind envelope can fix.
2. **The waist reads as a smooth shell, not cloth.** The former double roll is
   reduced in the parent comparison but the lip is blunt and the surface lacks
   fine fold variation. The [Met Costume Institute cotton shirt, 1985.375.28](https://www.metmuseum.org/art/collection/search/109396)
   was visually examined on 2026-12-25 JST: its supported front has a connected
   shallow lower edge and broad, soft oblique folds. It is a stationary
   asymmetric shirt on a form, not a dynamic sportswear or sizing reference.
   No museum image is distributed here. [WSU Extension, fitting/hem standards](https://wpcdn.web.wsu.edu/extension/uploads/sites/74/2021/07/pnw197.Measuring-Up.pdf#page=4)
   gives a separate finish/ease criterion; neither source supplies our
   engineering distances.
3. **The dynamics and underarms are unresolved.** A single pose cannot
   establish knee-driven hem lag, raised sleeve stability across a turn,
   collision-free underarms, or cloth settling after a gust. Other pre-existing
   sleeve self-crossings and the short-heavy body-fit limits remain open.

No new beauty-render comparison of this wind successor, real-walk validation,
independent 7/10 judging or commercial-quality pass is claimed. Testing and
source reconstruction in this pass took about fifteen minutes on the shared
CPU environment, not including the earlier waist-fit and render rounds.
