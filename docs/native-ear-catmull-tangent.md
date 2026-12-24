# Same-native Catmull scalp emergence: limited improvement, HOLD

**Research only.** Parent `11becbf60c8d6e15a69515ffa3f67b1dfc00514c`; same official formal pack/migrated sample digest 2f382b2b172afc23f1feb59e4cf5cbd35fe7395e0f03dea00bfcb518034c605d, same exact fixed 163 roots, same athletic idle t0 and nominal 0.10m. No different root pool, other actor/length, old 71-row corrections or modified contact thresholds. No production, main or PR18 integration.

## Candidate derivation (one, no search)

The preceding actual test proved the eight-control old sampled contact accepts all but finite-radius straight control continuity already collides 159/163; native interpolated geometry collides 158/163. 151 observed native collision witnesses occur exactly at 2r in the first native stored link. For an outward plane with center starting at h and a shaft center arclength 2r from the root, finite-radius clearance requires approximately 30 degrees of departure, not the original median 23.5-degree evaluated departure.

Using the actual posed source face, current root p, local unit normal n, actual first evaluated link d of length L and actual linearly interpolated evaluated shaft radius r_at_2r:

- The design target is r_at_2r + the existing 0.1µm uncertainty band and numeric guard + the same 1µm geometric design margin used in prior source-emergence research. The 2r exception is unchanged. Required angle is asin((target - h)/(2r)), h the signed actual root-to-source plane height.
- Only a measured definite first-link boundary overlap is eligible. No later-midshaft correction, fitted thresholds or row-by-row search. Require the target source-plane projection strictly inside its actual finite triangle; edge, degenerate or uncertain geometry stays HOLD.
- Preserve the root's native first-link azimuth and length, and change its direction to the single required angle.
- At t=1/12, the standard duplicated-endpoint uniform cubic's coefficient on the first internal authored control P1 is A=0.5*(t + 4t² - 3t³). This follows directly from the ordinary Catmull-Rom cubic and the observed Blender 4.3.2 evaluated parameterization ([official source](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/curve_catmull_rom.cc), read 2026-12-25 JST). Use the **actual** measured native first link d, not an assumed spline position. In exact arithmetic choose the unique inverse correction delta P1=(target_link-d)/A. Store P1 once in float32. Do not modify root or other six internal/tip controls.
- Build the actual same eight-control native Hair Curves object and read the actual 85 evaluated points/radii. Retain only the unchanged older shape constraints: root and other seven original control positions byte-identical, all radii exact, no collapsed link, 0.75mm maximum first internal knot movement, maximum 8mm total change, 0.98–1.02 total arc ratio, no turn grows >12°, total turns bounded by 1.25×old+10°, root departure ≤60° and +30° maximum, the existing local curvature bound, and first-link length difference ≤0.1µm. Same 8-control true triangle/legacy checks stay clear; no component of legacy 85-point contact counts may regress. Failed rows remain original; no silent modification or second trial. Evaluated shaft from original knot 3 onwards must stay byte-identical.
- The final guarded candidate remains native **Catmull-Rom**, not rendered POLY. Its evaluation was also independently read back as exact POLY for finite tessellated span auditing only. All 163 rows, including unchanged rows, are reapplied to the existing hard continuous finite-radius and legacy contact gates. Nothing from previous contact tests transfers as a pass.

## Actual measured run (Blender 4.3.2, 2026-12-25 JST)

First inline launch had a syntax-only error before any geometry evaluation. Corrected the closing parenthesis, compiled the source, and executed the single candidate once. Successful measured run exit 0. Standalone entry `tests/diagnose_native_ear_catmull_tangent.py`, exact scalar evidence `docs/native-ear-catmull-tangent-results.json` (no source positions or upstream assets).

Of 163 rows, 151 qualify by the original first-link 2r collision witness; 149 deterministic proposals, 2 source-face edge HOLD. Seven other rows do not have the 2r boundary strictly in the first evaluated link; five have no eligible first link boundary collision. All 149 proposals passed the unchanged actual native shape and no-old-contact-regression checks. Roots, all eight and 85 evaluated radius arrays, and the other seven original controls are bit-identical; unchanged rows are completely bit-identical. This is not a geometric or old-gate acceptance by itself.

| actual measured 149 retained proposals | range |
| --- | --- |
| prescribed source-plane angle | 30.7183–31.5012° |
| evaluated first-link departure | 30.7212–31.5018° |
| authored first-knot displacement | 0.06040–0.65875mm |
| native arc ratio | 0.998351–1.001610 |
| maximum newly added turn | 4.41691° |
| added root angle | 1.25494–10.91923° |
| first evaluated link length difference | max 0.095516µm |

### Full fixed sample, before → after

| stratum | radius-clear | definite radius collision rows | hard HOLD | old dense fail rows |
|---|---:|---:|---:|---:|
| all 163 | 4 → 152 | 158 → 10 | 161 → 90 | 138 → 99 |
| stable 94 | 3 → 86 | 91 → 8 | 93 → 56 | 80 → 56 |
| relocated 69 | 1 → 66 | 67 → 2 | 68 → 34 | 58 → 43 |
| historical retained 65 | 1 → 60 | 64 → 5 | 64 → 39 | 61 → 52 |
| new boundary 45 | 3 → 39 | 42 → 6 | 44 → 24 | 29 → 9 |

One radius uncertainty remains. Native exposed radius span clear/uncertain/collision counts 13502/1/181 → 13659/1/24. The 149 changed rows have **148 entirely radius-clear and only one residual collision row**, pool 610, holding its four pre-existing middle-shaft events in original interval 3: since actual evaluated coordinates after original knot 3 are unchanged byte-for-byte, these events were intentionally not repaired. Within that stratum the old dense gate still fails 89 rows and the hard root/continuous gate 78. The 14 untouched rows contain 4 radius-clear, 9 definite collision and 1 uncertain-only, and 12 hard HOLD. Total actual root HOLD remains 83 rows (50 stable/33 relocated), as root location/rounding has not been changed. The final aggregate old dense event counts [negative dense, ray, radius, legacy proxy, bad departure] are [14,6,74,121,0].

**Do not adopt.** This is substantive localized improvement in actual tessellated finite-radius clearance while retaining the native smoothing, unchanged strand count, same root attachment and every legacy guard. It is not 100-point visual, actual contact or engineering approval. Residual root rounding, unchanged rows' proximal contacts, pool 610's later contacts, old nearest-normal/dense veto and complete groom/time/morph/length/self/body/cloth contacts are unresolved. No rendering/art score or full 120,000-strand claim. Root exception remains exactly 2r. Strict results remain HOLD; no automatic production changes, no repeated coefficient fitting.
