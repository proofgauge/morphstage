# Native scalp actual evaluated-position refresh — lifecycle PASS only

Separate research branch from exact PR #18 head `34852fe00aba4349f7dcf2271cda7858a62fae16`, not the alternate ear-removal topology, facial branch, or production. 2026-12-25 JST. **Physical HOLD and visual/motion HOLD unchanged.**

## One condition, actual native readback

The facial lifecycle research `f1ed84383c7c0b6a61bb4e488845379b033b7904` demonstrated a Blender 4.3.2 RNA attribute update cache defect. This independent test confirms whether the exact scalp entry point is affected.

- Actual verified PR18 source: 54 relevant Python/schema/preset blobs match exact GitHub tree on baseline; candidate revalidates 53 unchanged plus its own exact two edited/new blobs. The local formal official asset body.bin SHA256 `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`, official weights SHA256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`; actual GNM loader used, same 21-group pack. No asset download or redistribution.
- Real `GnmScene._sync_scalp` entry invoked twice per exact isolated run (existing 35mm reference then 70mm medium), actual `evaluate_character` athletic preset with idle t0; same body/rest/wind, short_textured, same density 0.5. The genuine geometry uses 60,000 curves/480,000 authored 8-point controls, not a hand-built substitute. No 120k test.
- Fixed sample: 96 area-ID rank and 32 source-cap boundary rank selections, union 126 unique rows, predetermined before the new update or contact outcomes; sample ID digest `e066613105d46e320f112b056bb0351dd3cf02f4b57d56d52b2674a011aaace1`. Full native geometry is evaluated by the existing Object Info/Curve to Points readback before selecting rows; filtering earlier could invalidate caches and conceal the defect. Only those 126 rows' evaluated 85 coordinates/radii are retained and compared. The independent plain native initial-creation oracle for the actual new authored sample is a test object, not a runtime fallback.
- Both baseline and candidate actual Blender 4.3.2 single-CPU-thread runs exit 0 on same condition. Because the environment is read-only, exact source-equivalent scripts executed in memory, with original PR18 file hashes and candidate file hashes checked. No new package.

| same sample metric | unmodified PR18 | candidate |
|---|---:|---:|
| native evaluated 85 points still bit-identical to old curve | 126/126 | 0/126 |
| native evaluated 85 points bit-identical to independent plain new oracle | 0/126 | 126/126 |
| max absolute native evaluated knot error (mm) | 56.800008 | 0 |
| evaluated median arc before→after (mm) | 30.769→30.769 | 30.769→62.117 |
| expected actual oracle median new arc (mm) | 62.117 | 62.117 |
| actual native radii unchanged on sample | yes | yes |
| actual legacy local radius-gap failures, reference/medium | 0/0 | 0/0 |

The 10,710 sampled evaluated coordinates and radius values match the plain native new sample exactly in the candidate, position/radius bitwise. Same existing live Object, Curves datablock, material, immutable binding, persistent modifier and node-group identity; color as actual shader input updates to the expected linearized value. All 60,000 authored radius arrays remain bit-identical; all source IDs, barycentric, root source face, and per-strand radius bindings are unchanged intra-run. Direct authored canonical root max 0.197185µm throughout. The original geometry algorithm already changes 238 of 60,000 root coordinate bit triples (sample 3/126) when the length changes, maximum 0.232831nm; this precise baseline/candidate result is identical, not a new edit or an exact-bit root repair. The candidate does not modify the source curves, scalp cap, morphology, rest comb, contact thresholds or radius equations. No comparative claim of full 60k native output bit equality beyond the fixed sample.

## Why and how

The official Blender 4.3.2 sources, read 2026-12-25 JST, document the relevant implementation: [RNA Curves](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_curves.cc), [RNA attribute](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_attribute.cc), [Set Position](https://github.com/blender/blender/blob/v4.3.2/source/blender/nodes/geometry/nodes/node_geo_set_position.cc), [Curves attribute writer](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/geometry_component_curves.cc). Generic RNA array writes and dependency-graph notifications do not in themselves invalidate the internal position cache; Set Position crosses the geometry attribute writer position-change callback. Prior facial research also measured Object DATA/ViewLayer only failing in a small synthetic test. Neither Python private C++ symbols nor same-size geometry reconstruction nor per-frame fresh datablock swaps are used.

The scope is scalp native only: one persistent Geometry Nodes graph from the existing Geometry input through Set Position (current Position, all points, zero Offset) to Geometry output; on existing topology update the native controls as before and tag the Object DATA. The original curve type, point order, radius and material retained. No subsampling or polyline substitution in the displayed object. Only exact Blender 4.3.2 accepted in this research implementation; an absent/disabled owned modifier raises instead of claiming a stale update. Legacy card branch and facial runtime are not changed. The owned graph is removed when removing the native scalp; actual presence-off shows pre-run resource counts restored (objects 4, Curves 0, materials 2, groups 0). Normal renderer scene-clear also deletes unused own identified graphs only, not others; full-scene rebuild or externally edited graph behavior is not measured. This is an evaluated-path workaround, not a patch to Blender internals. No arbitrary-data root-bit guarantee (e.g. signed zeros in zero offset arithmetic) is claimed.

## Reproduction and bounds

Run on original PR18 source with diagnosis/helper test files copied (baseline) then on this independent candidate source, no network used by the diagnosis:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_scalp_live_refresh.py -- FORMAL_PACK baseline
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_scalp_live_refresh.py -- FORMAL_PACK candidate
```

Actual aggregate results and fixed sample IDs recorded in `docs/native-scalp-position-refresh-results.json`. Shared CPU sync timing: baseline 21.090/21.573 s and candidate 10.935/10.200 s; this is not a controlled performance A/B or FPS claim. Actual no fresh object/data/group replacement in size-stable update. There is no new render, motion, morph, physical radius, skin collision or head flow/ear proof here. The renderer's local nearest-vertex 8-point proxy is unchanged and does not certify finite-radius continuous contact. Prior independent HOLD results on the other exact topologies remain, no transfer of a positive result. The 120,000-strand production, root rounding, anatomical contact and artistic final acceptance remain HOLD; no main/PR18 branch mutation.
