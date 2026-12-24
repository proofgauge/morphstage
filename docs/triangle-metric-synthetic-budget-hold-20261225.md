# Simultaneous triangle metric membrane: synthetic numerical pass, finite CPU HOLD (2026-12-25)

One independent physical material alternative, not another sequential edge stiffness adjustment. No real GNM was loaded or evaluated by this run. The planned full synthetic zero/pulse pair had a strict combined 30 s wall limit. It stopped at **30.023 s** before completing pulse prefix; **HOLD**, no real fixture or gait attempted.

## Method and independent oracle

8×12 numerical sheet (96v / 154 triangles), true flat continuous material 0.35×.55 m, area .1925 m², mass .03465 kg at .18 kg/m², exactly isometric 40° alternating initial folds and eight fixed upper supports. This is numerical geometry, not a historical garment or substitute GNM. F = Ds Dm⁻¹, closest 3×2 orthonormal frame via SVD U Vᵀ. Corotated triangle energy .5 K A0 ||F−R||², K=500 N/m, dimensional membrane energy J. Local triangle metric projection and **one coupled implicit SPD membrane system across all triangles**, M/dt² + Σ K A0 coeff coeffᵀ. Cached global inverse computed once (small synthetic demonstration); old independent local-pair flat-bend, active-area and synthetic analytic plane contact in subsequent fixed 8-sweep operator split. It is not a coupled implicit contact KKT or measured linen model.

| Analytic/independent check | Actual |
|---|---:|
| True 2% uniform longitudinal affine strain expected force | 3.5 N |
| Computed actual uniform traction | 3.499999999999926 N |
| Expected/computed actual membrane energy | .019250000000000003 / .01924999999999965 J |
| Independent finite-difference gradient max error | 8.82e−10 N |
| Flat metric / rigid rotation/translation invariance | pass |
| Cached 88×88 free scalar matrix, 61,952 bytes | SPD residual 2.67e−15 |
| Actual matrix factorization wall | .0076504 s |
| Independent direct dense solve, local pair and active area SVD oracles | pass |
| Synthetic plane deliberate 2mm penetration correction | pass, one actual projection |

Analytic plane z=.045m margin8mm, exactly known synthetic collision witness; actual dynamic sheet stays separated so this is not evidence of moving-body contact. Self/plane BVH overlap sampled on authored frames, actual material gates checked each internal state. Same gravity, 120 Hz, eight implicit iterations and eight existing bend/area/contact sweeps, same 2 m/s 40° pulse schedule. No numerical threshold relaxed; added total area tighter 0.1% remains enforced.

## Bounded observed dynamic result

All 61 internal states of the **zero-wind .5 s arm**, including 13 authored frames, passed material and synthetic plane/self/support gates. Final edge .990790493–1.009142959, face areas .992822910–1.007730483, total .999952549, support displacement0, self/plane overlap0, minimum plane distance .027899m (well over 8mm). No contacts projected during this zero sequence. The pulse arm started from identical state; all observed authored frames through step15 were exactly equal to zero prefix and passed gates. Combined declared wall budget 30 s exhausted before wind ramp. No wind response measurement, no pulse completion, no real coverage gate claim, no GNM or gait. The source checks this budget before every internal step, so observed exit wall 30.023s includes the small last completed step after prior check. Performance is a concurrent-lab wall measurement; the .00765s SPD setup result alone does not establish total solver throughput. **No repeat/tuning of this Python material solver or budget increase** under this work.

[Complete available observed frames and oracle evidence](triangle-metric-synthetic-budget-hold-results-20261225.json) and `tools/diagnose_triangle_metric_synthetic.py` preserve the one actual run, 17 authored records (13 zero, 4 prefix pulse). A successful process exit is not a pass; explicit final gate false. No raw mesh, paid dependency, production, main or workflow changes.

## Next higher-quality production CPU reference, not another local solver loop

The analytic result and controlled material response are useful numerical evidence, but full Python split solver did not meet the finite budget. The next **separate compiled reference**, if authorized, should use the existing Blender 4.3.2 native Cloth solver with truly flat two-dimensional sewn rectangular material and actual GNM collision. The prior native reference used the non-planar old crop's rest lengths and failed the actual strain gate; that is **not** approval of native Cloth. Distinct flat sewn panels avoid that material mistake.

Installed Blender 4.3.2 RNA checked read-only: `rest_shape_key` sets spring reference lengths, `use_dynamic_mesh` controls rest deformations, `use_sewing_springs` joins loose edges, `sewing_force_max`, pin vertex group, angular bend, quality steps, self collision and collision distance/iterations all present. [Official ClothSettings API](https://docs.blender.org/api/4.3/bpy.types.ClothSettings.html), [Blender 4.3 Shape manual](https://docs.blender.org/manual/nl/4.3/physics/cloth/settings/shape.html) indexed source; installed property descriptions separately verified. Keep dynamic rest update disabled, rest from unwrapped separate 2D panels, never the shaped body envelope. Native mass parameter is per-vertex; its physical mass distribution must be explicitly audited, not represented as exact area mass. First fixed actual two-panel sewn reference preserves true panel dimensions and total mass and prior cut supports for controlled comparison. Existing native quality/collision settings and single authored zero/pulse configuration reused, actual body/other/self plus seam/true per-edge/face and complete old source/normal/view gates. Budget capped; no retuning if it fails. Full continuous shoulder/waist attachment, actual moving body, wind, gait and film appearance only after coherent material/contact proof; root's prior static witness is still a tube-like cropped diagnostic, not a whole garment.
