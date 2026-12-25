# Legacy mouth smile: source semantics, actual closed-pose contacts and matched image observation (HOLD)

25 December 2026 JST. Existing fixed neutral portrait and existing authored smile coefficient .2 only (no new candidate). Actual runtime jaw_open=0, fixed eyes and blink phase, same skin color and reflectance, fixed actor, body and camera/lighting. Base main b33712c8facedd6fec6c865a086f899a95612d4a. Research only: no source face, texture, photo, model or individual transfer, no changes to production. Independent exact source-plus-old-geometry diagnostics and two matched original-pose views. 

## Actual source meaning and measured human comparison

Official GNM Body 4.0 revision [69a73d4](https://github.com/google/gnm/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781), authorized weights SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353, previously verified actual body pack SHA256 5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7. Same pinned [fixed portrait runtime fixture](https://github.com/proofgauge/morphstage/tree/d616a62d95c1991b4cba8e2bcf7afaa6fce4b650) and [strict/sensitive finite triangle predicate](https://github.com/proofgauge/morphstage/tree/1620f1207dda78076a6044bbce1b59531157de71). Raw topology equals actual runtime source triangle indices.

Official `lower_face_region_000` and `lower_face_region_001` are regional PCA coordinates, not semantically named smile muscles. The existing [exporter](https://github.com/proofgauge/morphstage/blob/b33712c8facedd6fec6c865a086f899a95612d4a/tools/export_gnm.py#L541) arbitrarily combines +2.2 and +1.4 as an authored smile, and [motion](https://github.com/proofgauge/morphstage/blob/b33712c8facedd6fec6c865a086f899a95612d4a/blender/lib/motion.py#L693) uses .2 for one talking pose. The actual exported corrective differs from the linear raw basis sum by at most 5.96e-8 m float roundoff. The official [semantic sampler](https://github.com/google/gnm/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/semantic_sampler.py#L83) contains HAPPY=5 and SMILE_WIDE=10, but its shipped decoder paths are restricted to V3. Actual decoder SHA256 c49f8c409bb179ead7765aaea1606eaf3b7d2220064f8bdfe3db4a1b833eec4a has 383 outputs, 20 classes; Body 4.0 has 383 expression coordinates. Same dimension is not proof of semantic model calibration/compatibility. No samples or coefficients from that decoder were applied.

Primary literature read on 2026-12-25:
* [Schutte et al. 2023, 328 healthy subjects, maximum **closed** smile and pouting, 3D stereophotogrammetry, Table 2 and Fig. 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC9911205/pdf/#page=1). Adult study groups (n=78 and 63) report mean corner displacement 9.27 / 9.42 mm. Components lateral 4.61 / 4.90, up 4.64 / 5.72, dorsal 5.23 / 3.88 mm; directions and magnitudes matter. These are maximum closed-smile reference values, not mandatory displacement of a mild smile, and not a calibration or assignment of this synthetic identity to either group.
* [Measuring 3D facial displacement of increasing smile expressions, 100 subjects, four levels, 2022](https://pubmed.ncbi.nlm.nih.gov/36171175/) reports increasing oral-commissure displacement 9.2–16.0 mm and maximum cheek displacement 4.5–7.9 mm. The data support graded, coordinated cheek and oral motion, not a generic fixed bone ratio or extrapolation to a slight closed-lip expression.
* [Hsu et al. 2014, 13 subjects, six facial expressions, 3D dynamic soft tissue principal strain](https://pubmed.ncbi.nlm.nih.gov/25426394/). Largest strain localizes to the mid/lower face. [Afriat Staloff et al. in-vivo facial skin displacement using intrinsic pores](https://pubmed.ncbi.nlm.nih.gov/18412553/) connects local stress and existing wrinkles. These primary studies indicate spatially varying in-plane facial deformation, not interchangeable mesh edge ratios or uniform skin stretching.
* [3D motion during verbal and nonverbal expression](https://pubmed.ncbi.nlm.nih.gov/27598053/) distinguishes closed- from open-mouth smile mobility, while [3D quantitative lip analysis of open/closed mouth](https://pubmed.ncbi.nlm.nih.gov/18584237/) motivates distinct lip height, surface and volume assessment. No captured human mesh, skin or facial data are copied. The paper figure's landmark descriptions and Table 2 were reviewed; a direct PMC figure screenshot was blocked, so this is a numerical source comparison, not a claim of photograph-aligned reconstruction.

## Existing actual runtime mouth deformation

Use the same real 37105-vertex actor base validated by prior fixed open-eye research. Read back actual runtime neutral and .2 old smile, both old jaw_open=0, same fixed eye yaw/flex, no blink. Joint arrays and skin color exactly equal, eye and all official eye_socket vertices exactly equal, head-outside source vertices unchanged. The original old expression nevertheless has 7010 changed vertices inside head, including 144/144 left/right orbital-region vertices (max .12059/.11656 mm) and 92 forehead vertices (max .04818 mm). These are conservatively protected in any new mouth-only candidate; do not mistake all orbital skin for identified posterior eyelid tissue.

Actual upper/lower-lip exterior masks each 145 vertices, 224 fully included faces. Official mouth_sock is a distinct interior group (406 vertices, 752 faces). On the actual topology, each lip has 29 vertices adjacent by source edges to mouth_sock. The two source rings have independent vertex identities; pair only by transverse order as a *rim* proxy, not a proven clinical cheilion correspondence. Max paired transverse mismatch 1.233/1.457 mm (neutral / old smile), so signed vertical differences are not exact signed tissue penetration depths.

Four endpoint proxies (upper/lower per side) give actual old .2 displacement in outward/up/back coordinates (mm):
* upper: (-.97699,+.53692,-3.33272) and (-1.05860,+.48602,-3.39459);
* lower: (-.91058,+.64433,-3.34625) and (-1.00237,+.59080,-3.40426).

Thus all four move **inward and forward**, opposite the measured direction of an adult maximum closed smile. Old upper width 48.0004 -> 45.9648 mm; lower width 48.6028 -> 46.6898 mm. Central signed upper-minus-lower vertical gap proxy becomes -.881672 -> -2.745271 mm, Euclidean separation .893313 -> 2.872426 mm. The vertical sign alone does not prove interpenetration, so use the finite intersections below.

The unchanged old source PCA mixture is wrong as a directional smile proxy, not merely an expression that's too small. The actual second PCA coordinate alone, if negative, would point outward/up/back at these four proxies. That observation is **not an applied candidate**. Both old coordinates affect the conservative protected eye, socket, orbital and forehead source region. The two-column protected-vertex displacement matrix has singular values .00238996 and .00110306 m, rank two. The two-mode linear family has no nonzero exact protected-vertex null solution. Reversing signs or enlarging amplitudes cannot meet the required source scope without introducing a new supported anatomical deformation contract. Moreover, jaw and tooth contacts below also fail.

## Exact finite surface intersections and deformation

All counts refer to exact old nonadjacent finite segment/triangle predicates at thresholds 1e-12 and 1e-15 (strict and sensitive agree here); no tolerance relaxation, no coplanar-volume/clinical tissue assertion. For skin self-contact, use all 63,496 source skin faces against all 9,554 moved-skin faces, bounded broad phase, exclude shared source vertices. Each pair has source face identity. Intersecting surfaces of the oral-cavity proxy are not automatically clinical pathology.

| exact distinct unordered face-pairs | neutral | old smile .2 | new identities | resolved identities |
| --- | ---: | ---: | ---: | ---: |
| upper/lower lip | 143 | 116 | 66 | 93 |
| lips/upper dental | 0 | 0 | 0 | 0 |
| lips/lower dental | 0 | 0 | 0 | 0 |
| upper/lower dental (teeth and gums) | 0 | 148 | 148 | 0 |
| mouth sock / dental | 561 | 599 | 227 | 189 |
| tongue / dental | 110 | 141 | 31 | 0 |
| all skin / moved skin nonadjacent self | 232 | 234 | 148 | 146 |

A separate source/pose re-read classifies the **hard teeth only** (all corners official teeth flag) upper and lower surfaces, each 1640 faces. At neutral zero and old .2 148 strict/sensitive crossings, so the 148 new composite dental crossings are also between hard-teeth flagged surfaces, not merely soft gums. Jaw joint transforms are unchanged. Actual lower hard-teeth 934 vertices best rigid-fit residual RMS .0256953 mm, maximum .0531277 mm; nearly rigid but not exactly. Center moves (-.02365,+1.29260,+1.61288) mm (world +Y up, +Z forward). Hard-tooth edge ratios .996223–1.001551; lower teeth-plus-gum .993624–1.017506. Upper hard teeth coordinates exact. Thus this PCA expression pushes the lower dental group upward and forward into the other dental group even though the jaw control is zero.

Read-only raw baseline separation:
* Raw official template, exported neutral and actual fixed morph actor: upper/lower lip 143/143/143 crossings, upper/lower dental 0/0/0, mouth_sock-dental 567/567/561, tongue-dental 110/110/110. Raw to export creates zero new identities for these four contact sets. Raw lip / mouth_sock / both dental / tongue positions byte-equal to export neutral; head as a whole is not identical (largest other head displacement 10.53676 mm). Actor morph changes 20/20 lip pair identities despite the same total 143. The lip/cavity proxy intersections therefore originate in the official source configuration; don't blame a new runtime export or claim it has physically separated lip tissue. Old actual .2 creates new hard-tooth collisions.
* Intrinsic stretch from triangle tangent deformation gradient, not direct clinical DIC: lower lip principal range -65.884% to +24.877%, p95 absolute 17.737%; upper lip -24.206/+11.678%, p95 11.099%. Cheek range -6.661/+6.033%, p95 5.330%; chin -6.549/+4.191%, p95 4.169%. Whole affected nonocular exterior (8342 faces) -65.884/+52.553%, p95 7.094%. Lower lip triangle area ratio minimum .40423, upper lip .79538. No inverted triangle or broad historical ratio violation, which plainly does not make contacts/shape acceptable. Mouth sock p95 8.316%. The current old mouth achieves no quantitative natural-smile validation.

## Existing-pose image observation, fixed conditions

Four actual CPU Blender 4.3.2 renders, 512², 12spp, fixed seed47, two threads, no denoising or adaptive stopping. Existing 12-degree soft_daylight and earlier 58mm, .53m face camera, 7 and 30 degree yaw; both old poses, same optical eye positions and source skin material. Previous geometry verified before and after, actual renderer-used eye/cornea vertices byte exact; as the scene's body part objects also store unused full-body vertex coordinates, their irrelevant unused coordinates follow the actual evaluated body. Frame color and all old material graphs/lighting signatures equal, non-body objects unchanged, exact neutral geometry restored afterwards. Hair/beard hidden consistently to see the mouth. Total matched CPU render time 40.7581 s: neutral-7 11.2695, neutral-30 9.5997, old-smile-7 10.3667, old-smile-30 9.5221.

Both raw image pairs directly viewed. The neutral mouth already looks partly fused. In the old .2 expression the lower lip is visibly pushed up/forward and the mouth corners pull inward, giving an expression more like slight pouting/concern or dissatisfaction than a gentle smile; side/oblique view reinforces the protrusion and flat cheek. No natural expressive smile was recovered. Eye appearance and broad skin waxiness remain the prior limited state, not modified. No independent artistic pass score.

## Worst remaining faults and decision

1. The old smile semantics are directionally wrong at both commissures and create 148 new exact hard-teeth intersections, plus new mouth/tongue/skin contact pairs. The jaw does not move even though lower dental positions translate upward and forward.
2. Official raw neutral lip/cavity shading surfaces already cross. Old smile gives worse central rim proxy and severe lower-lip local compression. A biologically identified mouth margin and jaw/teeth contact model is needed; simply negating the PCA vector will not fix inherited shape.
3. The two-mode family has no nonzero exact protected-source solution; previous orbit/forehead leakage is real, while Body4 semantic correspondence, dynamic muscle activation and general expression identity are unproven.

**HOLD.** No new smile candidate or production changes. Basis direction evidence is not enough to justify a new geometry. Correctly distinguish official source neutral surface semantics from old runtime-authored smile, then require finite hard-tooth clearance, true lip surface support, continuity, appropriate cheek strain, proved non-target geometry and actual observed facial motion before adoption. No extra fees or raw data upload. Approximately ten minutes including source, actual numerical contact and matched visual diagnosis; no new dependency.

## Reproduce privately

Use prior authorized local pack and exact fixed neutral base. The exact old portrait/finite predicate source blobs are checked. Current branch includes legacy observer and source-only extra hard-teeth classification. Neither is a candidate.
```sh
blender -b -t 2 --python-exit-code 1 --python tools/diagnose_legacy_smile.py -- --runtime R --weights W --decoder D --asset-dir A --render-base B --out OUTPUT --fixture-probe OLD_PORTRAIT_FIXTURE --pair-source EXACT_GAZE_DRIVER
blender -b -t 2 --python-exit-code 1 --python tools/observe_oral_source_baseline.py -- --runtime R --weights W --asset-dir A --render-base B --fixture-probe OLD_PORTRAIT_FIXTURE --pair-source EXACT_GAZE_DRIVER --oral-probe tools/diagnose_legacy_smile.py
```
Optional existing lighting/scene override file arguments for previously archived but byte-pinned runtime as in earlier research.
