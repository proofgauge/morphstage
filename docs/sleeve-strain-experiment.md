# Rejected sleeve fitting / real posed-contact evidence (2026-12-24)

**Status: rejected as an implementation.** Parent `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f` is the accepted source-only baseline. Candidate `d89e2708faaac0c84878e0c119a7a361b0de80ac` must not be adopted merely because it preserves source IDs. This note records read-only numerical experiments on the verified official GNM Body 4.0 runtime pack (37,105 vertices / 74,000 faces / 64 joints, source weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`). No render-quality, anatomical or all-pose result is claimed. The alternative face-correction code was not committed.

## Baseline and rejected post-collision constraint

The fixed `business_portrait.json` preset, idle and pray_orans at 0.36 s, weather/wind zero, used the same 8,631 source vertices and 25,585 edges. The 32-source left track is fixed, not reselected per mesh.

| Measurement (mm) | Pre-collision | Accepted baseline final | Local edge relaxation candidate |
|---|---:|---:|---:|
| Left track | 282.751571 | 308.513897 | 308.513885 |
| Left root section | 190.090831 × 188.573855 | 220.317783 × 201.992176 | 220.313883 × 202.003949 |
| Right track | 279.555552 | 283.128239 | 283.128235 |
| Right root section | 209.863636 × 195.105934 | 222.486357 × 210.179113 | 222.474753 × 210.206137 |

The local post-collision edge-relaxation candidate moved 179 vertices, maximum 1.104 mm, preserving the old minimum source clearance (14.2092 → 14.2118 mm). It did not meaningfully improve the offending dimensions and fails its own acceptance gate.

## Root cause: actual face vs skinned vertex-normal discrepancy

Instrumenting the unmodified old solver on the actual mesh: the first source projection moved zero top vertices; the subsequent nearest-body-vertex projection moved 1,122 and lengthened the fixed track 282.7516 → 308.5139 mm; later source and lower-shell projections did not change that track. A single edge between left-arm sources 175 and 57 lengthened 6.1140 → 31.9412 mm (+25.8271 mm), almost all of the net +25.7623 mm track increase.

Source 175 already had 19.3920 mm signed gap at its own source, and the nearest body vertex 2173 (left_shoulder) was 12.5407 mm away. Its transformed neutral normal gave −1.7145 mm signed distance; a normal recomputed from the actual posed triangles gave +12.3094 mm. An independent exact search over actual skin triangles located a unique interior projection on triangle [2198,2173,2174], +11.5226 mm outward, already beyond the 8 mm clearance. The old projection displaced that cloth source 30.9407 mm, raising its own-source gap to 46.7722 mm. Source 57 did not move.

Adjacent source 32 was a genuine but smaller contact: a unique interior projection on [2173,2198,3023] measured +5.965606 mm. Correcting along the actual face normal took only +2.034394 mm to +8.000002 mm. A vertex-only skip at source 175 without correcting the connected region did not solve the track distortion.

## Alternative face-contact experiment, not safe enough

Replacing only the raised upper-arm/shoulder-dominant source shell's erroneous vertex normal contact with exact, unique outward face-interior witnesses (8 mm unchanged; ambiguous witnesses fall back to the old solver; old own-source and lower-shared-shell projections unchanged) produced visibly promising **vertex-level** dimensions:

| Measurement (mm) | Accepted baseline | Experimental face correction |
|---|---:|---:|
| Left track | 308.513897 | 280.917633 |
| Left root | 220.317783 × 201.992176 | 194.939542 × 193.491439 |
| Right track | 283.128239 | 282.193176 |
| Right root | 222.486357 × 210.179113 | 222.815498 × 194.879356 |
| Left middle / cuff | 141.733597 × 144.115765 / 121.585881 × 119.502478 | unchanged to 0.001 mm |
| Right middle / cuff | 145.951122 × 141.938604 / 127.713025 × 110.641888 | unchanged to 0.001 mm |

Minimum signed own-source gap 7.999984 mm (within the existing numerical tolerance of 8 mm). Right first root width is still enlarged relative to pre-collision and increased slightly (+0.148%) from the old final. A cell-indexed exact candidate triangle search (complete AABB coverage) agreed with exhaustive AABB filtering: 1,980 queries, 325 verified skips, 1,294 face pushes, same old-iteration movement counts. On this particular CPU run, grid creation took 0.288 s, projection 6.11 s versus 23.47 s exhaustive AABB filtering; not a production throughput claim.

These are **not accepted improvements**. Independently compare nearest actual skin triangle distances of every moved vertex and affected unique edge midpoint and triangle center, with the old mesh as the minimum-clearance/non-worsening reference. No new or worsened confirmed penetration/clearance deficiency is permitted; no new inversion relative to the posed reference.

- 652 moved vertices, 2,375 affected edge midpoints, 1,723 affected centers.
- 1,608 samples worsened exact distance deficiency; 859 worsened an oriented-face signed deficiency; 80 triangles newly inverted relative to the posed reference. Some closest witnesses had ambiguous edge/vertex orientation (2,109 samples), no missing witnesses.
- Example: edge 32–175 can cross a curved body contact even though its individual endpoints are now credible. In a partial rollback iteration its midpoint changed from old 11.7845 mm to 4.6661 mm distance.
- Reverting all affected offending vertices to the old mesh, rechecking the newly changed boundary, propagated additional violations. After six bounded iterations the fallback returned the complete old mesh. No continuous-surface improvement was demonstrated.

## Next experiment

Keep all existing hard body/inner-layer clearance, source/edge identity and visibility gates. Investigate a fixed **connected** shoulder patch first; use actual posed body geometry, joint/arm-local coordinates and adequate fabric ease. A sample-point constraint at each changed triangle center and edge midpoint must be satisfied along with endpoints, instead of application of isolated point pushes. Optimize a coherent patch without reverting an isolated spike or hiding real body contact. Measure the same left/right track/section dimensions and independent triangle distances before considering broader application. Residual LBS deformation and sewn sleeve/shoulder structure remain distinct unresolved problems.

### Connected validation attempts (still rejected)

A left-only raised upper-arm/shoulder patch (1,400 eligible source vertices,
forearm, cuff and right side anchored) applied face contact followed by
18 passes of actual-triangle sample correction and conservative rollback.
The final 214 changed vertices, 818 affected edge midpoints and 606 affected
centers had **zero observed distance/signed deficiency regressions and zero
new reference-relative inversions**, with 664 ambiguous face-side witnesses
and no missing distance witnesses. The old source clearance remained
14.2092 mm. However, the left track **worsened** 308.513897 → 310.036774 mm
and root section changed 220.317783 × 201.992176 →
219.993580 × 202.905313 mm. Right track/middle/cuff and left mid/cuff remained
unchanged within numerical precision. Not accepted: local contact safety
alone did not meet the dimension requirement.

A smaller, five-neighbor-ring connected patch around the observed worst
edge and its adjacent endpoint (sources 32/175/57) had 135 movable sources,
452 incident edges, 318 incident triangles, and 905 vertex/midpoint/center
samples. Starting from the old accepted geometry, linearized exact
closest-face/distance and source-gap constraints were applied to a tentative
edge-length/smooth-displacement descent, followed by a nonlinear exact
sample/triangle guard. The first proposed step had a 2 mm limit and was
backtracked through 1, 1/2, 1/4, 1/8, 1/16 and 1/32 scales. No candidate
satisfied both objective descent and the guard; the result stayed exactly
at the old mesh, objective 0.030315052717924118 unchanged, no vertices moved.
For this last trial, reliable oriented signed distance was used as the
physical clearance (decreasing an unsigned distance while inside is not
itself a worsening of signed penetration); ambiguous cases retained the
conservative unsigned-distance check. Every actual acceptance result was a
no-change fallback, not proof of an improved garment.

These failed searches do not prove geometric impossibility. They indicate
that pulling individual body-shell corrections back, even with a small
connected descent, is not enough to establish a sewn sleeve with stable
shoulder support. A separately designed sleeve-cap/armhole and a posed
arm-local fabric envelope with sufficient ease are the next structural
experiments. Rig/body LBS deformation and cloth material coordinates
must be measured jointly; a different shade, a looser threshold or an
unverified body-normal substitution cannot be considered a fix.
