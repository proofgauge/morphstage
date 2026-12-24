# Real native facial grooming: medium-length control lifecycle and finite contact remain HOLD

Independent research branch based on formal combined source `26fa28bfa2ea4845596804f1d9ca45ed7f05ee8b`, original region algorithm `0ab25f57`, opt-in runtime `2f330a65`. Native facial groom, body, neutral semantic source, scalp Hair Curves, production schema and PR18 unmodified. Formal official local Body 4.0 pack SHA (body.bin) `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`. All 21 packed facial masks independently match the verified local official weights reader exactly. No data/texture/portrait uploaded. No paid package, no new asset, no production fallback or integration.

## One additional moderate condition (actual Blender 4.3.2 CPU, static athletic morph / idle t0)

Full native densities, same immutable source object and actual posed body/rest bytes in all cases. The existing nominal reference lengths are used for the full actual readback comparison, not a second finite contact test. Exactly ONE additional length configuration: brow 6→8mm, jaw beard 16→25mm, moustache 12→15mm, independently changed actual sRGB material colors. Extreme .10m jaw hair remains HOLD and is not tested or adopted. Existing legacy beard cards are absent when native facial controls are selected. Scalp not created or tested.

Actual region counts are the **formal current source** counts (different from older original 6315/567-curve source). All full 7342 native curves, 58,736 authored points, and all 624,070 evaluated positions/radii read back at this condition. Independent colors verified by actual Hair BSDF linear values. Same material IDs, source faces, barycentrics and root radii, same actual root positions. Canonical maximum root coordinate errors at medium: brow 0.157849µm, jaw 0.179936µm, moustache 0.167102µm. Existing old actual cornea roots/segments and oral control-segment centerline checks zero on all three regions.

### Critical same-frame length-update failure, verified

The actual `FacialRuntime.sync` preserved the native Object pointer and material binding in all regions, and the updated authored 8-point arrays exactly agree with re-running the verified source groom; actual evaluated native 85 arrays on those same objects **remain byte-identical to the old geometries**. Reference fresh creation before the edit passes the native knot readback. Repeating the exact same one additional condition with diagnostics confirms the failure; no alternate length sweep.

| region | updated 8-control arc ratio median | actual live evaluated85 arc ratio | maximum live actual knot mismatch |
|---|---:|---:|---:|
| brow (761) | 1.333333 | 1 | 2.603067mm |
| jaw (6022) | 1.562513 | 1 | 11.633579mm |
| moustache (559) | 1.250000 | 1 | 3.896109mm |

Actual radius bits remain same (intended); roots remain same (intended), color does update. **Do not call the live length-control geometry validated merely because data positions, object identity, count, roots and colors pass.** A finite comparison requires the matching current actual evaluated native shape.

One documented generic ID display-data refresh was attempted on the Curves data (`update_tag(refresh={"DATA"})`) before any further probe; Blender 4.3.2 returned RuntimeError “Curves is not compatible with the specified 'refresh' options”. Thus no fix or fallback is adopted, and the dependent ViewLayer update in that attempted sequence was not reached. A new genuine native runtime instance was then created at the **same** medium lengths/pose strictly as a diagnostic initial-creation comparison (all existing full actual cornea/oral preflight retained). It is not a fix for live updates and not silently substituted into production. That fresh native geometry has all evaluated control knots exactly matching the intended new controls, all evaluated radii bit-equal to the reference, same source IDs/barycentric/radius and root bits; actual evaluated arc measurements show:

| region | reference median arc mm | fresh medium median arc mm | actual fresh arc ratio median (full range) |
|---|---:|---:|---:|
| brows | 6.107972 | 8.144094 | 1.333332 (1.333292–1.333371) |
| jaw | 15.942870 | 24.913376 | 1.562553 (1.550515–1.584827) |
| moustache | 12.270364 | 15.337963 | 1.250000 (1.249975–1.250007) |

Therefore shape generation itself responds to nominal length when initially created. The live-update defect is observed in the tested Blender 4.3.2 same-time code path, not a claim about other Blender releases or every frame update. Their common geometry update helper only tags the ID; this is consistent with, but does not by itself prove, an internal native interpolation-cache invalidation issue. Official source references read 2026-12-25 JST: [Blender 4.3.2 RNA generic attribute updater](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_attribute.cc), [Curves data update/position accessors](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_curves.cc), [ID update_tag API](https://docs.blender.org/api/4.3/bpy.types.ID.html). Shared scalp update path was deliberately untested here; it warrants its own future probe rather than borrowing this conclusion.

## Actual fresh medium finite contact, fixed sample (no live fallback approval)

Populations are full native; strict geometry is independently audited on **141 predeclared roots only**. Before changing length, take 36/48/36 evenly rank-spaced source material IDs per region and up to 8 rank-spaced cap-boundary roots (edges with one admitted incident face), union deterministic coverage: 43 brow,54 jaw,44 moustache. Selection depends only on immutable neutral binding IDs/triangles, not contact or visual results. Exact three ID digests and sampled IDs in results JSON.

All sample native 85 points/radii read back on the actual fresh medium geometry and exact unchanged span tessellation readback. Include **all actual skin** triangles (63,496), conservative union sample AABB expanded by existing 24mm signed-BVH search plus maximum physical shaft radius and numeric guard, keeping 14,408 exact actual skin triangles (all omitted triangles at least one coordinate-separated outside that neighborhood). No restriction to just an assumed smooth head. Actual distinct cornea surface 1,536 faces and actual selected oral-surface 1,332 faces checked separately; **no root-radius exemption for either other surface**. Existing hardened 0.1µm uncertainty/numerical guard and strict skin 2r root exception preserved. Centerline/root-rounding remain fail-closed. Native curves remain eight controls; explicit tessellation readback is only the physical finite-span audit, not a renderer substitution. Existing old whole-region cornea/oral centerline probes stay mandatory, not a replacement for new physical skin results.

| new condition | sampled actual skin definite collision | skin radius span counts clear / uncertain / collide | hard skin HOLD | root HOLD |
|---|---:|---:|---:|---:|
| brows | 43 / 43 | 3410 / 1 / 163 | 43 | 17 |
| jaw | 54 / 54 | 4424 / 2 / 110 | 54 | 21 |
| moustache | 44 / 44 | 3530 / 1 / 146 | 44 | 24 |
| **all** | **141 / 141** | **11364 / 4 / 419** | **141** | **62** |

All definite and uncertain exposed finite-radius events are within **1mm from root**, none of the sampled rows has a mid-shaft finite collision/uncertainty. Worst finite overlaps eyebrow pool476 −43.4904µm at 0.087261mm, jaw2177 −43.0878µm @0.114316mm, moustache414 −49.8075µm @0.113150mm. One brow row has actual skin centerline crossing reported; 62 root status HOLD, 61 report a small source storage-crossing event. Shallow source emergence is a strong next research hypothesis, consistent with the prior authored facial tangent brush/lift logic, but this test measured location/clearance rather than independently estimating all actual root angles. No contact gate loosened to accept visible geometry.

Actual cornea finite-radius audit: all 141 rows, all 11,844 stored spans clear, 0 centerline intersection rows. Actual oral finite-radius audit: all 141 rows, all 11,844 spans clear, 0 centerline intersection rows. These separate surfaces are not a substitute for the failing actual skin test, and this is a sampled static condition, not full facial-groom clearance. No self-hair, eyelashes, mouth motion, body articulation, wind, cloth, arbitrary length/density/morph, quantitative art or production acceptance.

### Presence and color at this same condition

On the freshly created diagnostic runtime at the medium setting, turn just moustache off: its object and binding removed, other two pointers, all authored positions/radii and shader colors exactly retained. Re-enable the same moustache medium setting: new binding identity but deterministic identical material IDs, barycentrics, root/control/radius bits and shader color. Turn all three off: all facial native objects and states removed; no legacy fallback. This is a verified lifecycle/visibility exercise, **not a fix for the earlier stale live evaluated geometry**.

## Saved evidence and restrictions

Final actual measurement completion exit 0 on 2026-12-25 JST. First strict live-readback assertion stopped as intended on mismatch; second diagnostic reproduced it then stopped on unsupported DATA refresh; third caught the same unsupported operation, used fresh initial creation at the same medium condition, completed actual finite audit and lifecycle test. This is one additional medium setting, no length search or new geometry repair. Script `tests/diagnose_native_facial_midlength.py` with unchanged existing helper finite-radius and native readback modules. Aggregate, exact predeclared sample, live/direct/fresh readbacks, location, lifecycle and all 141 scalar row verdicts in `docs/native-facial-midlength-results.json`. No positions or source assets stored.

**HOLD.** Preserve the original opt-in candidate and its prior limited controls evidence but do not adopt this research as a full skin-clear or actual live length-update implementation. Two independent blockers: same-time evaluated native update is stale on this Blender/version path, and fresh medium facial hair fails true finite-radius skin contact at every chosen sample root. Need an independently verified actual native cache-safe update contract plus separate root emergence anatomy/finite contact improvement. Existing .10m extreme remains HOLD without retest. No full scalp or 120,000 hair changes.
