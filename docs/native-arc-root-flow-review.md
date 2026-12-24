# Actual nominal-length response, root arithmetic, and bounded hairline review (HOLD)

2026-12-25 JST. Source-only, no production or contact changes. This comparison uses the **fresh ear-exclusion CDF pool**, not the separate stable-root migration at 14a4b1d4. Official local source verified, actual formal combined body.bin SHA-256 562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf. No source mesh, actual native root coordinate, photograph, texture, PNG or renderer data published.

## Actual static native-control arc evidence

The private diagnostic built two fresh GnmScene actors, same athletic idle at t=0, exact cap admission, eye/body/pose, camera/lighting. B density 1.0, nominal scalp .035m, color #332211; C density .5, nominal .070m, color #785332. Both real Blender Hair Curves, B120k / C60k scalp, actual 8 stored positions per curve, root checks relative to material barycentrics max 2.3283064365e-10m each. These are independent **seven-chord control polygon lengths**, not the length of a smoothed 85-point evaluated strand/polyline or visible silhouette. Nominal guide controls allow existing random/style/edge taper, wrap, repair, sampling and shaft direction differences; not every strand equals the number entered.

All values in millimetres; from actual Blender native position buffer readback, percentile columns min/p10/p50/p90/max:

| Region, nominal | B actual arc | C actual arc |
|---|---|---|
| scalp 35→70 | 6.587 / 25.346 / 32.872 / 39.528 / 47.877 | 15.176 / 50.618 / 66.058 / 80.850 / 92.893 |
| brows 6→8 (761) | 4.687 / 5.279 / 6.108 / 6.992 / 7.813 | 6.249 / 7.039 / 8.144 / 9.322 / 10.418 |
| jaw 6→16 (6,022) | 4.482 / 5.244 / 5.977 / 6.771 / 7.758 | 11.952 / 13.982 / 15.943 / 18.057 / 20.688 |
| moustache 9→absent (559→0) | 2.008 / 7.864 / 9.203 / 10.335 / 11.695 | absent |

The scalp root-to-tip chord median is 32.166→58.092mm; the arc changes more than the chord, consistent with wrapping and/or curvature, no claim of actual curl model. Shared scalp prefix actual per-row arc ratio p10/p50/p90=1.90612/2.01975/2.11927. Brow 1.33332/1.33333/1.33334, jaw 2.66641/2.66669/2.66738. Existing facial source bindings recreated at density1 returned identical cap/faces/ID/barycentric/radius bytes for brow/jaw; B/C *native* face root-bit equality itself was not measured. Source scalp hashed prefix ID equality was explicitly checked at native readback.

**The native scalp root bits are NOT all equal:** actual 59,753/60,000 equal, 247 unequal, despite both root error maxima above. Numerical differences are tiny, but a reporting tolerance is not exact material-root identity. This is separate from stable migration's fixed-length actual root bit result and stricter rational source-plane HOLD. No tolerance loosened.

Visual observation from matched 900×900 front renders (CPU 32 samples). C beard clearly longer, moustache absent and selected hair color changed; scalp looks similar in silhouette despite approximately doubled arc, flattened/helmet-like close cap, hard edge on forehead, a few visibly longer adjacent-scalp flyaways at ear top. Density/color changed simultaneously, so do not infer isolated aesthetic effects of length from this pair. Real native hair length response is demonstrated; natural varied hairstyle and realistic material are not.

## Exact arithmetic investigation (no native/child-path contact rerun)

Read exact combined implementation hair_rest_comb.py Git blob 9655b44712d5bd9b54c1281d2097cb177bfc8c9f and hair_strands.py blob 1252b498e9137e3ad2f519e4aff73f4fd60bc5d6. Separate source-only reconstruction of 2,131 actual guides at the same scene and source, lengths and hashed prefix, no native geometry, contact verdict, child-strand construction or render. Repeat exact B and C production-sized contraction batches for the first 60k rows (including B's full block vs C's last partial block). Both scenes' actual posed/rest bits agree. Ear-filtered cap/faces/source root triangles/barycentric/IDs/radii prefix identical.

The existing divergence fallback is used when interpolating steeply separating guides could cut across the scalp. It builds a dominant guide plus a root-space offset. For its first control (fade=1), float32 evaluates dg + (direct_root − dg) × 1; subtraction/addition can round differently from direct root although algebraically they coincide. The final existing points[0] is taken from that possibly recomputed root. Divergence predicate depends on paths, hence on length.

Independent exact originating Blender 4.3.2 bundled NumPy2.2.4/Python3.13 source replay (same short_textured style, wind zero, 21 internal guide steps both, guide-only .035=5.746s / .070=3.001s observed):
- Direct einsum root expression across B/C prefix: 0 bit mismatches.
- Divergent rows B19,358 / C44,799, differences in branch flags25,441, sub/add-roundoff-vulnerable rows641.
- Existing fallback branch expression: exactly **247** bit mismatches (= independently observed native actual 247), all on a branch flag difference, 0 without flag difference. Max coordinate-vector difference 2.3283064365e-10m. 238 mismatches in identical full-batch portion, 9 in last partial; batch size alone is not the cause.

An earlier source-only NumPy2.5.5 replay yielded 345 potential branch differences, not 247; differing numerical environments must never be reported as the same native evidence. Originating Blender environment and scene were required for exact count reproduction.

Minimal next research *hypothesis, not implemented*: copy direct barycentric root immediately before divergence branch, then set the final first control point from that direct root instead of the branch's subtract-add root. This changes only the length-dependent first-control representation (possibly a ULP), not radii, guide/path controls, source face assignments, thresholds or any non-root adjustment. Direct root B/C bit equality is already demonstrated in this source-only replay. This does **not** guarantee exact rational incidence on source triangle (previous e7df complete local absence result remains) or strict root/shaft clearance; any changed actual stored root requires fresh exact source/root and continuous tests. Do not apply globally or integrate until independent gates. Keep all old 40/20 prior-sample HOLD separate from this fresh pool.

Reproduce with authorized local runtime and weights:
```sh
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_root_length_arithmetic.py -- LOCAL_RUNTIME_PACK LOCAL_OFFICIAL_NPZ
```
No fields saved; aggregate errors/flags only. Other numeric environments are separate observations.

## Bounded hairline/flow visual gate proposal (design only)

The actual old/admitted root artifacts have been localized semantically; both fresh/stable exclusion remove the prominent ear-origin bundle, but root exclusion is not shaft contact avoidance. The stable migration's separate fixed 163 paired dense sample has real exposed-radius/contact regression (138→158 failures); surface flow visual metrics must **never override this HOLD**.

### Fixed source zones; bounded actual geometry evidence

- Freeze source generation/policy, render style, nominal length, density, exact IDs/barycentrics/radii, actor shape/pose, camera, exposure, material, lights and seed before a guide comparison; compare 35mm/full separately from 70mm/half at matched color within each group. Never relabel the old 71 or the new 163 contact sample. Ear semantic roots must remain zero, source ownership/retention and current count/binding gates unchanged.
- Define zones directly from the same neutral cap graph before rendering: ear cut strip = retained faces touching the 30 newly exposed edges and their next two face-adjacency rings (undirected shared source edge); front hairline = anterior portion of original cap boundary under the existing front/temple coordinate definition; crown/control = remaining interior now disjoint. Do not invent an anatomical follicle-density law from this geometric cap. Store selected zone IDs only in private sample structures; report counts/hashes.
- For a bounded visual-flow diagnostic sample up to three deterministic root IDs per source face (existing ID ordering, not best-looking samples); ≤12,360 stored native paths for the entire 4,120-face cap, plus all aggregate face coverage counts. Missing/degenerate direction or empty zone is unresolved, never visual PASS. Use the actual first and second stored segment directions and actual posed source triangle normals. Project onto local tangent plane, normalize only nonzero direction, and compare adjacent face tangents after the minimal normal-to-normal rotation (opposed/degenerate neighbors HOLD). Report per-zone counts, median/p90/max angular discontinuity and the worst nearby strands; do not equate raw tangent coordinate frames with delivered flow. The observed four changed neighbor axes (max 151.7°) are a concern, not direct evidence that delivered hair direction rotates 151.7°.
- Compare matched IDs in unchanged triangles (stable migration when applicable), or deterministic face statistics if pools genuinely differ; no fake prefix equivalence. Outside a predeclared affected strip keep existing guide/root/radius bytes invariant if trying a local flow-only correction. No shortening/hiding/recoloring strands, arbitrary interpolation of geometry across hairline, density reduction or smaller physical radius to remove visible faults. Existing local/continuous/root/shape tests remain separate and mandatory.

### Actual camera review and restrained comparison

Use at most three fixed diagnostic views per matched comparison: front15°, oblique55°, rear or lateral chosen **before** seeing candidate (same focal length and aspect; no tracking/crop cheats). Existing 900×900 CPU32 samples seed47 is suitable for a first control, noisier inspection stays HOLD. Compare actual beauty render plus separate renderer-derived hair object mask/pass (not a painted or copied photo). Define ear ROI by projecting the actual official ear triangles and newly exposed boundary, an ours fixed extension 5% projected head width; front edge strip use projected source boundary and two neutral local edge lengths. Data projected from actual geometry, not a user-facing texture. Cardinal symmetry can be checked with separately declared opposite view, no moving camera to hide a defect.

Predeclare relative engineering visual criteria rather than physiological angular/length absolutes: targeted short-hair lateral spray reduces actual hair-mask pixels outside projected head silhouette in ear ROI and outward extent in both front/oblique (at least one strict improvement, no new disconnected stray component), edge strip directional p90 does not increase and worst maxima are inspected; unchanged crown/source control region not degraded. A lengthened style may genuinely drape over ears; never apply a short-spray threshold to length effects, only to matched-length controls. Use ROI silhouette/coverage continuity and per-face count checks to expose scallops/disconnected edge anomalies, not to force a uniform cap or prune attractive irregularity. Do not accept smooth silhouette if it worsens observed body contact or turns a haircut into a helmet. Human-independent visual review of hairline irregularity, direction, edge stray fibers, facial-region integration and overall naturalness is required; two matching visual assessments needed, and plausible hairstyle appearance not achieved yet.

Worst remaining faults: (1) actual physical contact on new topology remains materially worse in separately fixed paired163 evidence; (2) length-dependent root ULP bit defect has a confirmed arithmetic cause but no strict source-root-safe correction; (3) unnatural cap-shaped scalp and residual boundary flyaways even when measured arcs respond to length. No production, PR, renderer or source-policy integration.
