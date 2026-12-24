# Research: exact native root bits across nominal-length changes — HOLD (2026-12-25 JST)

Independent actual root arithmetic study followed the exact cause identified by research 929713576187cc64aec70f11d91ae326cf7e25f1. Current divergent guide fallback computes a subtraction and addition at the root in float32, even though the direct barycentric root was already known. The chosen fallback depends on guide spread, which changes with hair length. Source-only targeted experiment saves that exact direct root before any divergence branch, uses it only as point 0 after resampling. No changed path children, radii, thresholds, guide/child projection, source mesh, material or contact algorithm.

Exact original source parent blob 9655b44712d5bd9b54c1281d2097cb177bfc8c9f; exact tested candidate blob 77a795a5ba5bb40f866a3f6938c4af253b8494a9. Independent CPU actual Blender 4.3.2 used formal combined official source with the **fresh** ear-exclusion pool (not the separate stable-root migration). Each of four GnmScene instances was built fresh on the same athletic idle body. B nominal35mm 120,000 scalp, C nominal70mm 60,000 scalp. Both retained same IDs prefix. Actual native float32 position and radius attribute arrays were read back for both original and candidate B/C, no rendering needed for numerical proof.

| actual native test | original | candidate |
|---|---:|---:|
| B scalp curves | 120,000 | 120,000 |
| C scalp curves | 60,000 | 60,000 |
| B vs C same root xyz f32 bits in common prefix | 59,753 / 60,000 | **60,000 / 60,000** |
| max original or new B/C root expected-point error | 2.3283064365e-10m | 0.0m |
| B changed root rows old→new | — | 381 (max 2.3283064365e-10m) |
| C changed root rows old→new | — | 446 (max 2.3283064365e-10m) |

Every other actual native stored point (7 per curve), all radii and strand IDs remain byte identical for old/new B and independently old/new C. Facial root/control readback and color checks remain pass; the C moustache stays absent. B/C before/after difference is numerical root arithmetic only, not a new styled or physically approved groom. Important: change to actual native root bits requires retesting all strict contact, not merely comparing to a barycentric float32 computation. The exact-plane/finite-radius root problem demonstrated by e7dfdc remains separate; no assertion that float32 direct barycentric output lies exactly on the mathematical triangle, no loosening of existing thresholds. New stable ear migration's actual 163-sample physical regression remains HOLD; none of those samples' values are transferred. This research branch only, no main/PR adoption or production default change. No official or derived assets committed.
