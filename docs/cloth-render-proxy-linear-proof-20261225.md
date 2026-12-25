# Game-style cloth display proxy: exact linear transfer, no physics change

2026-12-25. Independent **research-only** proof, base main
`b33712c8facedd6fec6c865a086f899a95612d4a`.
No production integration, no new external model or package, no raw asset,
pose, vertex array, texture or image uploaded. No smoothing candidate.
The previously failing physical cloth gate remains a failure.

## Reference and design

Epic's official [Panel Cloth Editor overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/panel-cloth-editor-overview)
and [ProxyDeformer node](https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/ProxyDeformer)
(5.9 documentation, read 2026-12-25) describe separate rendering and
simulation meshes, and transferring simulation deformation to render
geometry. This experiment tests that architecture, not Chaos behavior,
performance, or license-compatible copying of implementation code.
No Epic model, shader, source code or proprietary data used.

The existing Morphstage authored chiton lower hem strip has 400 coarse
vertices and 720 triangles; use the **exact** same original topology,
source material-rest and authored posed arrays as the prior Blender
spatial refinement comparison. One render refinement of every
triangle creates four child triangles. Each old vertex is copied
unchanged; each shared edge creates one displayed midpoint (1/2,1/2).
Simulation remains 400 vertices / 720 faces.

A render vertex carries a deterministic owner source triangle and
three barycentric integer numerators summing to 2. Original vertices
use (2,0,0) in the appropriate corner; midpoint vertices use (1,1,0)
in the appropriate corners. Each child triangle carries its exact
parent and local parent barycentric coordinates. The canonical
undirected coarse edge determines the globally unique shared point.
The binding is established once using topology, not a nearest-surface
search each frame. Source indices retain the garment's original
vertex IDs 120–519 and face IDs 240–959; these are not the BODY mesh
indices. Original simulation coordinates and topology are never written.

For a linear affine map (A p + b) with barycentric weights summing
to 1, mapping then interpolating equals interpolation then mapping.
A rigid transform and a constant field are special cases; edge points
use the same two coarse source vertices in both parent frames of
reference. Geometric refinement alone is only the existing
piecewise-linear surface: it cannot invent physically simulated wrinkles,
material strain, curved folds or a better silhouette. Here
"material-coordinate" means source-rest-triangle barycentrics,
not texture UVs or a new garment pattern. UV seams, skinning blends,
and detailed normal/displacement transfer remain separate problems.

## Exact source & reproducibility

Official GNM weights identifier in the verified exported asset:
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Existing fixture runtime (same exact parent source), asset files SHA-256:
- body.bin `860f98f37fd23a93f70e62ca99fba830a56ead1837cb11438e0cf1a06604512f`
- body.json `4f3616dd8653223a9fe3c4bf2b2e10f712749699b0180173cab13fa17d9ba25d`
- rig.json `2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017`
- parts.bin `bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4`

Exact parent [`compare.py` diagnostic source](https://github.com/proofgauge/morphstage/blob/b55bec0ad1e24d5023b9c2c284f61b023bfa4414/research/cloth-spatial-20261225/compare.py), preserved at `b55bec0ad1e24d5023b9c2c284f61b023bfa4414` (same local `cloth-spatial-refinement/compare.py`; Git blob `f39f7045fe66c0f11d28848c7bc0d2be2dc07772`),
SHA-256 `0567f4aea6c66d4f8acde87e1effbc7f7d056c9f0e30c3724fe2c3855048b580`.
The script requires this exact parent diagnostic, not a lookalike
garment, and verifies all its pinned runtime sources and four pack
files. Actual strip SHA-256 digests (private raw arrays not retained):
rest `9d03b280a40e9c360e10de81faff96a66680361d419e295759df43d8d0cd25b2`,
posed `3cc8e179c74dd7d00b9382ffffad39de43e45b3626ed7ccbcb84b08c538bda79`,
topology `407a0049e7831cb526211634b9ce72e285cc5f174f6d01db4c6013730d463e6a`.

Run in a verified authorized checkout environment, with the existing
NumPy installation:
```sh
python tools/diagnose_cloth_render_proxy.py --runtime <exact-parent-checkout> \
  --asset-dir <verified-GNM-pack> --prior <exact-compare.py>
```
For the actual trajectory, run from the **same exact parent checkout
root**, with CPU threads limited to 1:
```sh
blender -b --factory-startup --disable-autoexec --offline-mode -t 1 \
  --python-exit-code 1 --python <check_cloth_render_proxy_trajectory.py> -- \
  <exact-compare.py> <diagnose_cloth_render_proxy.py>
```
The replay uses the exact prior scene setup and authored strip code,
only excluding its original outer comparison loop. No effective solver
parameters modified. No render, simulation cache on disk or raw
array export. Only source and aggregate observations.

## Measured geometric proof

| | Coarse simulation | Refined render |
|---|---:|---:|
| Vertices | 400 | 1,520 |
| Faces | 720 | 2,880 |
| Edges | 1,120 | 4,400 |
| Cut-boundary vertices | 40 | 80 |
| Hem-boundary vertices | 40 | 80 |

The render cut-boundary points are inherited, **not extra pinned mass
particles**. The source mesh remains annular, Euler characteristic 0,
shared-edge winding consistent, no T-junctions. Deterministic owner
and per-child barycentric source supports agree exactly.

For the real rest and authored posed source, in float64:
- Rest area 1.1406468683483395 m², posed area 1.1406468733916797 m²;
  display area is exactly the same in each case. Every child area is
  1/4 of its parent, orientation matches, zero measured summed
  parent-area difference, zero direct barycentric position error.
- 32 affine and 32 proper rigid transform trials on the actual posed
  source, max coordinate residuals 4.44e-16 m and 2.22e-16 m
  respectively; constant field exact. 9,360 evaluations along original
  shared edges agree between their two parents and their child
  edge interpolants, measured differences zero.
- Original float32 positions copied byte-exactly. Float32 display
  rounding max 34.14285 nm, initial posed parent-plane distance
  max 19.62399 nm. This is not a contact-tolerance exemption.
- Eight invalid topology inputs rejected, including duplicate,
  out-of-range, and inconsistent/nonmanifold edge cases; invalid
  coordinate shape, nonfinite and out-of-scale inputs rejected.

## Actual existing cloth trajectory, no simulation feedback

Blender 4.3.2 CPU (one thread), exact same 25 frames of the existing
base strip with wind pulse, quality=8 / collision iterations=4.
One normal simulation replay; another with CPU render-proxy transfer
performed after that frame's evaluated coordinate readback.
The original mesh, solver, collision objects, masses, pins and wind
fields are unchanged. No display mesh participates in the solver.

Both 25-frame sequences of all 400 coarse position arrays match byte
for byte, aggregate SHA-256 of their frame digest sequence
`8def63eddb66f6216664dcd2fb82e43a2f7268c01ad93e4e57807ea75fe6eac2`.
Both runs reproduced the parent's original strain stats exactly:
min 0.9930389404797464, max 1.1533647283848578, 5 over-limit edge
observations, 0 under-limit, max pinned displacement 0 mm.
The strain gate is still **FAIL**.

Across all 25 frames and 2,880 child faces per frame, child orientation
matches the current parent, max float64 parent-area sum and direct
barycentric-position errors zero; float32 rounding max 34.14285 nm,
max distance from corresponding parent plane 21.94446 nm.
No smoothing/independent micro-displacement introduced. This cannot
remove a coarse source collision or prove full finite contact/sealing.
Both identical replays emitted the same Blender Wind dependency-graph
RigidBody relation warning and exited successfully. No new candidate
render from this proof.

## Performance and decision

On the existing cloud CPU with concurrent workload, two exact
microbenchmark runs (5 batches × 3,200 transfers each), including
coordinate validation and output allocation: median transfer
104.50 μs and 227.89 μs; observed batch ranges 84.08–194.18 μs and
153.32–272.38 μs. Bind time 0.151–0.156 s (one-time research binding
and proof; not an optimized runtime asset import benchmark).
Display float32 position array 18,240 bytes, versus 4,800 source;
complete research binding metadata 177,360 bytes, not minimal GPU
format. During the actual 25-frame replay, transfer median 84.88 μs,
total 0.003476 s. The two physical/readback runs took 1.529 and
0.913 s in fixed order with differing concurrent workload, **not an
A/B speedup claim**. No GPU execution, browser shader, normal/UV
transfer, skinning, renderer draw calls or production FPS measured.

The render proxy architecture is feasible: four times the display
triangles need not imply four times the physical simulation faces.
Static integer gather and weighted sum is also a possible GPU
implementation contract, but CPU-only is what was measured.
A real renderer still has to shade/render the additional triangles, so
its total cost is not zero. At current quality, just splitting existing
faces does not visibly improve physics or create actual new folds.

HOLD for artistic/physical quality; no promotion or production code
change. Do not equate this mathematical proof with natural cloth,
anatomical movement, contact or commercial visual quality. A future
separately authored fine cloth surface or displacement/normal detail
would require proper source binding, finite body/other-cloth/self and
temporal clearance tests, and matched actual visual comparison; such
smoothing is not adopted here.
