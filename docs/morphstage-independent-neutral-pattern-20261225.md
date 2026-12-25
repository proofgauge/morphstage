# Independent six-panel neutral sports top, measured seams, geometric fit HOLD

2026-12-25 JST. One independent neutral pattern topology experiment following the held global material projection 9f95b2e0. **No arm raise or motion is attempted.** Real GNM neutral source and existing sport top provide measurements only; no source skin vertex correspondence, bone weights, pose-dependent deformation, collision projection, physical stiffness, extra cloth or changed outfit setting. Old body and bottom, runtime, thresholds and main stay unchanged. Numerical study uses NumPy and the already installed SciPy 1.17.0 research environment for sparse harmonic chart mapping (no package installed, no runtime dependency).

## Real garment evidence observed directly

Read on 2026-12-25:

* Wakako Hiraoka (1980), [The Intersection of Sleeve and Bodice](https://www.jstage.jst.go.jp/article/jhej1951/31/3/31_3_179/_pdf/-char/en#page=3), Fig. 2 p.181 directly viewed. Separate bodice/sleeve 3D intersection construction from multiple sections, not a copy of skin topology; attachment curves depend on actual bodice silhouette and sleeve orientation.
* Yukiko Higuchi, Kimie Yamada, Hiroshi Isoda (1981), [Geometrical Development of the Pattern for the Sleeve Top](https://www.jstage.jst.go.jp/article/jhej1951/32/3/32_3_216/_pdf/-char/en#page=2), Fig. 1 p.217 and Fig. 2 / Table 5 p.218 directly viewed. Actual upper-arm and sleeve dimensions, approximate elliptic sleeve geometry, separate attachment angles and developed cap curve. Joining length and cap shape are related but are not interchangeable. This supports separate panel geometry and measured seam design.
* Yoko Ohashi, Yaeko Sumita, Yuko Tanaka (1982), [Study on the Fitness of the Swing of Ragran Sleeve](https://www.jstage.jst.go.jp/article/jhej1951/33/2/33_2_90/_pdf/-char/ja#page=2), Fig. 1–4 p.91 and Figs. 5–8 p.92 directly viewed. Front/back sleeve construction curves and side photographs of sleeves on real wearers with different arm swing characteristics demonstrate why a legitimate fitted pattern is not merely a skin-derived shell.
* Prior Makabe 1988, Takahashi 1974 and 1975/1983 garment suspension studies remain relevant for shoulder/axilla ease and later motion; no motion in this experiment.

All X/Y measurements and garment opening lengths below are **ours** from the exact neutral morph/garment fixture. No dimensions, garment patterns, photos, fit coefficients or models copied from the articles. The new six-panel joining arrangement is ours, motivated by the independent raglan principle (front/back bodice, front/back right sleeve, front/back left sleeve). The flat cyclic disk charts below are **one explicitly limited numerical flat pattern experiment**, not a claimed conventional raglan draft.

## Static true neutral measurement

Official prepared C source, Athletic morph applied with **empty pose-corrective map**, no FK/LBS or subsequent collision. Existing sport_set, sleeve_length=1.0 resolved unchanged, raw neutral top/bottom as material measuring jig; do not confuse this with the *posed and collision-resolved* lower 8/6/14 vertex PASS from prior experiments. Neutral source body / lower garment remain byte-unmodified. Orthographic rendering at fixed angles uses same real neutral body and old lower layer.

Actual horizontal center-containing section candidates at 25/50/75% of measured neutral hem-to-neck height (ours sampling, not anatomical bust/waist landmarks):

| Height mm | Body perimeter / lateral width / depth mm | Old garment perimeter / lateral width / depth mm |
|---:|---|---|
| 1150.877 | 1122.124 / 386.158 / 313.829 | 1248.211 / 426.813 / 357.724 |
| 1279.181 | 1050.121 / 343.373 / 301.476 | 1185.777 / 382.092 / 343.538 |
| 1407.485 | 1657.029 / 644.259 / 298.733 (shoulder/arm-mixed section) | No simple center-containing closed component |

Last station is **not** a pure torso circumference requirement. The lack of an unambiguous top section near the shoulder illustrates why a single cylindrical sizing rule is insufficient. No new ease based on these section sizes.

## New sewn topology (single candidate)

1. Original **garment material** measurements, four physical openings: hem, neck, two cuffs. Split the measured garment faces exactly by a center-plane through actual hem/neck material centroids (slope 0.0152347436), no body per-vertex mapping. 672 added measurement cut nodes, front/back measurement faces 7,717/8,293, exact area conservation. Extract the four actual shared seam rails: neck→cuff shoulder/sleeve top and cuff→hem underarm/side on each side. Their physical paths are derived from the measured garment, not copied external patterns. 
2. On each front/back neckline arc choose a declared geometric quarter-arc notch on each side, at source measured arclength. Select the highest interior point of the corresponding cuff→hem rail as the axillary junction. A native garment graph shortest interior path between each notch and axillary junction yields four raglan seam measurement curves. The separated measurement patches are the six expected topological disks: front/back bodice and front/back sleeve on both sides. No skin label association. Shoulder rails connect neckline↔cuff, hem rails cuff↔body hem; raglan boundaries connect neckline↔axilla and are shared bodice/sleeve seams.
3. On each disk define one flat cyclic polygon from its **measured** boundary segment lengths. Solve radius r such that sum 2 asin(l_i/(2r))=2π, so each boundary **chord** preserves its 3D neutral segment length exactly. Thus shared seam segment lengths are equal in both independently flat charts, not merely aggregate perimeter. Positive-weight harmonic chart of the measurement patch is used only to read material measurements at new independent points (SciPy sparse solve); no source body vertex IDs, skin weights, old interior vertex IDs or old faces survive into the new panel lattice.
4. Each new panel's independent four-ring radial lattice (numerical sampling, not material allowance) and center are mapped by sparse piecewise barycentric measurement interpolation to the neutral old garment reference. Shared boundary points are welded by exact material IDs. There is no animated skin mapping. This is a new **panel topology from neutral garment measurements**, not independent physically solved geometry from textile forces. Test the flat chart's every edge length against its neutral 3D mapped counterpart; large distortion is a legitimate manufacturing failure, not a permission to stretch the cloth. This candidate is a controlled geometry/topology precursor, not a verified pattern-cutting solution, entirely new source geometry, or certified clothing.

Actual measurement seam lengths: upper rails left/right 649.960/648.850 mm; underarm-side rails left/right 851.557/838.585 mm; raglan front R/L 245.205/248.481 mm, back R/L 359.809/354.824 mm. Front/back raglan paths are separate seams, not meant to be sewn directly to each other: each bodice/sleeve seam pair retains the identical physical segment lengths.

## Real assembled result

- Old neutral source top 14,674 original triangles. New 6,428 vertices, **5,400 independent interior vertices**, 1,028 source boundary measurement vertices (exact seam/opening references only), 12,586 triangles. 762 exact welded sewn edge pairs: maximum independently flat seam edge mismatch **1.185e−12 mm**. Nonmanifold edges zero, exactly four intentional physical openings; no additional loose boundary edges. The topology is a real sewn closed-around-the-body shell with the four required openings, not a watertight solid garment or fabricated proof of fit.
- All actual neutral user opening perimeters are retained within numeric roundoff: hem **1781.407849 mm**, neckline **983.357459 mm**, right cuff **314.325597 mm**, left cuff **319.536677 mm**. No length added to these boundaries.
- Across the six independent flat panel edge sets (shared seams counted in each adjacent panel), **17,772/19,778** exceed the 0.01 mm metric comparison band after lifting to the neutral measured three-dimensional contours. Worst absolute edge change 72.202632 mm (back bodice). Front sleeves have edge-length ratios as low as 0.080631 and up to 2.336469. These are panel-wide edge ratios relative to the numerical *flat* charts, not cuff size, material coefficients or permissible stretch. All independently sewn flat boundaries can agree while the 2D→3D interior metric is grossly incompatible. Cyclic chart shape is deliberately inadequate as a commercial garment pattern: real sleeve cap, differential development and bend/drape must be designed instead.

This failure of the chosen flat chart proves neither that all six-panel sewing layouts fail nor that every independently drafted fit is impossible. It proves seam-length matching and topological closure alone are insufficient; a genuine pattern design must also have a credible intrinsic surface metric and finite-body/layer clearance.

## Static finite neutral body/lower-layer audit

Unchanged hardened finite triangle diagnostic from d257e496b034d9f9ff9659bd21f1be831b03de45 (already exact blobs in parent research branch). All actual triangles of each top, complete actual neutral skin and bottom; original 8 mm/6 mm numeric clearance and uncertainty bands unmodified. Old and new **different triangulations**, so these pair counts are not a one-to-one contact severity metric and no pair-ID delta or claimed repair is inferred.

| Full neutral top | Old raw neutral | Six-panel candidate |
|---|---:|---:|
| Body strict finite crossing pairs | 60 | **325** |
| Body below 8 mm (outside band) | 4,429 | **10,336** |
| Bottom strict finite crossing pairs | 0 | **190** |
| Bottom below 6 mm (outside band) | 4,150 | **2,658** |
| Body broadphase pairs checked | 54,880 | **532,956** |
| Bottom broadphase pairs checked | 5,495 | 5,473 |

Raw neutral old bottom has 3,833 boundary contact/near and 317 coplanar overlap/near; the chosen new shell has 1,410 boundary contact/near and 190 strict crosses. A lower count of different-topology below-clearance lower pairs is **not** a pass; absolute overlap/band failures are decisive. Candidate independent panel lattice's long interior radial triangles cause a large broadphase burden despite lower face count, another practical failure. No further self-contact/dynamic audit performed after the absolute static gates failed. No physical pass or signed solid containment claimed.

Oriented topology is valid in the artificial closed-shell check. Actual neutral top areas old 1.085287666 m² → candidate 1.088388979 m². Four artificial centered caps yield signed closed-shell proxy 76.478040 L → 73.783035 L, not a material volume or physical air volume, and crossings invalidate interpretation as body enclosure. Opening topology is independently exact.

Directly inspected matched old/new real static neutral image: source shirt is smooth-ish but visibly skin-derived. New independent panels introduce triangular faceting over chest, distorted shoulder/sleeve folds, uneven seam ridges and green lower garment visible through/over the waist region. These are not cloth realism improvements. Old/new same body, lower garment, 0/-45° viewing geometry and debug light. Static seam closure is technical evidence only, visual/material/contact quality fails.

## Decision

**HOLD and stop before any pose or animation.** Six sewn panels and all opening dimensions agree exactly, but the chosen flat material chart cannot be lifted to neutral shape without severe strain, and finite contact fails. A generic cyclic chart is not a cuttable fitted raglan pattern: next legitimate pattern work must construct non-circular developed shapes and localized fit/ease from actual independently measured material constraints and a valid contact-free neutral fit, not preserve skin-shell geometry as a flat pattern by assertion. No source garment changed or replaced.

Worst remaining faults, worst first:
1. The numerical flat panel charts cannot realize the measured static shape at native material length; exact matched seam edges do not preserve interior metric. Severe side/sleeve and bodice length-ratio error.
2. Neutral full finite body/layer contact fails, including actual new strict crossings. The raw neutral source itself has existing overlap; no motion should be tried until a physically clear static reference exists.
3. The new source-measured radial mesh is visibly faceted with jagged seam ridges/waist overlap, and large triangle AABBs waste work. Its positive oriented shell topology and matching sewn edges are not proof of realism, physically meaningful drape or a valid garment.

Reproduction (existing pinned official source/legacy pack, existing SciPy 1.17.0 in research environment):
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/diagnose_independent_neutral_pattern.py --weights /path/to/gnm_body.npz --asset-dir /path/to/legacy-pack --draw
```
Synthetic cyclic boundary exact metric control PASS. First execution exposed a diagnostic-local variable name collision; corrected that code bug, no dimension/layout/geometry strategy tuned. One final exact candidate execution exit 0. Real neutral CPU evaluation 144.040 s excluding initial official source build/render; no new package installed, no motion. Derived image 800×720, SHA256 e2937301f121c8a737111cc2807307ca0489ca1b930b1c355f27fc39158d3692. Flat debug diagnostic, not rendered textile beauty or photo; no source geometry/weights exported. Exact research files only, no main update.
