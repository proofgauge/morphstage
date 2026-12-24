# GNM photoreal skin reflectance: measured-lobe proxy

This experiment is based on the separate scene-linear color and meter SSS
candidate. It changes only photoreal skin surface reflection. No GNM vertices,
indices, PCA controls, eye surfaces, source packs, user skin hex, authored wet
color darkening, lighting, render exposure, nonphotoreal looks or garments
are changed. A closed eye, skin topology or body motion issue remains a
separate problem.

## Why and measured evidence

The preceding same-camera portrait showed hard plastic-like highlights despite
the color-space and SSS correction. The old dry skin shared a uniform
Principled roughness .42 and a lacquer-like .08 coat with roughness .08.
The modeled dry coat is now zero. Dry skin still has dielectric reflection.

Weyrich et al., *Analysis of Human Faces using a Measurement-Based Skin
Reflectance Model*, SIGGRAPH 2006, Fig. 15 and Eq. 12, measured 149 subjects.
Approximate centers read from Fig. 15 are:

| Region | Beckmann m | rho_s | matched GGX perceptual roughness | IOR Level |
|---|---:|---:|---:|---:|
| Nose | .234 | .304 | .5472 | .608 |
| Forehead | .267 | .267 | .5834 | .534 |
| Cheek | .272 | .234 | .5886 | .468 |

See https://www.merl.com/publications/docs/TR2006-071.pdf, §3, §5.3, §7.
The paper uses dielectric eta about 1.38. Beckmann and GGX are different
microfacet distributions: we match the normalized distribution's half-width
and convert GGX alpha to perceptual roughness, not simply copy Beckmann m.
Its Eq. 12 has rho_s/pi versus the usual microfacet denominator 4*pi; a
scale of 4*rho_s is the proxy for Fresnel intensity, or 2*rho_s for Blender's
default (unscaled) IOR Level .5. This is not a full BRDF fit, a calibrated
individual skin map, or a valid universal optical model for all anatomies.
The cheek mean is also used on the body as an uncalibrated approximation.
The material remains dielectric. The prior scattering length/weight and
color conversion are unchanged.

The existing verified GNM neutral topology has eye centers near y=1.604m,
z=.124m, nose tip near y=1.570m, z=.160m in +Z-facing Y-up coordinates.
Smooth nasal and forehead optical regions are assigned once in neutral
source coordinates, restricted to the skin/head mask. These regions are
artist proxies, not measurements of a GNM person's sebum. Actual verified
pack gave 37,105 point attributes, roughness .547839–.588613, IOR level
.468–.605723; outside head-skin the exact cheek values remain. No color map
is painted.

Tchvialeva et al., *Micro-relief characterization ... by polarization
speckle analysis in vivo*, 2023, DOI 10.1111/phpp.12876,
https://onlinelibrary.wiley.com/doi/full/10.1111/phpp.12876
reports normal comparison sites' RMS topography approximately 31±3 µm
and finer secondary furrows in the 5–40 µm range. Our 20 µm bump distance
with conservative strength .45 and procedural noise scale 1200/m is only a
micro-normal proxy. It does not synthesize true pores, measured depth
statistics, skin texture photographs, or displacement. The neutral xyz
attribute is stable under pose, world motion, and camera variation,
rather than a world-space noise field that swims with animation.

An explicit wetness control adds a water-film proxy (weight 0→.8,
water IOR 1.333, coat roughness .18), reduces substrate roughness by
at most 25%, and attenuates micro-bump strength from .45 to .18. These
wet endpoints are provisional artist parameters, not fitted observations
of sweat, wet skin or rain. Blender updates the same shader control and
the existing darkened sRGB from evaluated weather each frame. Three's
standard physical material is only a uniform preview of the cheek
parameters, with the same roughness, IOR, Fresnel intensity and coat
weight/roughness; no per-vertex BRDF or SSS, no custom shader, and its
stock coat IOR is not independently exposed. This is an intentional
renderer fidelity difference.

## Verification and limitations

Pure tests cover the analytic half-width match, bounds, actual verified
GNM source region ordering and neutral attribute fidelity, and wetness
controls. An in-memory Blender 4.3.2 API check constructed the 12-node,
14-link material, verified the actual 37,105-point vector attributes and
the animated wetness socket; this is not a Cycles appearance test.
Older Blender versions without a configurable coat IOR retain the stock
coat approximation. Standard Studio material scalar preview and existing
sRGB controls are tested; actual Studio UI and shader rendering are not
claimed from unit tests.

Acceptance requires identical GNM pack, body/pose, color control, camera,
lighting, samples and exposure for old/new dry and wet portraits, with
forehead/cheek/neck highlight spread, retention of skin tone, eye/garment
invariance, actual close-ups at intended output resolution and short
motion/no-swimming/no-shimmer comparison. Cost is measured on the same
CPU renderer and sample budget (two immutable float3 attributes and one
3D noise/bump path; no new geometry). No synthetic highlight metric alone
can certify human realism. Actual skin albedo heterogeneity, wrinkles,
vascular patterns, eyelid seam, geometry and lighting fidelity remain
open. Do not adopt for a claim of photorealism before the real comparison.
