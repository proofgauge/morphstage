# Narrow binary32 dot-rounding steering experiment — HOLD
Date 2026-12-25 JST. Parent evidence `e5872bb0e891c1defbb2b458e8a0a8c243b8a931` rejected the broad .10→min(.10,-inward) steering change. This one separate candidate was likewise **rejected**; no coefficient sweeps or further variants. The original rest-comb runtime blob `9655b44712d5bd9b54c1281d2097cb177bfc8c9f` and previous two-ID/broad experiment remain unchanged. New research helper `bdf53ee0d6950d13f292d91c66075086e6265dbc`, no default import. No main or PR18 update.

## Definition and numerical scope
For two independently rounded unit-scale vectors, component rounding to binary32 gives a direct input dot-error bound (2u+u²)||x||||y||, using Cauchy–Schwarz (u=2⁻²⁴). A simple binary32 dot with three products and two adds contributes at most γ5(1+u)²||x||||y||, γ5=5u/(1−5u). Use the fixed conservative bound with product norm cap (1.000001)² and 16 binary64 eps extra:
B = ((2u+u²)+γ5(1+u)²)(1.000001)²+16 eps64 = 4.1723347934387844e-7.
Actual source uses binary64 dot operations on stored posed geometry/float32 normals. This is a direct unit-vector representation/arithmetic scale, **not** a proof of the preceding computed normal's geometry or nearest-vertex selection, and values inside the band are not all proven artifacts. The caller's existing inward=dot(desired,normal), projected=desired−n*inward and prevent predicate remain exactly as source. For prevent true **only** with -B<inward<0, put t=−inward/B and replace the fixed .10 multiplier by .10*t²*(3−2t). Zero and outer boundary continuous for fixed other input/predicate; the old gap-threshold and spatial nearest-normal discontinuities are not asserted removed. The exact old response is computed first, copied unchanged outside the band; actual calls verify outside branch float64 bits against the original expression for all 2,463×21×4 inputs in the trial. No geometry, contact condition, radius, root exception, threshold, or nominal ideal length changed. No fake pore. Source-relative boundary and near-zero tests: synthetic -B edge jump0, zero limit at −1e−12 difference1.7233e−12, and exact outside bits. The previously observed -2.8587698875e−9 near-zero inward yields normal response .0000140195 instead of .0995037. Actual within-band desired norms <=1.0000000000000002 and normal norms <=1.0000001205788018. Unit-input model guard fails closed.
 
## Exact actual all-guide run
Same authorized official pack, body.bin SHA256 562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf; exact same four athletic walk poses and 35mm scalp controls, source body digests in test, Blender4.3.2 CPU1 exit0. No raw assets uploaded. Old guide metric scalars exactly equal the prior experiment for all four frames (apart from wall-clock duration; new trace added). This candidate preserves the original source response outside the band at each respective **actual call**; later geometry and inputs may differ after a modified earlier step:
| Frame | Old prevention events | Old in band | New prevention events | New in band | Guides changed | same-knot +12° exceeded |
|---|---:|---:|---:|---:|---:|---:|
|0|29154|1186|29297|1806|1146|912|
|1|29145|1176|29273|1834|1136|890|
|2|29153|1177|29321|1854|1138|899|
|3|29146|1181|29283|1773|1141|899|

All old and new discrete guide arc/contact gates pass, zero negative local gaps and repairs. Actual same old min signed margin ~174.8µm, no new tolerance slot; nominal guide arcs maintained. 1,197 distinct guides changed in some frame; maximum +63.6885° same-index spatial bend, even though changed steering inputs lie in the tiny band. The additional same-index shape threshold is an experimental comparison, not the production gate. Per-guide max sampled temporal metrics:
| Measure | Old p95 | New p95 | Old max | New max |
|---|---:|---:|---:|---:|
| local step (mm) | .748723 | .842324 | 7.540045 | 8.008138 |
| angular rate (deg/s) | 836.968 | 867.817 | 1493.894 | 1534.123 |
| second difference (mm/s²) | 622.679 | 787.227 | 5682.048 | 4613.453 |
| reversal min adjacent step (mm) | .495753 | .646302 | 4.932290 | 1.379418 |

Worst individual local step increase +8.007855mm guide22389; worst angular increase +1533.861431°/s guide22365. The two extreme old reversals may improve but the general temporal distribution is worse. No speed improvement claim: measured old total27.970s/new28.939s, shared host load variable, not a benchmark.

## Stratified actual-native child evidence
Same predeclared ranking/hash/group rule and strict helper as parent all-guide audit. In addition, retain all three broad-candidate previously flagged IDs 96692,39763,78161, regardless of current outcomes. This gives 42 unique child IDs (18 worst; 8 changed hash; 12 independent hash; 2 original; 3 prior broad witnesses, one overlap), ordered digest 755884451e74a1d6a689d1a6984231a119ac1da3b819377d2696014999fbf4dd. Rules locked before contact, full pool not tested.
All 168 strand-frame comparisons actual 8→85 evaluated readback using the previous persistent native refresh. Root/radius bits unchanged, canonical root worst .144883µm, same object resources, old gates pass all frames, zero sampled centerline intersection spans and ocular/oral nonsafe spans. All strict old/new finite results held separately: 166/168 strict HOLD both, 89 root HOLD both, 175 definite and 1 uncertain span both. Equal counts do not imply equal severity:
* Child ID101608 (changed hash, not selected by verdict) actual finite span1 worsens on all 4 frames: old/new depths [−9.8856/−10.0327, −9.8803/−10.0327, −9.8882/−10.0323, −9.8914/−10.0351] µm. This is definite contact depth worsening ~.144–.152µm, not a new near-zero status. Four fail-closed flags.
* Worst temporal child ID70245 at frames2/3 arc ratios .971490/.971483 violate prior [.98,1.02] experimental shape bound (raw old gates still pass); 2 shape failures.
* All sampled max step 6.416549→7.025017mm (worse); independent hash maximal local angular rate195.3128→244.3092°/s (worse). Original two-child maximal step .719010→.021338mm improves **only those two**, still8/8 strict HOLD. Broad previously flagged three IDs preserve all recorded aggregate metrics in this narrow experiment; not a claim of universal clearance.
Per-frame complete scalar JSON and group summary stored adjacent. No finite gate rewritten. No full60k/120k safety, continuous temporal collision, aesthetic or production claim.

## Decision
HOLD, reject. Both broad and narrow memoryless responses have actual counterexamples. Even limited steering changes propagate through the iterative nearest vertex/normal branch choices. Further work requires separate root-cause evidence about those decisions and a redesigned contract, not coefficient hunting. No other candidate built, no raw geometry uploaded, no charge.
