# Exact coverage / triangle-order replay: distinguish proxy flags from actual drape exposure

This diagnostic does not change or retry the physical solver settings. It compares six identical-state checkpoints of the previously recorded actual area-mass cosine and metric-bending experiments ([area mass](xpbd-area-mass-20261225.md), [metric bend](xpbd-metric-bend-20261225.md)). The metric candidate previously corrected all true-material strain failures but was rejected because the conservative old body-coverage proxy became worse. The question is now **which source is actually in front of which cloth**, and whether the proxy identifies geometric penetration or visually/newly uncovered material.

![Actual scalar source and contact comparison](xpbd-coverage-order-curves-20261225.svg)

[Measured scalar records](xpbd-coverage-order-results-20261225.json) include exact-checkpoint replay matches, actual triangle direction/nearest order, source ray classifications, actual depth-ray pixel counts and contact-location histograms. The scalar SVG was XML-checked (no private model imagery); no subjective visual/raster inspection performed in RO lab.

## Exact input, replay provenance and unmodified proxy

The earlier read-only runs did not retain raw trajectory arrays. They cannot be reconstructed from scalar documentation or PNG hashes. Replay the **same** two already evaluated solvers in the same fixed lab code/official assets, collecting only .75 s zero and .75/1.0 s pulse checkpoints in one process. All arrays remain local, never committed/exported. Exact fixed bd97 source-blob and official GNM pack checks are preserved. Old and metric bending functions are those from their prior diagnostic sources, with only scalar observation of actual contact added. Every one of the six snapshots matches the previously recorded hem displacement/edge extrema/hem height to 1e-8 scalar tolerance and **exact** cumulative body projection counts. The old proxy poke counts are also checked exactly at every snapshot. This is a deterministic diagnostic replay of existing physics, not another setting search or a new all-frame safety claim.

The authentic reference is the same 400-vertex/720-triangle lower chiton free-hem strip, 40 pinned boundary vertices, unchanged true material, area masses and force, actual posed 31,750-vertex/63,496-triangle official skin, and genuine upper chiton / fold / belt / sandals. Existing body source sampling includes those skin vertices + triangle centres (95,246 samples). From the reference t=0 strip, take the identical original **21,611 proxy-covered body sources** (7,204 skin vertices and 14,407 triangle centres; all their actual source normals valid). The legacy `_covering_contacts` chooses a nearest usable triangle within **0.42 m** and excludes triangle-corner grazes. Its sign is (source - closest point) dot the **horizontal spine-away direction at that triangle's centre**. It does not use the triangle material normal or the source's original skin normal, nor require a ray from source to cross a fabric face first. Retain the same signed >0.5 mm criterion, same reach, same source IDs. No old threshold or implementation is altered.

The original `covered_poke_count` is for ordered inner/outer garment surfaces. Our prior isolated-strip use of it over **body skin sources** was deliberately conservative. Its flags are neither direct body-mesh intersection observations nor proof of visible pixel exposure. This diagnostic adds independently measured body/source/view evidence without removing the old proxy from acceptance. No complete garment/inner pair production gate is replaced.

## 1. Actual triangle contact location and orientation

The scalar observer runs on exact existing body BVH projection candidates, recording only nonzero inverse-mass contact activations (not unique triangles or independent collisions). Source regions are the genuine skin source/face-center summed dominant joint influences. Original cloth material row IDs are retained; projections are not reassigned based on distance.

| State | actual contact projections | right knee/shin | left knee/shin | active original cloth rows |
|---|---:|---:|---:|---|
| Old zero .75 | 0 | 0 | 0 | none |
| Metric zero .75 | 0 | 0 | 0 | none |
| Old pulse .75 | 664 | 594 | 70 | 8–12 |
| Old pulse 1.0 | 958 | 692 | 266 | 8–12 |
| Metric pulse .75 | 1607 | 1283 | 324 | 8–12 |
| Metric pulse 1.0 | 2748 | 2276 | 472 | 7–12 |

During each pulse, the minimum signed Euclidean distance at a projected contact is **positive**: old +3.819 mm, metric +3.074 mm (inside the existing 8 mm clearance margin, not a confirmed body penetration). Average projection direction dot actual oriented body face normal is about .999; at .75 the old/new means .998975/.998566. Existing BVH actual body, nonadjacent self, all actual other garment triangle intersection counts **0 in all six replayed snapshots**, as in prior authored-frame checks. These findings distinguish increased physically close knee/shin support contacts from the separate, sometimes distant spine-facing proxy flags. They do not certify collision between arbitrary unseen times.

## 2. Exact source ray ordering

For each of the same 21,611 original proxy-covered sources:
- Cast the outward **original actual skin normal** (original skin vertex normal or normalized face-center average) and a second **source**-spine-radial direction, rather than the selected proxy winner's face-centred radial vector.
- Use the same **0.42 m** target reach. From a 10 micrometre numerical ray-origin offset, actual triangle BVH ray cast against target fabric, original body and genuine other garments. Distinguish target fabric in front, actual body self-blocker, actual other garment blocker, no forward hit within reach, or numerical indeterminate. Near-concident ray depths are indeterminate, not scored as cover. These classifiers do not enlarge the old reach or alter the old criterion.
- Preserve the exact initial ray-confirmed source IDs. For each candidate report how many of those original confirmed target sources are still covered by the target before a blocker. This is a separate directional geometric coverage observation, not an assertion that lack of hit in one direction necessarily gives visible skin in every camera.

In the initial state, **8,388** old-proxy-covered sources are actually confirmed target-first along their actual skin normals; 6,643 have no target/blocker hit within reach, 868 are body-blocked, 5,712 other-garment-blocked. Along source-radial rays only **5,581** are target-first; 4,611 no hit, 5,993 body-blocked and 5,426 other-garment-blocked. The original proxy's 21,611 tally is therefore much broader than physically confirmed forward-ray target coverage.

| State | Old proxy flags | Retained original actual normal target-ray coverage (8388) | Retained radial target-ray coverage (5581) | Baseline normal rays now lost |
|---|---:|---:|---:|---:|
| Old zero .75 | 0 | 99.678% | 100.000% | 27 |
| Metric zero .75 | 30 | 99.309% | 100.000% | 58 |
| Old pulse .75 | 1004 | **94.456%** | 99.212% | 465 |
| Metric pulse .75 | 3053 | **92.132%** | 99.552% | 660 |
| Old pulse 1.0 | 655 | 98.307% | 99.624% | 142 |
| Metric pulse 1.0 | 2763 | 96.209% | 99.928% | 318 |

Normal-ray reference retention at .75 is below **95% in both pulses**. The metric candidate worsens it; cannot simply excuse that candidate as a proxy artifact. Radial and normal rays are different geometric quantities; neither may silently replace the other.

### Why the body proxy is not a direct penetration or loss-localization map

At metric pulse .75, 3053 positive legacy flags:
- 693 actual skin-normal rays hit the target cloth before other surfaces; 59 body-blocked, 950 other-garment-blocked, 1351 no hit within reach.
- 1980 have positive old spine sign but the chosen closest cloth point is in the outward halfspace of the source's actual skin normal; 1155 are on the inner side of the winding-oriented actual winner-face plane instead of crossing it. 983 winner material normals oppose the old face-centred spine direction. For 318, the exact geometric nearest triangle is different from the proxy winner that discards corners.
- The positive proxy sign median is 14.544 mm while its closest-winner distance median is 118.309 mm. 1837 flags are at the right foot, 800 right knee/shin; 2439 winners lie in material row 11. Real projection contacts are instead overwhelmingly around both knee/shin and rows 8–12. These are different kinds of geometric relations.
- Of the **660 initial normal-confirmed sources lost**, only 104 are flagged, while 556 are not. These losses include right knee/shin 282, right foot 168, left foot 69, left knee/shin 63, right thigh 78. Thus a corrective solver that blindly acts on the 3053 flags would miss most true normal-ray coverage losses and drive many already covered or otherwise blocked sources.

At metric zero .75, all 30 flags are left foot versus material row 11, at closest distances 103–111 mm, despite no actual body contact correction and no actual triangle intersection. Nineteen blocked by other garment along actual normal rays, 23 along radial; none are the original confirmed normal rays that were lost. Normal-ray loss of 58 has no corresponding proxy flags. This is strong negative evidence against interpreting the old body-spine proxy flag count as a direct skin crossing or visible exposure count. It does **not** waive it.

At old pulse .75, 465 originally confirmed normal rays are lost and only 12 are flagged. At metric pulse 1.0, 318 such rays are lost, 59 flagged. See complete actual scalar ray states, winding/sign distributions and source region counts in the results JSON. No geometry IDs were exported beyond generated-material row/source categories.

## 3. Actual five-view visibility order (not hypothetical closest-face proximity)

Use the existing 176×200 fixed CPU diagnostic camera scale/centre at yaw 0, +90, −90, 180 and −35°. For each pixel, cast an orthographic ray through the actual body and same genuine other clothing collider triangles. Exclude pixels in which body would already be occluded by another garment. Determine whether the actual target strip is closer than the body at that exact pixel. Keep the **original target-covered actual body pixels** as the comparison mask. Body-ray visibility is independent of the outward-source-normal rays.

Initial target-cover counts per view 1416,727,729,1425,1417 (5714 view-pixels total, a sum of views not unique body points). Exact candidate newly visible original covered body view-pixels:

| State | Front | +90 | −90 | Back | −35 | Sum (of 5714) |
|---|---:|---:|---:|---:|---:|---:|
| Old zero .75 | 0 | 0 | 0 | 0 | 0 | 0 |
| Metric zero .75 | 0 | 0 | 0 | 0 | 0 | 0 |
| Old pulse .75 | 8 | 0 | 7 | 6 | 12 | 33 |
| Metric pulse .75 | 10 | 0 | 5 | 5 | 12 | 32 |
| Old pulse 1.0 | 0 | 0 | 5 | 8 | 0 | 13 |
| Metric pulse 1.0 | 4 | 0 | 2 | 4 | 7 | 17 |

All these fixed view-specific retained pixel fractions exceed 99%. At .75 the metric candidate's 3053 proxy flags vs prior 1004 are not accompanied by a comparable pixel exposure increase (32 vs 33). The source-normal geometric coverage loss is nevertheless real in the specified direction, and worsens (660 vs 465). The two observations emphasize **order, direction and actual source correspondence**, rather than count of approximate signed nearest faces. Five bounded camera views and directional samples do not certify other viewpoints, a smooth visual drape, actual full costume, or continuous animation.

The actual occlusion masks were generated privately in memory: 6 states × 5 views, 1200×880×3 montage PNG SHA-256 `45f555320a14a68b88346372d4dd9e0c08a1e2d7ade621f0f736875049670d23`. Retained old body-cover pixels green, actual newly visible old body pixels red, newly covered body pixels blue. This is true triangle-depth classification, not a synthetic drawing. No actual private image was written or externally sent; a subjective visual inspection did not occur in the read-only run. Optional local-only private output is included in the source for authorized review.

## One next root design: material-corresponding transverse cover feasibility, not another bend sweep

The new metric-bend candidate solves short-ring true strain in the bounded pulse, but loses confirmed normal-ray coverage in the knee/shin–foot region, and has worse old proxy counts. Its active body contacts are safely near-margin knee/shin, not hundreds/thousands of actual skin crossings. The prior old cosine area-mass variant also misses 95% confirmed source-ray coverage at .75; neither is eligible. **No adoption, no threshold edit.**

Prepare one **coupled geometric feasibility candidate** before any further free cloth motion:
1. Retain the fixed original 8388 confirmed normal-ray source identities, their original actual cloth-hit face IDs (available in-process as `init_ray["normal"][1]`), and their original material topology. Select the actually lost source region and group nearby original hit faces into a continuous material patch using original triangle adjacency (first focus right knee/shin, largest .75 source region). Do not drive distant foot flags, substitute a different nearest face every frame, or pin every body sample. A full coverage check still includes *all* source IDs, not just the selected representatives.
2. For each representative lost ray j, maintain its actual source location p and authentic outward normal n. Define permissible ray segment r(t)=p+t*n, with the same reach, ending before an actual closer body/other-garment blocker. For a baseline-corresponding material triangle or its adjacent patch, find the closest actual triangle point q(b)=sum(b_i*x_i), b in the triangle simplex, to that permissible ray segment, minimizing squared distance over free barycentric b and permitted t. If the material patch already intersects in front, **no constraint activates**. Otherwise the residual is transverse offset ||q-r(t)||, not an arbitrary old proxy signed value.
3. One candidate feasibility solve may impose the one-sided missing-coverage distance together with the original mass-weighted material edge, bending, pin and actual body/inner collisions in the same bounded constraint pass. At the current closest point, the geometric gradient is b_i*(q-r)/||q-r||; inverse-area mass correction shares motion among material vertices. Optimize b and t each update, so the ray can slide on the patch and cloth has free normal standoff; **not** a skin-attached vertex tether. Cluster representative rays by actual original material patch to avoid driving thousands of redundant constraints. This is a local feasibility/initial-drape design test, not a new permanent artificial force or a per-frame rest rewrite.
4. Keep the prior metric-bend true rest and area masses. Any unresolved collision or strain, old proxy failure, body-source normal-ray retention below 95% at required states, view coverage loss below a declared fixed comparison retention, old complete garment-layer failure, self-overlap or unacceptable motion means no adoption. The old legacy garment proxy and this body's previously imposed proxy are not silently changed or waived. If the geometry cannot satisfy both the real body coverage evidence and the conservative old body proxy, document the mismatch; changing coverage policy would require explicit scientifically supported evaluation-contract review rather than a hidden tolerance change.
5. Prove a nearby physically plausible **static/short-state feasibility** before a dynamic route simulation. Do not maintain hidden coverage tethers during final movement: on release, correct material/support/contact should reproduce the coverage naturally. If it cannot, redesign fixed material/cut or actual support correspondences rather than pushing the cloth every rendered frame. Only then extend to real moving knee, full garment inner layers and route-relative wind.

This targets actual forward-ray loss using material correspondence rather than global stiffness/iteration/pinning or reinterpreting nearest radial flags as collisions. Actual baseline hit mapping and source groups can be generated in-process by the saved diagnostic; this proposed coupled candidate has **not been implemented or executed**. No claim of feasibility is made.

## Reproduction and limits

In the fixed previous lab checkout with authorized official real pack, installed Blender offline and no new package. This script replays the two unchanged old/new simulation kernels in one process, taking only six checkpoints; all actual arrays stay in memory. Extra scalar-only histogram/angle and depth-ray analysis, no new physical parameters. Source is diagnostic only, no native renderer integration, no main or CI changes, no actual cache export.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
    --python tools/diagnose_xpbd_coverage_order.py
```

Optional expressly authorized local output: append `-- --local-render-dir /private/local/cloth-reference` (existing 0700 directory outside repository). Exclusive 0600 diagnostic mask PNG, no model coordinates or geometry export; not exercised in read-only run.
