# Fixed-pose wind intervention on genuine GNM lower chiton (2026-12-25 JST)

**HOLD — directional displacement is visible in the numerical evaluator, but it is not a cloth dynamics or boundary/contact pass.** No production source, package, thresholds, wardrobe presets, model assets or workflows changed. The purpose is to distinguish an immediate response to a changed input from genuine inertia, after the [matched-material identification contract](https://github.com/proofgauge/morphstage/blob/42efcace1b9fa301e85de21cdfd42b184efbb6fe/docs/cloth-material-identifiability-contract-20261225.md). See [raw aggregate results](qa/fixed-pose-wind-pulse.json); no initial or posed mesh coordinates are stored.

## Experiment frozen before execution

Use the same production evaluator as [ea376cb](https://github.com/proofgauge/morphstage/tree/ea376cb346b2c20949462996462a7499c18d5333), which contains the earlier knee-material finite face diagnostic. The independently observed previous moving-body and zero-force cases are [documented separately](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/docs/knee-hem-causal-study.md). They are not equivalent to a fixed-pose external wind intervention.

- Authorized locally installed official GNM Body 4.0, 37,105 source vertices, upstream revision `69a73d4e70c0daacdb2af9e71cc8e52260868781`, weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, complete optional joint identity endpoints, Apache-2.0 notice retained. The script verifies the actual body/parts binary SHA-256 values before use. The [fixed source link](https://huggingface.co/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781) and existing repository export documentation identify the asset; no fresh acquisition, substitute geometry or paid package.
- Athletic preset, Greek chiton, `youtube_safe`, linen, hem length 0.88, drape/fold depth 0.72, no rain/wetness. The ordinary evaluated lower chiton has 520 vertices / 960 triangles. Retain all clothing, collision calls and material rows. Freeze **only** the actual pose evaluation at walk-cycle frame 2/24 fps (not a new animation, geometry, force or phase); live timestamps still reach wind, weather and planting. Body, rest, morphed bind joints, posed joints, rotation matrices, complete layer rest coordinates, topology, skin indices and weights must be exactly equal in every case. The same support interval and cloned initial wind/plant state are used throughout. Thus the actual *input* boundary and garment pattern are the same; verify separately whether the realised waist attachment stays fixed.
- At t=0, evaluate zero, then clone its histories. At t=1/24 s evaluate zero, strength .8 at 40 degrees, and strength .8 at the opposite 220 degrees. Gust and turbulence are explicitly zero **in the three intervention inputs** to isolate the direction; this does not change defaults or pretend that default strength zero removes relative wind and turbulence. Switch off the positive pulse at t=2/24 s. Compare that sample plus t=4/24 s against the matching continuously zero history. These are one-sample on and next-sample off, not an assertion of an actual measured continuous gust or its interframe interpolation.
- Record the actual wind-force vector, incoming lower cloth right before the unchanged collision resolver, resolved cloth at permanent material IDs, top and bottom 40-vertex loops, rest edge and triangle-area absolute log ratios, rim length. The two directions are separated by 180 degrees with no arbitrary phase offset. Record pair identities, not just totals, at the three distinct resolved geometries. Full lower garment against whole skin and anatomical knee subsets at the existing 8-mm threshold; applicable belt at 6 mm, same-rank chiton/fold distances separately descriptive. Existing 14-mm shell-on-shell criterion unchanged but not applicable to the nonshell lower ring. Measure strict nonadjacent self crossings. All contact tests are sampled-frame finite-face queries (both vertex-face directions, nine edge-edge pairs, strict segment-triangle hits; existing 10-µm deficit tolerance); reported minimum is capped at the threshold. No continuous surface, enclosure, all self-clearance or all wardrobe quality certificate. Unmeasured conditions stay unknown, not zero.

Run from the fixed research branch with its verified authorized pack, existing NumPy/pytest dependencies:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B tools/diagnose_fixed_pose_wind_pulse.py
# Only if already available, the earlier exact-tie/fallback diagnostic accelerator:
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B tools/diagnose_fixed_pose_wind_pulse.py --accelerated-nearest
```

Actual run: Python 3.12.16 / NumPy 2.3.5 / optional preinstalled SciPy 1.17.0 / preinstalled pytest 9.2.0, one CPU thread for BLAS/OpenMP; 98.58 s total (8 evaluations and the three distinct geometry comparisons), exit 0 means the **diagnostic ran**, not that the garment passed. The accelerator made 3,083,972 existing nearest-vertex queries, including 753 exact-grid oracle cross-checks with no disagreement (sampled, not exhaustive); no production acceleration change. The separately read-only lab was verified against the fixed source for character, wardrobe, wind/weather, GNM loader, orient/plant, collide, chiton_lower, LBS, motion, sport waist fit, scene, schemas, athletic recipe and the imported diagnostic/test modules. The two missing diagnostic sources were loaded in memory directly from the fixed revision, not fetched during the script. The lab's unused sport display-cut helper file had a different blob (`b2c25b6e2d4809fea7dec9cee04e04560bac75a8` instead of `1575cefc4dc05674ae9b45d575346632bba4c2c5`), imported only by an unused display-cut diagnostic path; this experiment never calls it and never invokes Blender/Studio display or rendering. No raw assets, test meshes, source arrays, user photos or new dependencies were uploaded.

## Numerical results

All body, rest, joints, rotation and all-layer material input arrays were exactly equal. Actual root histories were fixed, so off means true zero force. The variable called `force` is an existing uncalibrated vector, **not** measured newtons or m/s airflow. The positive on vector is `(0.33424956, 0, 0.39834309)`, exactly the negative of the opposite on vector.

| Sample | Hem mean signed displacement along 40° (mm) | Any incoming lower-cloth max (mm) | Any resolved lower-cloth max (mm) | Waist max (mm) | Rim total (mm) |
|---|---:|---:|---:|---:|---:|
| zero at 1/24 s | 0 | 0 | 0 | 0 | 1957.34849 |
| positive, 1/24 s | +45.37056 | 45.50000 | 212.60221 | 25.25072 | 1957.57762 |
| opposite, 1/24 s | -45.37056 | 45.50000 | 154.50804 | 25.25072 | 1957.13811 |
| positive then off, 2/24 s | 0 | 0 | 0 | 0 | 1957.34849 |
| positive then off, 4/24 s | 0 | 0 | 0 | 0 | 1957.34849 |

All off-sample incoming lower vertices AND all layers' final posed coordinates are exactly equal to the matching always-zero history (and the initial sample). There is **no detectable memory or lag at these timestamps**; the response is already complete at the first on sample and entirely removed at the first off sample. We cannot infer a subframe timescale from these values; in fact the scoped source below has no corresponding state variable or time integration. Zero residual is not a measured material damping constant. A moving body may still change the apparent wind; it was deliberately frozen here.

The rim length happens to remain nearly unchanged (<0.012% variation), but material edge/area measurements and the top ring show that length alone does not validate cloth attachment or material geometry. Values below are absolute log ratios versus the **same** rest, without changing thresholds:

| Metric | zero | positive | opposite |
|---|---:|---:|---:|
| Edge p95 | .009874 | .030431 | .035569 |
| Edge max | 1.426973 | 1.601871 | 1.407353 |
| Area p95 | .001100 | .045790 | .060711 |
| Area max | 2.324698 | 2.111142 | 2.367981 |

The severe existing max values remain visible; even the p95s worsen in both directions. The waist realisation moves 25.25 mm: fixed material/source and body input **does not** imply a fixed sewn/pinned boundary in this evaluator.

| Finite pair family | zero deficiencies / strict crossing | positive total (new) | opposite total (new) |
|---|---:|---:|---:|
| Lower vs all skin, 8mm | 219 / 81 | 223 (209) / 80 (79) | 301 (301) / 78 (78) |
| Lower vs right knee, 8mm | 189 / 76 | 199 (185) / 80 (79) | 0 / 0 |
| Lower vs left knee, 8mm | 0 / 0 | 0 / 0 | 14 (14) / 0 |
| Lower vs belt, eligible 6mm | 22 / 0 | 19 (9) / 0 | 19 (5) / 0 |
| Lower vs chiton, same-rank descriptive 6mm | 0 / 0 | 48 (48) / 0 | 145 (145) / 35 (35) |
| Lower self strict (not clearance) | — / 13 | — / 5 (5) | — / 1 (1) |

The separate same-rank chiton_fold has no deficits or strict contacts in the three states. The right knee at zero wind here is **not** the 63-crossing earlier moving-body frame2 observation: the body-relative wind history and initial planting have been changed by this diagnostic hold. Neither the reverse wind's zero right-knee contacts nor the lower total whole-skin strict crossing counts are evidence of a repair (new contact-pair identities elsewhere are numerous). Full finite-triangle checks show serious existing and introduced errors after the ordinary resolver. The first positive input moves some cloth points >4.6 times the maximum imposed pre-resolver wind shift, and the negative input >3.3 times: post-resolution difference includes changed contact projections, not a physical aerodynamic motion. There is no valid continuous path, no all-condition nonregression, and no visual pass.

## Narrow cause in the exact code—not a tuning proposal

- [character.py:80–117](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/blender/lib/character.py#L80-L117) stores only previous **root, time** in `_WIND_STATE`. It uses them to estimate a bounded body velocity, not cloth momentum. Each evaluation rebuilds the garment from the rest body, skins, computes an immediate wind deformation, then calls pose/orientation and the collision resolver on that sample. No previous cloth position/velocity/constraint or strain history is carried into that function. The still body removes the only root-history input.
- [wind.py:55–70](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/blender/lib/wind.py#L55-L70) computes instantaneous directional/gust/relative velocity and authored time-dependent sine waves. [Lines 88–119](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/blender/lib/wind.py#L88-L119) apply offsets as functions of current skinned material height/radial distance, current force and time. Drapes get an extra 0.25 freedom weight including at the supported region; these are visual coefficients, not physical material quantities. With no turbulence/force the incoming cloth returns exactly to skinned cloth. [weather.py:90–96](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/blender/lib/weather.py#L90-L96) `wind_damp` is a scalar applied to current force, not the time constant of dissipative cloth motion.
- [chiton_lower.py:81–103](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/blender/lib/chiton_lower.py#L81-L103) creates a geometric annulus with hip/spine skin weights, not a sewn attachment or pinned time-dependent boundary. [collide.py:840 onward](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/blender/lib/collide.py#L840) projects the current mesh; no prior cloth state is supplied. [gnm_scene.py:285 onward](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/blender/lib/gnm_scene.py#L285) updates Blender from evaluated surfaces, not a claim that its renderer was run here.

The cause of *this* absence of lag is therefore lack of cloth state/integration in the examined evaluation path, not an overlooked damping slider. Hand-coded phase shifting or time interpolation of the returned vertices would not establish inertia/contact continuity. Before changing the actual garment require the [same-specimen material/attachment evidence](https://github.com/proofgauge/morphstage/blob/42efcace1b9fa301e85de21cdfd42b184efbb6fe/docs/cloth-material-identifiability-contract-20261225.md), verified material/attachment trajectories and independent contact/strain/area/finite-time gates including zero wind, opposing direction, held-pose and pulse histories.

Worst remaining faults (worst first): (1) finite body/layer/self contacts persist and new contact pairs appear; (2) attaching geometry and directional strain are uncontrolled with a nominally fixed pose; (3) no material momentum, settling or verified natural time response. This run is not a new implementation, calibration, physically realistic rendering, or commercial/artistic acceptance. No additional cost, no main change.
