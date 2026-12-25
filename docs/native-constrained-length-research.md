# Fixed-source old-length scalp trajectories — rejected research, 2026-12-25

**HOLD: do not integrate.** Existing static root allocation experiment `a4da4b32ca6ea5b45cf04e539c1be48610ef3548` is held separately. This is one additional numerical candidate, no production imports, no root redistribution, no new assets, packages, CI/workflow, PR18 or main changes. No charge. It does not supersede the earlier strict follicle-opening or skin-contact HOLDs.

## Contract

The previous authentic GNM semantic scalp allocation fixed the original 120,000 IDs and radii, retained 104,349 old source faces/roots and redistributed 15,651 at rest (ear 4,555, forehead/face 2,635, additional density gradient 8,461). The fixed new source topology, face order, source-triangle IDs, barycentrics, guide-map, hairline fade and root positions are identical in this experiment (binding SHA-256 `db87c116de298bc05fbf53c211cd97ac27df579578eefc6028e19b092d43ecda`). No further root changes. Native short_textured, density 1.0, nominal 35 mm, hair #1e1510, authentic formal body pack and original Blender material (Coat 0). Athletic walk frames 0,1,2,3 at 24 fps, not a full gait cycle.

The source for each per-ID length is the original actual native Blender t0 Spline Length field, not a newly chosen uniform length. The old length distribution (not the nominal UI length) was 6.6624–47.4470 mm, median 32.7216 mm. This is an engineering preservation constraint, not a medical or cosmetic target. Existing regional-density and scalp-boundary reference research is unchanged and documented in the parent. No new density, biological size, hair radius, root position or colour assumption.

Actual field verified independently on 12 old/12 new-layout curves with the pinned Blender 4.3.2 native 85-point readback; maximum native spline length vs explicit float64 sum difference 0.01249 and 0.00617 μm respectively, endpoint and radius bits identical. Source: Blender 4.3 Spline Length documentation, https://docs.blender.org/manual/en/4.3/modeling/geometry_nodes/curve/read/spline_length.html and Blender v4.3.2 source https://github.com/blender/blender/blob/v4.3.2/source/blender/nodes/geometry/nodes/node_geo_input_spline_length.cc (official source blob ec45cdf91460184bda99a93acfa8d9843a8dbf80, read 2026-12-25). Current geometry uses no network.

For each ID freeze the original t0 actual native arc and the union of native and 8-control arc ratio violations outside [.98,1.02] in the unscaled new allocation. This freezes 15,169 children (7 retained, 4,393 ear, 2,629 face, 8,140 density); 104,831 whole control paths are explicitly untouched at **each same frame**. There is no per-frame reselection or parameter search.

Rebuild each entire selected trajectory from the exact same new material root. Start with the existing child first-chord direction. Use the original 21-step rest-comb transport, gravity, wind, surface steering and two correction iterations. Existing guide clearance random field is barycentrically interpolated at that root; no new stochastic parameter. Each step has length L/21, L being that ID's frozen old native arc. Keep every third point, producing eight controls across the entire rebuilt trajectory. This is not tip deletion, shortening by an arbitrary factor, nor scaling points toward skin. Existing three-pass control radius+80 μm correction is unchanged and applies only to the new non-root controls; then all control points undergo the original local gate. Mathematical integral and Blender interpolation are separate quantities: equal arc of the 21-step polyline is not proof of equal actual Catmull-Rom arc. The numerical candidate was selected once with no additional tuning.

## Actual results (Blender 4.3.2 CPU, exit 0)

| frame | real native arc ratio outside +/-2% (120,000) | control arc ratio outside +/-2% | maximum material root error, μm |
|---|---:|---:|---:|
| 0 | 160 | 211 | 0.200844 |
| 1 | 229 | 281 | 0.198315 |
| 2 | 273 | 326 | 0.202669 |
| 3 | 231 | 281 | 0.200740 |

Unscaled new-layout t0 failures were 15,163 native and 15,164 control. Thus native t0 within band rises from 104,837 to 119,840. This comparison uses a single frozen t0 reference; later frames compare to the same reference and include inherited temporal changes in untouched hairs. It is not a claim that the 273 failures at frame 2 are all newly introduced; 105 are in retained-root stratum. No complete old t1–3 120k native comparison was evaluated.

21-step internal mathematical arc ratios across four frame batches stay within about 1.1e-13 of 1.0; no non-root control required the existing radius+80 μm positional repair. All 840,000 non-root controls were near queried head geometry per frame; old approximate inside/radius-gap counts zero. This is not finite triangle clearance. At t0 candidate old-reference turns greater than 12° count 4,574, and compared to unscaled same-frame shape 3,994. All 120,000 actual root endpoint and radius bits matched expected, frozen root-map hash matched, all unselected controls matched same-frame baseline bits, same object's live refresh used in later frames and actual evaluated native material colour unchanged. Canonical barycentric material root error max 0.203 μm, motion residual max 0.348 μm. Exact rounded source-plane incidence is not implied by this tolerance.

### Strict finite curvature/skin test

The prior 34 fixed actual child IDs (six each from ear, face, density, retained boundary, retained interior, plus four earlier fixed IDs; 20 selected) were locked before four frames. Each actual Blender native 85-point curve is independently read back and tested under unchanged hardened finite radius / source-plane root / centreline / oral/cornea rules, with same frozen root map and 2r boundary, canonical 0.5 μm test, and fail-closed unknowns. Report shape and contact separately. No root aperture extension, proxy override, or claim of 120,000 finite contacts.

| actual sample, 34 × 4 | unscaled | equal-step new trajectory |
|---|---:|---:|
| HOLD strand-frames | 136 | 134 |
| definite radius-collision spans | 140 | 137 |
| uncertain radius spans | 0 | 3 |
| source root HOLD strand-frames | 71 | 71 |
| post-root strict centreline hit spans | 0 | 0 |
| oral/cornea nonsafe | 0 | 0 |
| worse according to comparison | — | 16/136 |
| selected 20 child max interframe step | 0.1311 mm | 0.5279 mm |
| selected 20 child max angular change | 78.60°/s | 397.15°/s |

Among selected children, 78/80 still HOLD, versus all 80 unscaled. Every sampled length/control ratio was within the frozen band and shape flag count was 0 relative to the unscaled local shape contracts; this small selected sample does not erase the full arc/turn failures. The temporal increases and sixteen worsened comparisons alone prohibit adoption. The final all-four-frame summary is captured; terminal output capped detailed frame 1/2 rows, so only complete detailed frame 0 and 3 scalar records are saved here. No interpolated/fabricated measurements. To recheck, capture stdout into a private file before parsing.

### Matched actual three-view inspection

Six actual CPU Cycles renders: unscaled and constrained, front, profile, rear, same actual source body/pose, both full 120k native strands, exact render material and camera/lighting, 900x900 virtual size 522x486 crop, 16 samples, fixed seed 47, no denoise. All six were individually inspected at their native crop dimensions. Both show ear helix and concha unobstructed without the previous prominent ear spikes, soft hairline taper and rear boundary, with almost the same silhouette. Constrained profile/rear texture is denser and still uniform; front shows no convincing natural improvement. Fleece/cap shape and noisy coarse reflections remain. No real motion depiction or human art acceptance; no independent two-reviewer score. Physical and visual HOLD. Six rendered images and the local scalar contract are kept in the authorized private execution environment; only hashes/measurements are public.

Worst remaining faults, worst first:
1. Strict finite hair/skin clearance still fails, including genuine overlaps plus separate exact root rounding/source HOLD; selected candidate introduces worse cases.
2. Interframe shape motion increases substantially in selected hairs, and actual discrete native length is not invariant for all 120k. The analytical internal equal-step proof is insufficient as a renderer constraint.
3. Hair is still a largely uniform cap/fleece with weak strand clumping/reflectance detail. Clear ears and hairline do not make the surface photorealistic.

No wall-clock development time was captured reliably, so it is not estimated. Recorded individual rendering durations (seconds): unscaled profile 13.39, rear 16.17; constrained front13.93, profile20.42, rear20.95; the unscaled-front stopwatch line was not retained. Two measurement processes completed exit 0. Exit 0 means evidence was generated, not quality pass.

## Reproduction

Use the existing authorized official formal pack; verify body.bin SHA-256 `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`, matching official GNM source NPZ SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`. No raw files uploaded or substituted. 52 unchanged PR18 source files were matched to fixed `34852fe00aba4349f7dcf2271cda7858a62fae16` during execution; existing research modules only.

```sh
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/verify_native_spline_length_field.py -- FORMAL_PACK
blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/render_native_constrained_length_research.py -- FORMAL_PACK PRIVATE_OUTPUT
# Use the actual newly generated contract's SHA256 and check its individual numeric-array digests.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/audit_native_constrained_length_contact.py -- FORMAL_PACK PRIVATE_OUTPUT/length_contract.npz EXPECTED_SHA256 > PRIVATE_CONTACT_LOG
```

The prior same-run locked scalar contract SHA-256 is `12a4935b31d552b4d0aab7842c3b17b792eaa53fc2e900c2158deb3a1d24a6a5`. Individual numeric-array digests, all full-frame results, intact sample aggregate, selected/stratified IDs, captured detailed frame records and matching image hashes are in [native-constrained-length-evidence.json](native-constrained-length-evidence.json). All images, source assets and private target values remain local. No new deps. This is explicitly a rejected single experiment, not a claim that old unscaled root allocation is released or safe.
