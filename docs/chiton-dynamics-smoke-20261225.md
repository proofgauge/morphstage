# Actual chiton dynamics: one-step NO-GO and localized cause

The [actual dynamics experiment](chiton-dynamics-experiment.md) at
`7aa6b6217eab9b6d7b455e5f1077e443419964ca` was directly evaluated in a
read-only environment against base `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f`
and the verified official GNM Body v4.0 pack (source weight SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`).
The saved experimental module and diagnostic function were executed unchanged,
using the official prepared pack, actual base source, real pytest MonkeyPatch
and a direct stdout context instead of pytest collection. No runtime files,
tests, workflow, existing gate or production source was changed. The numeric
annulus sanity function passed. **The actual-model one-tick smoke failed.**
Do not run the costly complete motion loop or accept this integration.

The full scalar evidence is [saved here](evidence/chiton-dynamics-smoke-20261225.json).
This measures the original continuous lower topology on a real upright walk
at 0.55s, not an artificial replacement body. With 520 lower vertices and
80 supported waist vertices:

- Both sampled ticks had zero reported bad vertex/edge-midpoint/triangle-center
  gaps and exactly zero waist pin error.
- First actual knee-region contact was at tick 1; total sampled projection
  was about 0.7532 mm. This is not a force or an identified temporal response.
- Maximum active-material edge stretch at the initial static-solved frame
  was **10.6253** and after one dynamic step was **5.2271**, above the
  unchanged **1.08** threshold. The candidate is not safe material motion.
- No real lag was identifiable, and the full safe character comparison was
  deliberately not generated past the failed geometry gate.
- The two real body samples took about 146.48s and the contact/control
  one-step metric run took 14.33s in that environment; cached input arrays
  1.53MB, process peak RSS 96.3MB. A separate instrumented single evaluation
  took 192.32s, showing load-dependent cost. These are diagnostic measurements,
  not general performance or a production benchmark.

## Localization: not missing correspondence or a degenerate rest grid

The subsequent one-frame observer at the same 0.55s compared 1,760 active
material links before and after each existing static repair, without changing
the repairs' outputs. Every material link uses the same actual vertex IDs
and topology. The rest minimum length was 10.20 mm; median 70.08 mm.
The rigged and pre-collision maximum stretch was 1.00175, with zero links
above 1.08. Pre-collision central samples did intersect the actual body:
3 reported bad vertices, 7 bad triangle centers, worst signed gaps
-14.12/-51.93 mm respectively.

| Stage | Maximum active stretch | Links above 1.08 |
| --- | ---: | ---: |
| Rig / actual pre-collision | 1.00175 | 0 |
| First project_outside | 1.23902 | 10 |
| First clear_triangle_interiors | 10.54681 | 37 |
| Final static projection | 10.62535 | 37 |

The final projection eliminated the sampled body violations, but 18 links
were more than twice their material length and two more than five times.
The largest local violation was circumferential link 351–352 (row 8,
columns 31–32): rest 13.597 mm, pre 13.597 mm, post 144.468 mm.
The second endpoint moved 166.291 mm and its final sampled normal gap
became 144.939 mm, well beyond the 8mm body clearance target. Neither end
was a waist pin. The initial failure originates in the unrestricted local
triangle-seating projection, not a small denominator or rig movement.

The actual garment-only diagnostic
[PNG as base64 text](evidence/chiton-strain-055-garment-only.png.base64)
contains four panels: pre front/side, post front/side. Decode its bytes as
a PNG if needed; it is a matched fixed-view render of the lower garment
only, not reference photography or an exposed human. The pre pose is a
fairly smooth continuous skirt; the post side has a conspicuous local
folded triangular spike, in agreement with the strain measurements.
It does **not** show a successful body-safe animation, continuous collision
freedom, or a measured cloth delay.

## Next isolated repair; do not redefine rest as the distorted output

1. Keep the material rest pattern, actual correspondence and 1.08 strain
   gate. Initialize the free lower rows from the observed pre-contact
   rigged pattern, not the very stretched post-static-solved cloth.
   Preserve continuous actual waist support and all safe upper/other
   layers. At a frozen real body pose, solve the cloth constraints and
   unilateral actual body samples together to a bounded quasi-static
   equilibrium. Spread contact adjustments by the free-corner inverse
   material masses/barycentrics and transmit them through adjacent
   stretch/shear/curvature constraints, instead of translating all
   triangle vertices by every individual violating sample's full push.
   Only accept convergence if both existing sampled-clearance and 1.08
   active-strain gates hold together with unchanged pin, waist overlap,
   other-layer and coverage gates. Do not bake the distorted post
   lengths into the material reference, raise the threshold or tune a
   scripted hem phase. If no feasible configuration is found, that is
   a pattern/solver limitation requiring measured fabric ease or other
   physical changes, not grounds to hide an error.
2. Re-measure exactly the same 0.55s frame before and after the new
   isolated initialization, preserving body/sample IDs. Compare the
   localized spike and all safe garment gates. Then run a single true
   dynamic step. Only a plausible feasible initialization warrants
   further actual temporal experiments. The passing independent flat
   strip curvature proxy is not automatically a curved-rest pleated
   annulus model; a real annulus needs reference curvature and material
   spacing handled consistently.
3. CPU work is independent of the material fix. The current capture
   does the entire expensive static wardrobe collision solver for every
   internal 120Hz body sample, including non-rendered ticks. Keep the
   existing actual pose/morph/LBS/orientation/plant path to its resolver
   inputs, but investigate bypassing the full downstream garment repair
   on non-display ticks. Use actual raw waist support plus local body
   and upper-overlap constraints; at displayed ticks run and retain the
   existing full safe layers. Verify the fast and full path's same-state
   body, collision normals, joints and lower pre-contact inputs
   byte-identically at matching canonical times. Do not interpolate
   invented body shapes, ignore real clearance, or let request FPS choose
   pose/plant/wind history. Then measure cost, sampled contact/strain,
   all layers, visual comparisons, and seek repeatability before running
   the complete interval. The proposed fast capture is unimplemented and
   unmeasured; no speed claim is made.

The verified static shape's previous narrow successful gate and this
specific newly observed bad pose are separate facts. This evidence is a
failure record and repair plan, not a change to the accepted main branch.
