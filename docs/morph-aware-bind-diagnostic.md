# Identity-matched bind skeleton: independent candidate

**Scope:** optional source-pack joint endpoints plus a single per-character reconstruction of the bind skeleton. No new dependency, external request, raw weight or derived asset is committed. This is not a full deformation rig, certified cloth simulation, or commercial anatomy gate.

## Why

The previous real runtime computed FK and LBS from fixed neutral `jointBind` although the skin had already received GNM identity morph deltas. In a high-height/high-limb-length raised-arm pose, the pure upper-arm short-sleeve source ring moved near or behind the unchanged arm pivot. The underlying body skin crossed itself before cloth projection. Merely increasing a garment offset would hide, not repair, that shape/rig inconsistency.

Verified source: official Google GNM Body 4.0 archive SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, upstream source checkout `69a73d4e70c0daacdb2af9e71cc8e52260868781`, [GNM.joint_positions_bind_pose](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_xnp.py#L909-L927), [identity basis implementation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_common.py#L724-L760). We derive each endpoint using the same `morph_identity(model, name, 1.0)` already used for that skin endpoint, minus the same template joint identity-zero basis. No fitted or invented bone scale.

## Binary and runtime contract

- Keep schema `morphstage.gnm.v1`, existing chunk offsets, names, mesh counts, neutral bind and weights. Only append `joint_morph_<name>` float32 `[jointCount, 3]` deltas after existing masks. New `jointMorphs` manifest field is the entire existing morph name list in the same order. Old pack (neither marker nor prefixed chunks) still uses neutral bind. Partial, undeclared or malformed table is rejected in both loaders and validator; regenerate with verified official weights. Do not move pre-existing mask offsets when combining with optional optical-mask extensions.
- Skin and joint deltas use the existing signed morph coefficient convention (bipolar controls around .5, the other controls around zero). Pose/expression correctives are not additional joint identity weights. For identity-zero coefficients the bind bytes remain identical. Reconstruct one bind per character and use it for both FK and body/hair/garment LBS, fitted accessory attachment points, and collision joint transforms. Neutral pattern selection (sport/business face masks and lower-chiton anatomical sample membership) and neutral stance membership remain neutral, not recalculated against the fitted positions. The existing pose system's ROM/correctives and joint hierarchy are unchanged; no extra skeletal multiplier or double scaling.
- Old `gnm_body.glb` is still the neutral unconnected morph payload; Studio exports a static body; Blender exports evaluated scene geometry. Read [GLB contract](glb-export.md). No claim to a connected or animatable GLB rig. The new joint tables are runtime-only.
- The exported official joint PCA endpoints do not compensate for every locally authored body warp (e.g. geometric slouch, shoulder breadth or chest relief). These may need additional physically grounded treatment. Current LBS remains an approximation, not the full official GNM posed corrective rig.

## Measured diagnostic before implementation/adoption

Read-only actual official runtime skin and exact source candidate sport tee/shorts (PR14 `9112a3a4`, loaded in memory, not merged). Same vertex and triangle IDs, .36 s, zero wind/rain. For strict body intersection, test 152 pure-arm cuff-adjacent skin triangles against 454 non-neighboring mixed same-side shoulder/arm-support skin triangles. Exclude shared vertices and coplanar/boundary ambiguity. Count pairs with a strict segment/interior crossing, in either direction. This is an exact witness within the tested patch, not a whole-body collision certification.

| Shape / pose | Left pairs old → joint identity | Right |
|---|---:|---:|
| height .95, gender .95, weight .18, limb .95, orans | 36 → 0 | 29 → 0 |
| height .9, muscle .95, weight .85, shoulder .95, orans | 25 → 0 | 36 → 0 |
| neutral, default, short-heavy, both extreme raised cases at idle/walk and other tested orans | 0 → 0 | 0 → 0 |

Five profiles × idle/walk/pray_orans: 30 side/pose cases, no crossing in these candidate witness sets. Neutral identity bind and body bytes exact. Tall-feminine left cuff axis projection −0.75..27.71 mm → 104.40..132.85 mm, radius 57.31..168.23 → 35.37..90.65 mm. Right also restored. Official left upper-arm bind length 258.45 → 292.83 mm and upper-leg 409.90 → 526.72 mm for the tall profile, rather than retaining the normal-sized pivot.

Full existing Python collision evaluation (exact source pattern, unchanged solver/thresholds, bind override at FK and all LBS):

| Case | Legacy body/layer | True boundary distance shortage | Confirmed signed inside | Fixed front body-poke pixels |
|---|---|---:|---:|---:|
| tall feminine orans | pass → pass | 21 → 0 | 24 → 0 | 8 → 0 |
| broad muscular orans | pass → pass | 14 → 0 | 4 → 0 | 4 → 0 |
| default walk candidate | pass | 0 | 0 | 0 |
| short heavy walk | pass → pass | 12 → 14 | 4 → 4 | 0 → 0 |

All sport source/index digests unchanged; top/bottom retain 4/3 boundary loops; bottom boundary and front checks zero. Tall feminine top true minimum boundary distance 1.940 → 13.449 mm; broad muscular 5.328 → 11.670 mm. Short heavy improves minimum 3.005 → 3.222 mm but **two extra below-threshold samples** remain, a strict nonregression HOLD, not a pass. Signed witness uses unique oriented skin triangle interiors; ambiguous contacts remain ambiguous; 8 mm existing physical clearance not relaxed. Exact contact diagnostics must not be confused with the front raster metric.

## Acceptance still required

This branch is isolated from PR14 and face/eye candidates. Run fresh official pack generation/check, full unchanged existing test suite, Studio typecheck/Vitest/build, complete synthetic/actual joint endpoint tests and compatible old pack checks. Independently compare both runtimes' reconstructed bind (same coefficient and float32 rounding), actual body poses, footing/support, extreme sport coverage and the idle close collar/shoulder image. Review legacy procedural garments/accessories and dynamic route with the new fitted joints; never waive collision or source/coverage thresholds for them. The new body identity geometry does not establish whole-body self-intersection freedom, continuous drape, physiological scapular motion, foot swing clearance, or correct eye visibility. Do not treat this candidate as adopted without actual end-to-end verification.
