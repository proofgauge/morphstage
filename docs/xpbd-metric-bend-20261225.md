# Rest-metric bending distribution: the short-ring strain is corrected, but coverage regresses — NO-GO

A single controlled candidate after the [area-mass experiment](xpbd-area-mass-20261225.md), prior diagnostic commit `95060fd1c17046e89c3f054896b89862f17cc097`. The prior area-weighted mass model eliminated compression violations, improved a body-source coverage proxy, but failed maximum extension (1.087556). We retain that area mass, edge metric, support, loads, real collider and every gate. Change **one bending model**, not time steps or a list of stiffness knobs.

![Actual authored-frame comparison](xpbd-metric-bend-curves-20261225.svg)

[Actual scalar results](xpbd-metric-bend-results-20261225.json) include old/new recorded curves, all internal-state extrema, calibration/near-edge audit, and actual CPU projection hashes. The chart contains measured scalars, not private coordinates or model imagery. Its XML was checked; no raster/subjective visual view was performed in the read-only environment.

## Fixed actual physical reference

Exactly the previous real Greek chiton free-hem strip in the official 4.0 GNM pack: same source IDs 120–519, 400 vertices, 720 actual material triangles, 1120 genuine edges, 40 top-cut pinned points. Exact bd97 source/official weights and real idle .36 s pre-collision pose, youtube_safe linen. Actual static official skin 31,750 v/63,496 triangles and the same genuine chiton/fold/belt/sandal colliders. No body reconstruction, geometry alteration, remeshing, per-frame rest, pin change, asset upload, production/Studio edit, additional library, or native Blender cloth integration. Installed Blender supplies its actual BVH; the dynamics are the isolated XPBD prototype.

Same actual area mass rho=.18 kg/m², same total mass, exact area-based membrane K=500 N/m edge compliance, same gravity, normal relative-air pressure (2 m/s experimental pulse maximum along 40°), same damping and friction proxy, 120 Hz fixed integration, eight solver passes, static body and same exact contact signed-distance/cache/clearance implementation. The source repeats fixed source/official pack checks, actual contact BVH, original body-source coverage reference and area mass conservation. This is a bounded cropped-strip probe, not the full lower/belt pair nor a moving knee/route acceptance test.

Previous area zero passed all bounded gates. Previous area pulse retained 100% of the original body-source subset and corrected its earlier compression failure; it still failed extension and the conservative nearest-cover body-source proxy.

## One analytically defined distribution change

The prior bending proxy used a uniformly weighted cosine residual on 720 actual ring/longitudinal triplets: old energy = .002 J/2 × (cos(theta)-cos(theta_rest))². Its local stiffness degenerates near a straight material line and it has no tributary area/material-length factor. A short ring adjacent to a curved fold can therefore be nearly unresisted beside a relatively stiff localized bend. This is one plausible contributor to the observed concentration, not established as the sole cause.

For the same ordered triplet i,j,k, define material tangents u=(x_j-x_i)/||x_j-x_i|| and v=(x_k-x_j)/||x_k-x_j||. Use the dimensionless, smoothed turn chord c=sqrt(||v-u||²+epsilon²) (epsilon=1e-6). Near straight material c approximates turn angle; it remains rotation invariant and better conditioned than a cosine change of a straight line. It is an unsigned bending proxy, **not** a true signed dihedral shell law or a calibrated historical textile.

Use **exact rest values** h=(L_ij+L_jk)/2 and A_b=half the center vertex tributary area, per ring or longitudinal direction. Impose one local XPBD residual c-c_rest and energy 1/2 D*A_b/h² × (c-c_rest)². This balances the bending proxy by actual rest length and area rather than globally increasing stiffness. Since cos(interior)=(c²-epsilon²)/2-1, the prior infinitesimal chord stiffness is K_old*c_rest². Select D **once** so sum(D A_b/h²)=sum(K_old c_rest²) over all 720 genuine triplets. Equality of this aggregate infinitesimal coefficient for equal small chord perturbations does not imply identical dynamic bending energy.

The actual rest audit yields:
- Both aggregate effective values **.0518333205142 J** (numerically equal). D=.000119685494 J; no global increase in that aggregate.
- h range 18.683–104.639 mm. The previous effective local coefficients range approximately 5.89e-15–.0012633 J; new 1.587e-5–.00022166 J. It avoids nearly zero straight-part stiffness while reducing heavily weighted folds.
- Previous worst ring extension edge 198–199, with genuinely adjacent triplets:

| Source triplet | h (mm) | rest turn chord | Previous effective coefficient (J) | New (J) |
|---|---:|---:|---:|---:|
| 196,197,198 | 20.852 | .001045 | 2.1841e-9 | .00020078 |
| 197,198,199 | 19.796 | .064273 | 8.2620e-6 | .00021225 |
| 198,199,160 (wrap) | 18.683 | .435169 | .00037874 | .00022166 |
| 239,200,201 | 48.244 | .139399 | .00003886 | .00008328 |

This is a significant local redistribution of bend energy, correcting nearly straight adjacent material segments and reducing the high-curvature concentration. It is not an arbitrary global stiffness search and may affect the rest of the geometry; the actual zero-wind regression below makes that tradeoff visible.

**Independent analytical check:** derive the gradient from the two normalized tangents and their difference. On 12 actual material triplets, including the worst short-ring neighborhood, finite-difference max absolute error converges from .106393 at delta 1e-6 m, .00106838 at 1e-7 m, 1.07013e-5 at 1e-8 m, to 2.78075e-6 at 1e-9 m (1e-10 leads to cancellation error 8.24860e-6). The final strict check at 1e-9 m and absolute tolerance 1e-5 passes. The complete actual rest chord vector remains equal after rigid rotation + translation within 1e-12. This corrects a too-large finite-difference step near the almost straight triplet, not a material acceptance threshold. Topology, triplet count and deterministic group colouring remain unchanged.

## Actual two-arm result — 242 internal states, 50 authored frames

One area-mass zero and one matched area-mass pulse, same gravity-relative-air law and fixed 1 s clock, independent body contact / source-coverage sampling and no additional settings search. Compare against the recorded exact prior area-mass trials, not the failed uniform mass model.

| Experiment | Internal min edge | Internal max edge | <.92 count | >1.08 count | Retained original body-source proxy | Max proxy pokes |
|---|---:|---:|---:|---:|---:|---:|
| Prior area cosine zero | .977738 | 1.025526 | 0 | 0 | 100% | 0 |
| **Metric-bend zero** | .976514 | 1.025437 | 0 | 0 | 100% | **30** |
| Prior area cosine pulse | .936886 | **1.087556** | 0 | **25** | 100% | 1004 |
| **Metric-bend pulse** | .944816 | **1.078275** | **0** | **0** | 100% | **3053** |

All 50 newly tested authored frames: body vertices / original edge midpoint / triangle center penetration max 0/0/0, true body triangle BVH intersection count 0, nonadjacent cloth triangle overlap 0, all genuine other layer triangle overlaps 0, pin max displacement 0, hem min Y positive (.125653 zero / .122447 pulse). The prior area-mass compression improvement is retained, and **both new arms pass the unchanged true every-internal-step strain range**.

The actual worst pulse stretching edge remains the same short original ring **198–199**, material length 20.7185 mm and unchanged edge stiffness 544.1539 N/m. Prior max 1.087556 at .700 s (+1.81403 mm stretching); new max 1.078275 at .716667 s (+1.62173 mm). The absolute reduction is .19230 mm (10.6% of previous excess length), enough to cross the original 1.08 relative limit **without relaxing it**. This is a directly demonstrated effect of the single bending-distribution change on that short-edge strain. The new zero worst edge 228–268 is the same longitudinal edge as the prior zero (.058333 s), with nearly unchanged maximum.

However, the new bending distribution **regresses the conservative body-source coverage proxy in both arms**. The zero arm has 30 proxy pokes at .75 s despite no actual body contact correction or triangle overlap; earlier zero had none. The pulse has 3053 proxy pokes at .75 s and 2763 at 1.0 s, versus prior maximum 1004. Body contact projections increase 958→2748 (counts across iterations, not distinct faces), while actual output body/other/self intersections stay zero. The source proxy is the exact earlier spine-facing nearest-cover measure on the same 21,611 originally covered actual body vertex/face-center samples; the observed positive values are **not asserted to be real skin-triangle intersections**. Neither its source coverage threshold nor proxy poke rule is waived. The reference does not test actual complete inner garment pairs. Both new arms fail the combined unchanged bounded gate.

## Motion and visual evidence

Matched zero/pulse initial and through-.25 s geometry are exactly equal (maximum difference 0 mm). The active field response has a correctly signed horizontal component at the sampled times and remains after airflow returns to zero:

| Time | Prior area RMS / signed wind mean | New metric-bend RMS / signed wind mean |
|---|---:|---:|
| .5 | 26.613 / +21.198 mm | 29.195 / +23.086 mm |
| .75 | 97.197 / +67.560 mm | 121.239 / +78.011 mm |
| 1.0 | 66.495 / +26.469 mm | 100.153 / +44.088 mm |

New residual RMS after force returns to zero is about 50.6% larger; that is a changed motion response, not proof of natural drape. Compare gravity-only evolution separately: prior area zero mean hem displacement at t=.25/.5/.75/1.0: 6.20/10.63/9.95/8.18 mm; new metric-bend zero 7.07/16.18/15.66/11.05 mm. It changes more than the targeted worst edge; do not treat short-ring correction as a localized visual improvement. No full replay or long decay measurement beyond this matched prefix; motion and contact under moving bodies not evaluated.

12 actual CPU cloth-only projection views (2 arms × frames 1/13/25 × front/side) were generated inside the process. Montage 400×1056×3 PNG SHA-256 `f00d996c41db4fb3c5361a1f6ba50fa01f7fcac1169eecb50bae945656cbe3f8`. Both initial views equal previous area initial; later images differ. No images were saved/exported or directly viewed in read-only lab. An optional private local PNG output is provided, not a visual quality pass. All numeric curves above and in JSON are scalar observations.

The contact BVH cache was unchanged. Per arm 2,150,400 body sample visits; zero exact queries/certificate skips 2240/2,148,160; pulse 11,166/2,139,234. This is a geometric safe-distance broad phase, not a continuous collision guarantee. Wall times 132/221 seconds include actual sampled checks and concurrent lab load; not an isolated speed comparison.

## Decision and next constraint question

**NO-GO.** The single actual candidate corrected the short-ring transient and preserved the successful area-mass compression behaviour, so the metric-distribution hypothesis has meaningful positive evidence. It simultaneously transfers the problem to the conservative coverage observations and makes contact/hem motion less controlled. The new no-wind regression alone is sufficient to reject adoption. This proves why testing only material maxima or wind-only frames would select a bad system.

Stop this bending variant, no parameter grid. A next diagnostic should localize *the mismatched actual coverage source and active contact distribution*, compare the exact same previously covered body sample against true triangle geometry and its nearest-cover representative, and identify whether coupled structural/contact constraints or the shape of the folds causes the proxy failure; distinguish conservative radial-proxy observations from confirmed triangle crossings while retaining both gates. Future safe correction must satisfy material, actual contact, old coverage and movement response simultaneously, not just shift load from compression to extension or from edge/curve to contact. Do not skip the failed zero arm, weaken a coverage or material threshold, redefine the material, or assume visual realism from positive wind displacement. Actual complete garments, moving knee/route-relative wind and Studio parity remain separate mandatory work.

## Reproduction

Fixed same authorized lab checkout and official local pack, installed Blender as triangle BVH/NumPy only. No new dependency, disk cloth bake, CI or asset write. All actual solver data stay local. Source includes actual gradient validation and same contact visit-count assertion from the previous reference, fixed wind comparison and scalar observation. Optional image output is exclusive and local only; not exercised here.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
    --python tools/diagnose_xpbd_metric_bend.py
```

With separately authorized local output, append `-- --local-render-dir /private/local/cloth-reference` (existing private 0700 directory outside the checkout). Exclusive 0600 diagnostic PNG; never upload source model, coordinates or private imagery.
