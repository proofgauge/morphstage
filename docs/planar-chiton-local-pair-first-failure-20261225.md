# Local two-leg bend trajectory: first material gate failure at step 8 (2026-12-25)

The [distributed rectangular material](planar-chiton-distributed-folds-20261225.md) reran with exact ten-gate static PASS. The [local projected curvature candidate](planar-chiton-local-inextensible-early-20261225.md) had passed five actual early gravity steps. The continued exact fixed solver advanced to step 8 at 0.0666667 s; **first completed internal gate failure is the additional 0.1% total-area condition alone.** All nine other full gates passed. The diagnostic intentionally stopped at that first failure, before wind begins. No full .5 s or gait acceptance.

| Gate | Actual step8 |
|---|---:|
| Old proxy pokes = 0 | **0** |
| Old proxy whole-source retention >=95% | **98.8941%** |
| True edge ratio [0.92,1.08] | **.9221224–1.0477754** (zero failures) |
| True individual face-area ratio [.92,1.08] | **.9226983–1.0720075** (zero failures) |
| Total area ratio within 0.1% | **1.001299984 FAIL (+0.1300%)** |
| Original old body samples V/E/F, actual body/self/all other garments overlap | **all 0** |
| Actual sampled 8mm body/6mm others margin | **all 0** |
| Original 40 cut point support displacement | **0 mm** |
| True old-confirmed source normal rays | **8,317/8,388 = 99.1536%** |
| Five exact actual view coverage | **100% (5,714/5,714)** |

Local actual bend energy .020279131 J initial → .009106353 J, no physical coefficient change. At step 8, 21 accepted/27 rejected bend groups and pair tangent residual 9.66e−16, finite pair retraction error 6.91e−7. The original first-step severe raw compression is removed; no gate has been changed.

## Exact phase evidence

At first failing step, gravity prediction already generated true edge min .902450 (two compressed edges), true face area min .905769/max1.083594 (four failures), aggregate area 1.005642534. This is **before** bending and body collision. After the first edge and local bending projections, aggregate area 1.005410633; the fixed local pair correction never creates/worsens a gate violation by its own accepted trial and progressively repairs energy. By iteration3 true edges pass; by iteration6 all actual face ratios pass. By iteration8 both pass and total area falls to 1.001299987 in float64 (final float32 1.001299984), insufficient to reach the existing tight .001 limit. All contact/support phases identical to immediately preceding bend fields: actual contact zero. The full 25 observed stage scalar records are retained in the JSON. This changes the failure mechanism compared with initial sharp folds: the finite gravity/membrane area coupling, not the previous uncontrolled short-edge bending correction, is now the observed remaining first limiting gate.

The 0.1% aggregate area limit is a deliberately strict additional material limit introduced in the new initial diagnostic, not an unrelated old production threshold, and remains binding. Do not quietly relax it to pass. The true individual material and contact passes are valuable but not trajectory acceptance.

## Evidence and limitations

[Retained scalar failure evidence](planar-chiton-local-pair-first-failure-results-20261225.json) contains actual failure checkpoint including all 25 observed phase rows. The raw full intermediate process log was lost on runtime/environment context reset after observed completion; it is not falsely claimed complete. The prior separate exact five-step source/complete evidence remain in their own commit. This document records observed first-failure values and complete observed step8 phase table from the actual tool output. The diagnostic definition was recovered from the two previously verified source blobs (identical dynamic body length 26,522 and transformation operations, including the corrected `quant` import), plus source-hash-checking loader. Future rerun can replace partial intermediate evidence with the full logs, not rewrite this result.

Run `tools/diagnose_planar_chiton_local_pair_trajectory.py` next to `tools/diagnose_planar_chiton_distributed_folds.py` on the exact verified official fixture, Blender 4.3.2 CPU offline. It checks the input diagnostic Git blob, fixed source fixture and official manifest and stops at any first completed material failure. No raw geometry or image transferred, no main/production/dependency/workflow changes.

The next distinct candidate should constrain aggregate actual material area during the gravity/membrane solve while simultaneously retaining true edge, individual face, contact and coverage limits, not by changing rest or adding a permanent skin tether. A single mass-weighted aggregate area inequality has an analytically computable gradient (sum of actual triangle area gradients) and a cheap scalar multiplier; it is an inextensible-area experimental constraint, not calibrated linen or confirmed motion. No later gait claim before the full coherent physics pass.
