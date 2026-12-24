# Facial native evaluated-position refresh (Blender 4.3.2) — lifecycle PASS only

Research branch, based on the exact `4c9a82a68f88570be3e70885777e7d37d4f944aa` finite facial audit. **No skin/cloth contact acceptance, no visual acceptance, no main or scalp change.** 2026-12-25 JST.

## Why this specific change

The prior audit found all 7,342 curves' actual evaluated 85 coordinates stale on same-pose live length updates although direct authored eight controls changed. The attempted refresh on the Curves ID with DATA is unsupported. On Blender 4.3.2, explicit Object DATA tagging and ViewLayer update also fail on an independently initialized single eight-point curve; the old evaluated points remain identical (new knot error 11.374999 mm).

Official, pinned Blender source, read 2026-12-25 JST:
- [RNA Curves](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_curves.cc): control point position setter and direct position data expose ordinary writes and generic dependency-graph notification, not an explicit curve position-cache invalidation API.
- [RNA attribute](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_attribute.cc): generic attribute write notification.
- [Curves geometry](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/curves_geometry.cc): mutable positions access is not itself an explicit cache invalidation.
- [RNA Curves API](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_curves_api.cc) and [editor resize implementation](https://github.com/blender/blender/blob/v4.3.2/source/blender/editors/curves/intern/curves_edit.cc): unchanged-size `resize_curves` reconstructs a geometry and copies point attributes. This is not used to force cache invalidation.
- [Set Position geometry node](https://github.com/blender/blender/blob/v4.3.2/source/blender/nodes/geometry/nodes/node_geo_set_position.cc) writes the position field via the geometry attribute accessor; [Curves attribute provider](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/geometry_component_curves.cc) associates write completion for position with position-cache invalidation. This is the reason to test the documented node path instead of blind refresh variants.
- Installed `Object.update_tag`, `Curves.update_tag`, `ViewLayer.update` RNA docstrings inspected at runtime, confirming the standard display-data tagging/update interface.

The candidate installs a single persistent, position-identity Geometry Nodes modifier on each new *facial* native object only: Geometry input → Set Position (Position field, all points selected, zero offset) → Geometry output. It retains the original native Catmull-Rom type, control topology, radius, source binding, materials and object; no fresh datablock or re-grooming fallback for same topology updates. Explicit Object DATA tag requests evaluation. This is an evaluated-path workaround, **not** a claim that Blender's original RNA attribute cache bug is repaired. One group per active face region, released when its region is removed; missing/disabled modifier fails closed. Only exact Blender 4.3.2 is covered. This is not a general bitwise guarantee for arbitrary data, e.g. signed zeros in a zero-offset arithmetic path. The actual measured actor's data pass complete bit comparison.

## Test and actual results

Both commands executed on Blender 4.3.2 CPU (1 thread) through source-equivalent in-memory scripts because the environment is read-only, exit 0. No download, no paid dependency, no official geometry committed. Formal source `26fa28bfa2ea4845596804f1d9ca45ed7f05ee8b`, body.bin SHA256 `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`; all 21 official facial group masks checked against the authorized local official weights, identical actor idle t0, full density, no scalp object. Reference to the same medium condition from the parent audit, no extra length sweep.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_position_refresh_synthetic.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_position_refresh.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS
```

The synthetic negative control proves Object DATA + ViewLayer alone is still stale; the candidate passes new eight control-point knots, complete evaluated 85 positions and radii against independent ordinary native initial creation, same object/data, and exact repeat.

| region | native curves | nominal length (mm) | median actual arc (mm) | median actual arc ratio | worst canonical root error (µm) |
|---|---:|---:|---:|---:|---:|
| brows | 761 | 6 → 8 | 6.108 → 8.144 | 1.333332 | 0.157850 |
| jaw | 6,022 | 16 → 25 | 15.943 → 24.913 | 1.562553 | 0.179937 |
| moustache | 559 | 12 → 15 | 12.270 → 15.338 | 1.250000 | 0.167102 |

All 624,070 native evaluated points and corresponding radii across the 7,342 strands are **bit identical** to independently initialized no-modifier native reference and medium oracles at their respective conditions (0 absolute difference). No replacement of the tested live objects/data/materials/modifiers/node groups/bindings; root and every radius bit, source triangle IDs, root material barycentric bits, strand IDs and original body/rest bits stay unchanged. Original/new shader color inputs change to the expected independent linearized colors; actual visual impact has not been rendered. Original cornea/oral centerline guards still return zero. Same-condition repeat exactly reproduces all evaluated points/radii without new resources. Moustache off leaves brows/jaw full native geometry, radii, identities, colors unchanged; moustache on restores the corresponding deterministic IDs and full native geometry. All-off and intentional disabled render modifier both leave zero active native face groups/Curves and restore pre-test resource counts. No legacy fallback.

Aggregate real readings and timing in `docs/native-facial-position-refresh-results.json`; on shared CPU the measured medium sync was 4.745s (repeat 5.831s), no isolated speed or FPS claim. No per-frame rerender, shader-render comparison, animation pose/morph sweep, or 120k scalp evaluation performed.

## Hold remains

Previous exact source audit: definite continuous finite-radius skin collisions on **141 of 141 predeclared facial rows**, 62 root-status holds; 0.1m extreme still HOLD. The corrected evaluated geometry matches the earlier independently initialized medium geometry completely; it is not a contact improvement. Neither earlier physical gates nor the source material nor the 2r boundary were altered. Art/real photographic comparison and production integration remain unaccepted. The actual same-pose lifecycle condition alone passes.
