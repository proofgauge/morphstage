# Two-distance normal-to-roughness budget transfer — research HOLD (2026-12-25 JST)

One source-only diagnostic, main unchanged at b33712c8. CPU2, no cost/dependencies/raw figure/face asset uploads. Prior fixed normal field branch [565f4d8](https://github.com/proofgauge/morphstage/tree/565f4d848a02fa3d11d31af1ba105aa7a41caaaa). No production runtime changes or visual acceptance claim.

## Physical basis and limits (read 2026-12-25 JST)

* Graham et al. 2013, [paired microscale and low-pass mesoscale BRDF fits, Table 1/3](https://vgl.ict.usc.edu/Research/Microgeometry/Measurement_Based_Synthesis_of_Facial_Microgeometry.pdf#page=8), same prior ten pairs. Their result motivated measured-scale transfer rather than boosting bump. The minimum paired second-moment difference .007275 is an **effective Beckmann reflection-fit proxy**, not measured GNM/individual skin normal variance. The prior exact procedural metric coupon (ours) measured slope-square .00721307945 at 20µm pixels and .00030268760 at 400µm/16spp. These are actual renderer AOV samples of the synthetic field, not human measurements.
* Han, Sun, Ramamoorthi & Grinspun, [Frequency Domain Normal Map Filtering, SIGGRAPH 2007](https://www.cs.columbia.edu/cg/normalmap/): physically appropriate normal-map filtering is a convolution of directional normal-distribution and BRDF. Our width proxy is deliberately far simpler, not a reproduction of their published algorithm or data.
* Olano & Baker, [LEAN Mapping, I3D 2010](https://userpages.cs.umbc.edu/olano/papers/lean/): use linearly filterable tangent-space slope moments and preserve anisotropy; authors' errata discuss the Beckmann normalization. We have no validated anisotropic moment field or per-point ray footprints for deforming facial skin; our scalar test cannot be called LEAN.
* [Blender 4.3 Principled](https://docs.blender.org/manual/en/4.3/render/shader_nodes/shader/principled.html) and exact main skin_reflectance.py blob d2755b75801e23bb43870da884a2b52d1f228325: perceptual roughness squared maps to GGX alpha, old skin width proxy is matched to normalized Beckmann NDF half-width. **GGX itself has no finite unrestricted slope variance**. Do not add variance directly to its alpha, pretend energy stays invariant, or treat this proxy as exact lobe convolution.

## One explicit candidate (no retuning)

The existing GNM dry GGX already represents effective broader/mixed-scale skin reflection; new detail cannot simply be added again. Match old GGX NDF half-width back to effective isotropic Beckmann m. Let V_fine be observed prior coupon fine slope-square .00721307945, V_res be independently observed effective bump slope-square at the exact current metric footprint, w be the existing face-only source weight (coupon 1). Define residual m_micro² = m_old²−w² V_fine. Transfer unresolved V_fine−V_res to that residual: m_LOD²=m_old²−w² V_res. This retains the old proxy budget and returns only detail *lost* in the coarse representation. A squared mask approximation is only justified for small slopes. Reverse main's exact half-width map to get GGX perceptual width; change the roughness input only, preserving original normal graph, all its field parameters, material color, IOR, lighting and geometry. No gain/color/coat or normal amplification. Dry only. The two exact measured settings 20 and 400 µm are the only endpoint identities; fail closed on other footprint requests. Unsupported face tangent/ray mapping is not solved by this code or by camera distance alone. The helper arithmetic can accept bounded explicitly measured slopes for diagnostics; it is not an authenticated production cache.

Input roughness .5600000024 -> calibrated near .5428594535 and far .5593141872. Return far variance .006910391851; old m²=.06022920296. Near/far algebraic proxy roundtrip residual <6.4e−16. Float32 delta test with 31 roughness/mask values at variances 0, coarse, fine: max conserved proxy error 1.84e−10; 19 invalid inputs rejected. No change with disabled strength, original outside-mask delta exactly zero. No shape or eye assets loaded at all.

## Actual two-distance renderer validation

Same synthetic 12.8×12.8mm metric coupon (not real skin), same field source blob bc4420d197c8ed718f831024cd5a881b64a7c4ab and prior actual AOV readers cbdabd7e26d238a63c6c2d6bde48b5dec1e6b392, both SHA-checked before execution. Blender4.3.2 CPU2, perspective lens fixed 1000mm/36mm known sensor, 640² film, near sensor footprint 20µm at .35555556m, far footprint 400µm at 7.11111111m (distance×20). Near actual sample crop 560² (16spp) averaged linearly in 20×20 blocks to compare the central physically identical 28² far pixels (64spp). Same dry Principled coupon with fixed synthetic deep base color, IOR1.38 and level.5. SSS omitted because a single plane has no internal tissue; no metal/coat/emission. No geometry/camera/light adjustment per material. Same original field, no change to its prior height, cell profile, scale, width. Original baseline has no perturbation. Far *no-transfer control* uses unchanged near residual roughness; only candidate restores unresolved part. Raw actual EXRs for slope/angle/mask/roughness/rest and diffuse/glossy passes; stored only in authorized private filesystem.

| white environment | actual rough | actual mean slope² | m_match² + actual slope² | directional total luma | directional glossy luma |
|--|--:|--:|--:|--:|--:|
| near original | .56000000 | 0 | .06022920162 | .06867758594 | .02270158978 |
| near fine reference | .54285949 | .00722384198 | .06023997855 | .06845822929 | .02306803225 |
| far original | .55999998 | 0 | .06022919489 | .06868962118 | .02270313866 |
| far without transfer | .54285955 | .00030123492 | .05331739523 | .06896862024 | .02305823952 |
| far transferred | .55931437 | .00030123492 | .06022783086 | .06865681514 | .02271875620 |

Precalibrated orthographic→perspective near actual slope-square differs by +.1492%, far differs by −.480%. Actual normal tilt near 3.80278° mean, RMS slope .0849932; coarse .89103°, RMS .0173561. Far original fine residual alone loses 11.48% of old effective width-square budget; one transfer restores to −.0023% of old. Far baseline/control/transfer see the same geometry/camera; **far control/transfer actual eight normal/mask/rest/height AOV arrays bit-identical**; no reversed normals. Actual operator behavior confirmed, not just algebra.

White environment at constant radiance is an actual directional reflected-radiance proxy (related by reciprocity to directional-hemispherical reflectance for a flat reciprocal BRDF); it is not a complete hemispherical energy proof of arbitrary shaded-normal GNM skin. Combined diffuse+gloss components compared without hiding changes in either term. Paired spatial-block SE descriptive, not a rigorous independent ensemble error estimate. Near actual total reflected luma relative to original −.3194% (delta−.000219357, block SE .000004044), far transferred −.04776% (delta−.0000328060, block SE .0000026568). No observed total increase in either fixture. **But** near glossy component increased 1.614% (delta+.000366442) and far +.06879% (delta+.0000156175). Thus not universally equal reflection response or evidence of reduced waxiness.

Matched far vs fine under white, using only physical block alignment:
* Total RMSE .00137703 (no transfer) → .00129738 (transferred), bias +.74555% → +.29008%.
* **Glossy RMSE worsens** .000317509 → .000468656, bias −.04245% → −1.51411%. Preserving approximate NDF width-square does not preserve specular BRDF. Conflating total and specular error would falsely pass.

## Fixed directional key challenge

Fixed key with 12° sun angle, 26° direction about Y, energy 2, white environment disabled. Compare the same actual near fine reference to far no-transfer and far transferred; no lighting change within this challenge. Normal/height/macro/rest AOV equality between far control and transferred repeated. Near reference total .04633116458 and glossy .02014054750; far transferred total .04575806433 and glossy .01945648326.

| same physical central region | far without transfer vs fine | far transferred vs fine |
|--|--:|--:|
| directional glossy mean bias | −.08576% | **−3.39645%** |
| directional glossy RMSE | .001069818 | **.001262186** (+17.98%) |
| directional total mean bias | +.18250% | **−1.23696%** |
| directional total RMSE | .001153655 | **.001277027** (+10.69%) |

Directional test is not an energy integral. This is decisive counterevidence: the corrected scalar width refits the proxy but is *less faithful* to the high-resolution reference actual reflection. Relative to the no-transfer control, increasing roughness back toward the original broad proxy reduces this off-normal key more than the actual lost normal distribution would warrant. It is not a reason to artificially increase field height or reflected-energy gain.

## Decision

**HOLD; do not run on the face or adopt into runtime.** The predeclared optical comparison gate fails even on a constant, ideal identity-metric plane, no hair, no skin deformation, no local orientation ambiguity. Passing width arithmetic and a total white-response proxy is insufficient; both actual fixed-key error metrics worsen and uniform-environment specular matching worsens. There is no evidence the procedure would reduce waxiness. Face comparison was conditional on coupon viability and deliberately not attempted; existing actual face source/default/output is untouched. Neither original old GGX roughness nor earlier HOLD candidate is changed.

Worst remaining faults (worst first):
1. Width-proxy conservation does not identify the real reflected directional distribution; even the exact plane has material-specific and illumination-dependent discrepancy. No claim of less waxy skin.
2. A scalar isotropic moment and two calibrated footprints do not recover the true angular NDF or anisotropic/strain-dependent skin structure. The camera distance cannot alone determine actual per-ray rest-space footprint on a curved deforming surface.
3. No realistic measured skin microgeometry, volume scattering or personal regional fit on the coupon, no arbitrary actor/pose/face-camera/Studio support. Existing renderer detail defaults untouched.

Eight actual CPU renders succeeded (exit 0), total 198.20s rendering, approximately 8–9 minutes end-to-end including research, implementation, AOV comparison and branch readback. All render arrays and photos remained private; final coupon geometry vertex byte comparison exact. No installation/network calls from code.
No PR, no main merge, no additional spend. A more physically adequate candidate would use an actual direction distribution (tangent-space mean/covariance or normalized spherical representation), more than a scalar width, with bounded energy and angular response independently tested at matched scales. Do not multiply height as a workaround.

Reproduce with the exact previous field and AOV reader source files from 565f4d8 local checkout. Run Blender `-b --factory-startup -t 2 -P tools/measure_skin_normal_lod_coupon.py -- --field <pinned source> --driver <pinned reader> --out <new private folder>`. Arithmetic: `python tools/check_skin_normal_lod_arithmetic.py`. No network used by these scripts.
