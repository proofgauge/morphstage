# Optional lip albedo: narrow official topology, not a skin identity (HOLD)

2026-12-25 JST. Source-only research, parent `6dbea3ac5936777a7155c223e513bf612f831d08`. No production import, pack change, shader change, geometry, photograph, texture, person reconstruction, download, new dependency or cost. No rendered aesthetic approval.

## Actual official local topology (observed today)

Source: [Google GNM Body 4.0](https://huggingface.co/google/gnm-v4) and pinned [official source 69a73d4e](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781), verified local weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`. Exact binary memberships, 37,105 vertices/74,000 triangles. The name of a semantic group is not a measurement of the true vermilion border.

| Observed group / membership | Vertices |
| --- | ---: |
| upper_lip | 145 |
| lower_lip | 145 |
| narrow union (no overlap) | 290 |
| upper_lip_region / lower_lip_region | 338 / 372 |
| broader region union | 686 |
| broad union but not narrow lip | 454 |
| narrow lip missing from broad union | 58 |

All 290 narrow members are head, skin and skin_exterior; zero overlap with mouth_sock, teeth, gums, tongue, eye_interiors or eye_exteriors. Their union has 464 wholly labeled triangle faces (224 upper-only, 224 lower-only, 16 cross-label joins), 232 mixed triangles (116 with one and 116 with two labeled vertices); the full-face subgraph has one connected component, 116 boundary vertices, no marked vertex omitted and no >2 incident full-face edge.

**Do not color the broad regions**, and do not simply set all 290 vertex weights to one: the latter bleeds into mixed triangles. The optional POINT opacity uses graph distance within wholly narrow-label faces starting from any member shared with a mixed face. Exact ring counts 0/1/2 = 116/116/58. Opacity 0/.5/1 is an ours conservative inward feather, leaving every mixed and nonlip face's vertices identically zero. Total 174 nonzero vertices; no lip color assigned to every other surface. Neutral edge median ~2.182 mm, so the feather is approximate topology-scale, not measured millimetre texture or validated histology. Narrow mask still requires actual visual inspection at closed and open lips, side views and expression/morph extremes; it may include more or less than externally visible vermilion. Avoid interpreting this as wet mucosa classification.

The official mask digest and full triangle order digest are checked before generating any in-memory attribute. Optional runtime asset check requires the same source hash, exact full triangle order and original head/skin masks. Never bundle the generated mask/geometry. Verified official runtime (locally generated optical research pack) matched full triangle SHA and both masks. Mutated runtime triangle or head mask rejected. This is a fixed source validation, not an authorization to use arbitrary other model geometry.

## Appearance direction, not person color

Two **different measurement locations/protocols** from primary sources, read 2026-12-25 JST:

- Gozalo-Diaz et al. (2007), [J Prosthet Dent 97:45–53, Table II/III](https://pmc.ncbi.nlm.nih.gov/articles/PMC1941682/), [PubMed](https://pubmed.ncbi.nlm.nih.gov/17280891/), DOI 10.1016/j.prosdent.2006.10.013. 120 individual measurements, 45/0 optical configuration, nose-tip skin vs lower-lip midline vermilion. Mean lip-minus-skin Lab shift approximately (-5.2, +5.8, -6.5).
- Jiang et al. (2018), [Chinese Journal of Tissue Engineering Research 22(12):1841–1845, abstract](https://www.cjter.com/fileup/2095-4344/PDF/2018-12-1841.pdf#page=1), DOI 10.3969/j.issn.2095-4344.0201. 202 volunteers, CM-700d spectrophotometer, cheek skin vs vermilion; corresponding mean difference (-8.62, +3.98, -4.21).

Both show a directional mean darker/redder/less yellow result. They are not universal differences and do not prescribe same color for upper/lower lip, cheek/nose, all ages, ancestry or individuals. No race/ethnicity inferred from skin color, no demographic calibration, no literal image/texture copied. Individually variable pigmentation, optical effects of subsurface blood, melanin and mucosal hydration are not modeled by this single albedo proxy. CIE Lab measured colors are not exactly a renderer's scene-linear scattering albedos; D65 sRGB transform is a studio approximation.

Use selected sRGB skin hex (#RGB / #RRGGBB), decode to scene-linear as the existing **photoreal skin** path, then convert to D65 Lab. Mean of the two above population-mean directional shifts is (-6.91, +4.89, -5.355); ours optional research amount .65 gives (-4.4915,+3.1785,-3.48075). This is a modest starting contrast only. Amount strictly 0–1, finite; at 0 return exact baseline. If the target falls outside RGB gamut reduce the entire Lab displacement by bounded bisection (not independent RGB clipping); out-of-gamut endpoint colors may receive no change. No specularity, scattering radius, IOR, wetness, bump, face geometry or eye/teeth/cornea material change.

Actual numeric color controls:

| Existing selected sRGB skin | Target linear R/G/B at .65 |
| --- | --- |
| #f1c7a8 | 0.802271 / 0.483604 / 0.364197 |
| #c68642 | 0.505129 / 0.188917 / 0.048554 |
| #5c3317 | 0.087238 / 0.020176 / 0.006897 |

The three existing palettes achieve the requested Lab direction exactly in numeric tolerance; extreme black/pure red/pure blue may reduce to no change; #A14 safely reduces amount to ~.238429. Ten palette/gamut cases, invalid hex/amount controls, exact disabled color/nonaffected vertex bytes, runtime topology/mask mutations were verified locally. No raw weights, geometry, derived attributes or renderer outputs saved with this branch.

## Private matched render (not implemented or verified by this branch)

```py
from probe_lip_appearance import opacity_for_source, relative_lip_linear
opacity, report = opacity_for_source(local_official_npz, actual_runtime_asset)
base_rgb, lip_rgb, amount = relative_lip_linear(selected_skin_hex, .65)
```

For the static photoreal diagnostic only, bind the float32 opacity on the existing skin mesh's POINT domain (same original full vertex ordering). Linearly mix the existing verified scene-linear Base Color with `lip_rgb` by that attribute; no other material changes. Reject mismatched asset, existing nonuniform Base Color, duplicate attribute and alpha/color mismatches. When amount=0 do not create any new shader node/link. Point interpolation and zero marked opacity in all mixed triangles preserve their **input albedo**, not necessarily all rendered pixels (e.g. subsurface/indirect illumination may change near neighbors). Do not apply to other look/silhouette modes or a legacy non-linear skin path.

Use locally fixed geometry, gaze, expression, camera, lighting, exposure, sample seed, same skin and all previous optical/skin nodes. Compare baseline/candidate close portrait, side, lip corner at open/closed jaw, dark/medium/light palettes, same temporal controls. Existing runtime color setter and material lifecycle must be redesigned/verified before any live edit is supported; a linked Base Color input would otherwise hide legacy setter values. No claim that the proposed color solves fake-face appearance.

**HOLD** until actual matched render and independent visual judgment. Worst remaining risks: (1) border/whole-lip geometry not proven anatomical vermilion, (2) lip coloring is only albedo, not tissue-specific reflectance/hydration, (3) temporal and skin-control behavior unverified. No main/PR integration.
