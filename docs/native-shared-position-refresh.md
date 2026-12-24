# Native scalp and facial evaluated-position refresh — shared research candidate

**Lifecycle PASS only; physical, visual and production acceptance HOLD.** Based solely on exact PR #18 head `34852fe00aba4349f7dcf2271cda7858a62fae16`. No main or PR18 mutation. 2026-12-25 JST.

## Source boundary

Separate prior evidence: face `f1ed84383c7c0b6a61bb4e488845379b033b7904` on formal eye-aware source `26fa28bfa2ea4845596804f1d9ca45ed7f05ee8b` and scalp `aab9178dd6b8a9354170e427723bd6248dc760d0` on exact PR18. Both repaired the same Blender 4.3.2 native evaluated-position stale-cache lifecycle, not physical contact:

- In formal source, `actor_eye_asset`, `neutral_joint_bind` and `groom_source_asset` handle the eye-bind extension and source/actor split. Current PR18 uses the unextended `asset`/joint_bind path and a different facial-runtime identity contract. Its facial groom reads neutral landmarks directly from `asset["joint_bind"]`, not through the formal helper. Its current character/body and raw pack reader do not activate the ocular extension; its scene validator also differs. Those modules, the face/scalp geometry generators, source topology, material bindings, root rounding, and prior physical/contact/participation conditions are unchanged here. The prior formal face contact evidence is not transferred as an acceptance claim to current PR18.
- The common version changes only `gnm_scene.py`, `facial_runtime.py` and new `native_position_refresh_research.py`. Existing `hair_strands.py`, `hair_rest_comb.py`, `hair_groom.py`, `facial_groom.py`, official source loader, character, scene/schema, and other actor/render code are unchanged. Both current code paths use their original immutable binding state and legacy contact gates before any native update.
- Original source hashes pinned to PR18: scalp native arrays 1252b498e9137e3ad2f519e4aff73f4fd60bc5d6, rest comb 9655b44712d5bd9b54c1281d2097cb177bfc8c9f, facial geometry cedb27e47f8ec9ec635763bf9db107410dce4fd0, original facial runtime 61d5d787a3556c51a2ee33d7d5ef90becd65195d, original scene runtime 464a90ba6375f4da631d6c55be86b56d72a9ee15.

## Shared implementation

The old standard RNA attribute write path has actual stale native cache evidence on both prior scoped branches; direct Object DATA/ViewLayer update alone is insufficient. The source-backed workaround is one persistent native Geometry Nodes graph per owned object: Geometry input → Set Position (explicit current Position, all selected, zero offset) → Geometry output. Geometry type, source, points, radii, material and authored control arrays not re-created during normal existing-binding update. The explicit Object DATA tag requests evaluated display data; the node's position writer triggers the evaluated curve cache invalidation path. This does not patch Blender internals; it is version-pinned to Blender 4.3.2. No new dependency, private symbols, signed-zero generalization, native type conversion, polyline substitution, or fresh-per-frame fallback.

Official Blender v4.3.2 sources, read 2026-12-25 JST:
- [RNA Curves](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_curves.cc)
- [RNA attribute](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_attribute.cc)
- [Set Position](https://github.com/blender/blender/blob/v4.3.2/source/blender/nodes/geometry/nodes/node_geo_set_position.cc)
- [Curves geometry attribute provider](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/geometry_component_curves.cc)

One shared implementation owns creation, guarded update, native destruction and unused-owned-group purge. A group is associated with its individual runtime binding, not global mutable shared state. Group identity, modifier flags, four node types, three connections, selected/zero-offset values and node mute state are checked before updates; edited/missing graph raises rather than returning a stale success. Hair and face callers retain their previous participation/rebuild gates. Ordinary non-native mesh path unchanged; scene-clear only purges unused marked own groups, never unrelated nodes.

## Actual verification

Executed with Blender 4.3.2 CPU one thread in the authorized read-only environment, source-equivalent in-memory scripts. Original PR18 baseline verifies 54 relevant source/schema/preset blobs; common candidate verifies 52 unchanged and hashes exactly the three changed/new source files. Actual formal local official pack body.bin SHA256 `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`, official weights SHA256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`; actual PR18 loader, same verified source data. No raw pack, path-sensitive user data or images uploaded; only source and aggregate measurements. All five executed tests exit 0.

### Face: previously fixed reference and medium, but actual current PR18

Same original athletic idle t0, no scalp, full facial density, independent per-region presence, nominal brows 6→8mm, jaw 16→25mm, moustache 12→15mm, existing colors and region checks. All 21 known official group masks checked. Native counts 761/6,022/559 = 7,342. The source context prints that current PR18 does not activate the formal ocular extension.

- Complete actual 624,070 native evaluated position triples/radii bit-identical to independent ordinary native initial-creation oracles for both reference and medium; no stale coordinates. Original authored controls/roots and all radii/IDs/barycentric/source faces preserved, max canonical root error 0.179937µm.
- Same live object/data/material/modifier/node-group/binding identities and per-region real Hair BSDF color input changes. Median actual arcs brows 6.108→8.144mm, jaw 15.943→24.913mm, moustache 12.270→15.338mm.
- Existing real eye/cornea diagnostic reference/medium accepted; current medium roots_inside=0, segments_intersecting=0, enclosing sphere margin **0.696108mm** (different from prior eye-aware formal source **1.415872mm**). Actual old oral centerline gates 0. These are not continuous skin/contact proofs.
- Same-condition repeat all actual points/radii exact with no resource replacement; moustache off leaves other two full native curves/color/identities unchanged; on restores the same deterministic source IDs and full evaluated curves. All-off and intentionally disabled render modifier return to initial native resource counts, no legacy fallback.

### Scalp: previous fixed PR18 35→70mm condition

Actual `GnmScene._sync_scalp`, athletic idle t0, same short_textured style, density 0.5, no native face participation. 60,000 native curves and 480,000 authored 8-point controls, fixed 126 rows chosen by source-area ID and cap boundary rank before candidate condition, same digest `e066613105d46e320f112b056bb0351dd3cf02f4b57d56d52b2674a011aaace1`. Full native evaluation before sampling, avoiding topology filtering that could invalidate stale cache. Actual native comparison limited to these 10,710 evaluated points/radii. All 126 sample rows match independent plain native new oracle bit-for-bit, maximum error 0mm (old PR18 126/126 stale, 56.800mm error). Median actual arc 30.769→62.117mm. Original same object/data/material/modifier/group/binding, all authored radii unchanged and all source ID/bary/radius bits unchanged. Old reference/medium local radius-gap failures 0/0; all original diagnostic numbers agree with the prior isolated PR18 scalp candidate except uncontrolled timing. Existing root coordinate rounding change 238/60,000 (sample 3), maximum 0.232831nm, canonical max 0.197185µm; no additional root repair. Presence-off restores all graph/object/Curves/material resource counts. No full 120k verification.

### Legacy untouched, actual A/B against PR18

Real non-native scalp and beard render meshes at the same actor pose, hair 5,148 vertices/2,574 triangles, beard 676 vertices/338 triangles. The complete vertex/index SHA256 digests, material Base Color/Roughness/Metallic/Coat values in both states (existing hair color edit, beard unchanged), object/data/material identity during update, and removal counts are exactly identical baseline vs common candidate. They create no native curves or native refresh groups. Existing legacy shader convention not retuned. These are real mesh/readback checks, not a new image/render acceptance.

### Small ownership and integrity control

Two independent synthetic native owners use same helper but separate groups. Update/removal of one leaves the other's full evaluated points/radii and pointers exactly intact. Modified offset is rejected before authored coordinate writes. Unused owned graph purged without changing unrelated user graph or active other owner; all resources returned to initial values. Synthetic only, not evidence of new actor geometry or contact.

## Reproduction

All scripts read only the authorized local pack; the actual local environment used the file-equivalent in-memory scripts with hashes listed in `docs/native-shared-position-refresh-results.json`.
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_shared_facial_refresh.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_shared_scalp_refresh.py -- FORMAL_PACK candidate
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_shared_legacy.py -- FORMAL_PACK candidate
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_shared_refresh_ownership.py
```
For the original legacy and scalp negative baseline, run the respective scripts copied to the pinned PR18 source with `baseline` mode. No source geometry changes, prior candidate comparison uses stored fixed actual results. No controlled speed claim.

## Unresolved gates

The old face formal medium 141/141 definite finite skin contacts, 62 root-status HOLDs, and 0.10m extreme HOLD are retained, not claimed as current PR18 measured skin classifications. Scalp true finite-radius continuous skin/ear contact across original and new topologies, root rounding, scalp flow, 120,000 strands, hair motion, body/clothing, and natural visual quality are all unchanged HOLD. No actual render, cinematic comparison, other morph/pose, combined real simultaneous actor regression, or production acceptance. The candidate is a scoped evaluated-position lifecycle repair only. The separate face and scalp research branches remain preserved.
