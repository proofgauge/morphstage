# Bounded neutral-source facial diffuse ratio (research candidate)

This is a small artist proxy, **not** a personal skin texture, medical
measurement, facial identity attribute, painted illumination or a claim
of photoreal human skin. Existing dry microgeometry, reflectance/SSS,
body geometry, poses, shape sliders and non-photoreal materials remain
unchanged. The smooth lip/eye/cheek support is defined in neutral official
GNM coordinates, restricted to skin AND head. The authored skin color
is multiplied by the bounded linear RGB ratio in both Blender and Studio.
The neutral skin-triangle area-weighted ratio averages one independently
in all three channels; nonhead and nonskin ratios are exactly one. A
wet/dry color update still changes the authored color, not the immutable
neutral ratio. No copied photo, texture, measured map or new dependency.

Primary research viewed 2026-12-25 JST: Weyrich et al. 2006
https://eth-cdl.github.io/publications/2006/AnalysisOfHumanFaces/
(149 subjects measured; local spatial and directional face appearance
varies); NIST reference skin reflectance spectra
https://www.nist.gov/publications/reference-data-set-human-skin-reflectance
(spectral variability, not a facial albedo texture or RGB prescription);
USC measured skin stretch https://vgl.ict.usc.edu/Research/SkinStretch/
(microstructure orientation and deformation, not justification for
oversized generic noise). The chosen field coordinates are based on the
actual original neutral geometry, all relative color coefficients are
our visual assumptions, not any person's measurements. No identity or
demographic assumptions. Keep existing measured-lobe and SSS proxies.

## Actual evidence, defined scope

Root actual official GNM 37,105 vertices, same athletic idle, 768² 24 spp,
same camera, materials except base diffuse, same pose and constant
illumination A/B. Also a separate identical A/B with low oblique key
(100° azimuth, 22° elevation, 5800K, 1.1 setpoint). Both actual image
pairs viewed: subtle natural local separation of warm lips/cheeks/
eye region, no sharp cosmetic mark, diffuse color remains near original.
Independent reviewer confirmed first A/B small material-only improvement;
old hair cards, neck opening, smooth skin, eyes remain artificial.
Actual neutral ratios ranged approximately .94451–1.05186 red,
.81459–1.00473 green, .87386–1.00418 blue, and area weighted avg1.
These are image and analytic observations, not real-face accuracy
or measured spectral fit. No photos used as maps. In particular,
do not infer realism from color validation or claim a photographed
individual match.

Formal Python reference 2/2, Studio reference 2/2, full TypeScript
typecheck. Actual native Blender runtime using official pack, immutable
point ratio byte exact at creation and after wetness .6→0, base RGB
node updates/reverts, same material pointer. The two image pairs use
the mathematically same local material ratio in a diagnostic graph,
without changes to source geometry or lighting within each pair.
No actual gameplay/browser verification or complete CI on this branch.
Preserve older code until checked integration. Worst residuals:
(1) no genuine measured or procedural multiscale skin microstructure;
(2) broad smooth sculptural facial surfaces, hair, eyes and neck remain
unrealistic; (3) per-person chromophore contribution unknown, small
proxy not calibrated in varying real illumination/age/expressions.
Research hold, no merge until combined relevant tests and visual review.

Independent actual full official GNM neutral source ratio parity: 111,315
channels, Python and TypeScript Float32 output byte-identical, maximum
absolute difference 0. No raw geometry or intermediate file uploaded.
