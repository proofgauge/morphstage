# Fixed-fold explicit opt-in: layer-contact failure and bounded lower transfer

2026-12-25 JST. Research successor to [304e57c1](https://github.com/proofgauge/morphstage/commit/304e57c1494d842402d14d402761e816d4218cf5), parent authorized a separate layer-union coverage experiment; **strict old fold-source membership is still HOLD**. No main integration. The experiment makes the material chart explicit and retains the prior no-opt-in default. It establishes a previously obscured, much larger physical defect and the real limited lower-band motion boundary.

## Exact defaults, corrected pose path, no changed fabric material

Old source checkout verified against the same bd97-compatible GNM runtime and official model; Blender 4.3.2, existing SciPy, single CPU. Candidate inherits the fixed morph-only fold reference of 304e57c1. This revision changes only character's evaluation entry point to an internal keyword `fixed_fold_material_chart=False` (exact bool required) and applies the reference only on explicit true for Greek chiton / youtube_safe. Two actual old-default idle and authored walking evaluations are entirely equal for compared body/pose/hair/face buffers and all garment name/field arrays. Other presets remain unchanged as previously verified 39/39; old direct builder default 40/40. We do not create a new public scene schema feature.

Important harness correction: [motion.py solve_pose at L912](https://github.com/proofgauge/morphstage/blob/bd97aae1537e3a8d0f2148bd6bfaa051378fae8f/blender/lib/motion.py#L912) applies spine/scapulohumeral/ROM modifications **in place** on its BodyPose argument. Returned solved poses cannot be blindly fed through solve again. Our preliminary diagnostic discovered a tiny material-coordinate difference at the initial setup, inspected the actual source and stopped the earlier post-solve blend run. The corrected final run obtains actual pre-solve animation poses with the original scene posture/gait/pose inputs, blends these unsolved endpoints once, calls original solve once per sampled pose, and evaluates the original `idle` .36 and `walk_cycle` t=0 directly at the endpoints. Original body and all 40 cut supports at both endpoints are verified bit-exact. All final reported transition results use this corrected path. Earlier parent e112's genuine static dressing certificate remains valid; its intermediate blend was a research sample, not an authored continuous physical trajectory.

Nine equally spaced parameters through the original eased BodyPose blend. Warping or reassigning the actual body trajectory is not a fabric solution. We explicitly distinguish the sampled actual rig results from the piecewise-linear geometry surrogate; nonlinear between-knot rig/plant behavior remains uncertified. Maintain the same walk rest of the 400 lower cloth material vertices, 720 faces, 1,120 edges; reconstruct same proper-rigid plus harmonic fit only, no dynamic solver or force. Same 8/6mm finite and signed V/E/F thresholds, true-edge/face area ratio limits [0.92,1.08], total area ±0.001. No wind, no new spring parameters.

## Separate union-coverage research result

All nine actual candidate samples keep exactly 2,247 fold vertices, 4,210 faces, bit-exact source/compact index arrays across the samples. The strict old fold membership omits 0,1,1,3,5,6,6,6,6 faces as previously reported. At the actual original authored target, independently recomputed post-corrective old material area removed = **0.0002788883935950077 m² (2.788884 cm²)**, largest old removed face 0.000061634454395988 m². Every omitted face is also an underlying chiton source face. Across **all** source-linked clothing layers, old-vs-candidate source-face union set equality holds 9/9, no candidate-only or missing source face at each knot. However union membership is not invariant over time: its total falls from 8,741 to 8,737 and later 8,739, implying other source-chart variability remains. Union coverage equality is a source membership criterion only, not optical/solid geometry, fabric thickness, physical folded-layer equivalence, or a permission to weaken strict original fold coverage.

## New concrete physical-layer failure

Original [collide.py ranks](https://github.com/proofgauge/morphstage/blob/bd97aae1537e3a8d0f2148bd6bfaa051378fae8f/blender/lib/collide.py#L14-L43) put chiton and chiton_fold at equal rank 2. The existing [resolver, lines 886–894](https://github.com/proofgauge/morphstage/blob/bd97aae1537e3a8d0f2148bd6bfaa051378fae8f/blender/lib/collide.py#L886-L894) and [original test, lines 88–102](https://github.com/proofgauge/morphstage/blob/bd97aae1537e3a8d0f2148bd6bfaa051378fae8f/tests/test_cloth_collision.py#L88-L102) only require shared-source shell spacing 14mm for appropriate different ranks. Thus applicable old ranked shared-source shell contact count = **0** at each knot, not a meaningful successful separation of the chiton and fold. Existing tolerance 1e-4 m retained when checking ranked and additional independent fold-source differences.

Actual old/candidate source comparison: the two named garments are not distinct physical layers where fold source faces are present. For opt-in all 9 knots:

- Shared 2,247 source vertices, **all exactly coincident** in the stored actual posed mesh; source normal gap min/max both exactly 0 m.
- Shared 4,210 source triangle faces, **all exactly coincident, all nondegenerate**. A direct audited finite-triangle witness is coplanar_overlap_or_near, distance 0, 6mm deficit. This proves violation without a misleading claim of a complete census of every other upper pair. For independent physical-layer research, all 2,247 shared source vertices fail 14mm (even with original 0.1mm numerical regression tolerance).
- Verified original rank/source-shell projection procedure for the two actual shells. The actual Greek scene has no lower rank collider that stays under either shell (footwear excluded; same-rank lower cloth not a rank collider). Therefore the original two-shell source projection independently reproduces the relevant existing resolver stage without running unrelated full-scene skirt or belt repair. After this real resolver, **again 2,247 exact coincident vertices, 4,210 exact coincident nondegenerate faces, gap 0, same exact finite witness**, at each of nine knots. The current rank mechanism cannot space same-rank duplicate surfaces.
- Old raw fold also completely overlaps the same common chiton source triangles/vertices: 4,210→4,216 source faces as the old extraction changes. At idle old and opt-in entire source geometry were byte-exact as established previously. This is an inherited failure, not a new fixed-chart collision regression. No full production garment collision run, thickness, actual layering, renderer or material grade claimed here.

This resolves why the old 14mm gate appeared to be uninformative: it is **not applied** to these two coincident shells, while a physically independent fold fails the explicit research gap/finite gate. We do not invent physical layer clearance by changing the existing rank test or suppressing duplicate triangle evidence. No full physical path may pass from this state.

## Limited lower-cloth geometry through the actual sampled path

For each sampled pose we still diagnose the same fixed-rest lower-band candidate and compare its actual external skin and the five scene obstacles. The old debug fixture disables appearance wind and old position repair only for the raw diagnosis, just as e112; the candidate production code doesn't touch these. Lower-vs-actual resolved source-shell outputs were also tested at each of the nine *knots* (all no candidate/bad); no claim of full continuous resolved-shell trajectory.

| Knot u | old = candidate source-union count | Old fold faces absent | Actual skin finite candidates | Strict crossing | Clearance deficit plus threshold-band | Old lower static external/material gates |
|---:|---:|---:|---:|---:|---:|---|
| 0 | 8741 | 0 | 0 | 0 | 0 | pass |
| .125 | 8741 | 1 | 0 | 0 | 0 | pass |
| .250 | 8740 | 1 | 0 | 0 | 0 | pass |
| .375 | 8737 | 3 | 21 | 0 | 0 | pass |
| .500 | 8737 | 5 | 1529 | 48 | 330 | **fail** |
| .625 | 8738 | 6 | 2731 | 128 | 537 | fail |
| .750 | 8738 | 6 | 3113 | 136 | 689 | fail |
| .875 | 8739 | 6 | 3169 | 125 | 655 | fail |
| 1.0 | 8739 | 6 | 3451 | 126 | 578 | fail |

Every one of the nine material endpoint checks passes, all 40 pins exact. First static body interference in this sampled motion at u=.5, material still passes (edge ratio .970461–1.035881). Actual trajectory between samples is not known; this is not an exact event time. The same original body/pins at authored walking endpoint reproduces the original 126 strict crossings and 578 bad/threshold-band pairs. The fit is only kinematic, with no knee-driven inertial reaction. Lower cloth is not solved by simply correcting another layer's index identity.

For a **limited lower-band** geometry diagnostic (not the full failing upper system), the first moving chord on identical stored endpoint topology passes the rational continuous edge/area/total material certificate and the exact integer swept AABB of the full skin and other obstacle meshes yields **zero** candidates within the 8/6mm numerical bands at every time of that explicit linear chord. The independent connected-lower self-contact diagnostic has 6,509 swept candidates:
- 5,280 shared-contact topology certificates
- 160 shared conservative HOLD (fixed separating/volume polynomial proof incomplete; not claimed collision or clear)
- 1,024 unrelated exact continuous clearance certificates
- 45 unrelated unchecked under the predeclared 1,024 per-mesh narrow cap, not pass

We stop at this first continuous self HOLD; **0/8 complete lower surrogate chords / 0/8 global physical chords**, no further chord or wind. The initial old static lower certificate from e112 is still exact; a moving self certificate needs stronger contact proof and the untested remainder. No fabrication of a successful continuous interval, no claim that other intervals are safe. A higher narrow-budget count for this separately authorized diagnostic (1,024, based on previously observed static candidate count) is not a change to any physical thresholds. Exact interval depth 5/63 node limit retained; 240s research budget/300s command timeout; final actual corrected run completed in 126.02s after initial authored fixture load.

## Actual visual review (diagnostic images, not asset exports)

We generated and directly viewed two actual geometry-only old-vs-opt-in comparisons, using actual posed chiton/fold vertices, flat diagnostic shading and the same orthographic view per pair, no reference photography or unrelated synthetic person. Images were held in memory; regenerate via the scripts, not copied to this public branch.

1. 840×840 front view card, SHA256 `4c47944495ac08efd7b45992526dc2da9041279a43d66161f95026ebe96105a1`. The matching quantized diagnostic front panels (161,435 pixels, labels/borders excluded) differ in 0 pixels. This does not prove optical equivalence at other views, fine details or physical rendering. Visual shape remains an obviously body-fitted flat polygon shell with sharply serrated source cut boundaries and no convincing physical thickness or folded hanging fabric. No visual improvement claim.
2. 600×1230 six omitted-face local cutaways at actual authored walking target, SHA256 `4b1d6f7545e7a8c345f94365e1423a3ce2daa5223057917db74bb988f3e585e4`. Each original fold triangle is highlighted beside exactly the same local tangent projection showing the retained underlying source triangle of the fixed chart. Visually obvious change of secondary color along a jagged tessellated boundary, not evidence of a new naked skin hole. This explains the zero front-view difference and the distinction between source-union and fold-layer coverage (not a photographic or full rendered art grade). Boundary remains unnatural and toy-like.

## Decision: three largest defects

1. **Independent fold layer does not exist physically:** 4,210 exactly coincident nondegenerate faces, including after the actual original relevant shell resolver. If this was meant as a color/coverage chart, redesign as one geometric garment surface with explicit face material assignment, no duplicated triangles. If meant as a true second sewn/folded cloth, create a genuine material surface, anatomical shape and ordered layer geometry with finite and original source-shell gap tests. Simply assigning a higher rank or fabricated normal offsets is not a cloth-physics solution.
2. **Natural body-driven hem remains unsolved:** real corrected path first sampled interference at u=.5, strict finite counts up to 136 later. First linear lower chord's external/material passes are partial; shared self proof and unchecked 45 remain HOLD, other source-layer topology and nonlinear trajectory still unknown. No wind or time history.
3. **Visual fabrication is weak and the old fold-specific coverage changes:** the layer union has exact skin-source membership per pose but not constant across time, six distinct old fold faces are deliberately different in the isolated opt-in, and raw body-derived cut borders remain serrated/flat. A real garment should have stable physical material pattern and plausible folded surface; no grade awarded.

The user requests naturally lagging knee-pushed hem, sleeve preservation and wind; these are not yet met. All strict original gates retained. The narrowed candidate remains HOLD as documented, no integration or unauthorized action.

## Reproduce

From a separately verified authorized old bd97-compatible local runtime, read the candidate scripts and source files from this research checkout. The actual run loaded exact bytes from those files in memory to honor the read-only executor. Commands:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 300 blender -b --factory-startup --offline-mode --threads 1 --python <candidate-checkout>/tools/probe_fixed_fold_optin_contact_path.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 90 blender -b --factory-startup --offline-mode --threads 1 --python <candidate-checkout>/tools/probe_fixed_fold_optin_visual_endpoint.py
```
Visual probes emit only a transient encoded diagnostic image for viewing. The recorded aggregate JSON deliberately excludes raw body/cloth coordinate arrays, source-face IDs, protected official model files, and actual image bytes. No paid dependency or rendering service.
