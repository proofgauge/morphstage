# Authentic motion observations, 2026-12-24

Source: [draft PR #3, exact experimental CI run 51597291158](https://github.com/proofgauge/morphstage/actions/runs/51597291158), candidate `dce752aa6c4b0de3c6df1a7179c44973bb1b1370`, same tested tree as merge checkout `7f31654`, base `da42f130`. Official GNM regeneration succeeded, Python 180 passed / 1 failed (858.12 s); Studio 74 passed. Standalone bake was not reached. The single failure is a genuine walking non-regression gate, therefore the candidate gait curves are **not adopted**. Do not describe any of these sparse observations as a natural-motion pass or a medical measurement.

## Adoptable static correction, separately tested

The business-trouser source filter removed 3,770 dominant hand-region vertices from the previous 8,107 vertices while preserving all 4,337 pure lower-body sources and their eligible topology, body, other garment bind layers, existing length and source-normal clearance checks (min gap about 9.253 mm). New upper-limb weight max 0 in this actual fixture. The fixed-scale two-angle views show the green trouser layer disappearing from the hands, the ankle-length trousers retained. The blue top sleeve still covers hand/finger vertices. This is a source-membership fix, not full tailored clothing.

## Walking experiment: rejected

Quantities below are normalized to leg length (L), or L/s and L/s³ for speed and jerk. They are a matched internal old/new trace, not normative measured human gait.

| Metric | Legacy left / right | Candidate left / right |
|---|---|---|
| Rear ankle peak | .41961 / .41418 | .29648 / .29128 |
| Non-primary minimum sole gap | +.02009 / +.01721 | −.01384 / −.01701 |
| Mid-swing sole gap | .08760 / .08218 | .04684 / .04269 |
| Max ankle speed | 18.069 / 18.007 | 23.804 / 23.753 |
| Max ankle jerk | 106195 / 105643 | 140242 / 139826 |
| Pelvis handoff jump max (both sides) | .20024 | .33265 |

The first failed gate was left non-primary sole gap: −.013837 < required +.010087. The experiment reduces rear-foot height by about 29–30%, but introduces through-floor samples near support transfer and worsens speed/jerk and handoff continuity; the speed/jerk gates would also fail. Side snapshots show lower rear leg recovery but cannot override contact failure. Preserve natural heel rise/toe-off and existing gait until a contact-consistent candidate passes.

## Hem: actual observations, not an inertia model

Legacy ordinary walking, safe Greek outfit, five times .50/.65/.8167/.95/1.0 s, seven total evaluations including seek/repeat. 7,173 stable sources, left-knee group 613, hem group 260. Knee-region correction candidates: 0/79/86/173/109. Median forward hem solver correction was zero at all sampled times: the hem follows a source shell, rather than a free hanging cloth with its own dynamic state. Sampled post-source minimum ~8 mm and zero existing shell gap failures; these do not establish continuous collision freedom or inertia. Maximum sampled edge-length ratio 4.48–17.61, p95 1.052–1.155; extreme local ratios need separate mesh-resolution/degeneracy analysis rather than interpretation as a material constant. Backward/repeated evaluation at the same .8167 s differed from the sequential evaluation: world maximum 215.59 mm, pelvis-local 83.10 mm, hem-local 34.45 mm, pelvis world 138.68 mm, relative wind difference .393745 (zero authored wind input). The sparse side views show the existing split-leg shell, not an independently lagging hem. A real fixed-step cloth state and deterministic contact/seek behavior remain to be implemented.

## Sleeve: actual observations, not an acceptable garment

Three same-time poses (idle/reach/pray_orans); source IDs and edges were not identical across all poses. Hand-dominant top sources remained L/R 1398/1302 including finger-dominant 811/723. On the fixed common path, left idle to raised arm: 282.75→308.51 mm; right 279.57→283.13 mm. At 20% arm progress the local width pair increased L 190.80×181.45→220.32×201.99 mm, R 192.99×177.58→222.49×210.18 mm. Edge-ratio p95 in the raised pose 1.457/1.466; maxima 10.11/7.29. These metrics deliberately use arm-local geometry rather than camera width, but the fixed path is not a complete garment seam and the three poses are not a continuous animation. Images reveal the sleeve/hand intersection and lack of tailored support. Correct source membership first, then examine bind-space topology, joint coordination, material strain and collision response separately.

All real source data and derived diagnostic output remained inside the authorized CI run; this document records measured summary values and links rather than embedding external reference images or raw asset files. The rejected gait experiment, one-time observation wrappers and full logs remain accessible on PR #3. The optional hem and sleeve observation tools are preserved here for future testing, not automatically collected.
