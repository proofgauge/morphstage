# Measured direction-specific CPU kernel: two-resolution modal proof, not simulated drape

**HOLD full cloth.** On top of [triangle-shear falsification](https://github.com/proofgauge/morphstage/commit/a28b3c8e8d252276970bf68198e676607b271ee0), this replaces the unobservable native material knobs with independent, physical-unit modal operators. It demonstrates their convergence before writing a general garment solver. It does not change the studio, add dependencies, or authorize a source-grade static drape.

## Fixed specimen and limited domain

Source reviewed 2026-12-25 JST: [Rudolf et al., 2026, Tables 1, 2, 4, 5](https://www.revistaindustriatextila.ro/images/2026/2/006%20ANDREJA%20RUDOLF_INDUSTRIA%20TEXTILA%20no.2_2026.pdf), specimen FB1, heavy cotton–linen plain weave. The source-reported directional FAST loads/extensions, 201.42/285.55 µN·m bending rigidities, 738 N/m shear rigidity and 354.92 g/m² are all from this same specimen. Exact held-out static drape coefficient (DC) 91.8%. **FB1 is NOT sample C, not ancient linen and is not a selected chiton material.** Previous pure linen C's 39.8% is a distinct uncalibrated goal.

The geometry is the same nominal 300 mm cloth disc / 180 mm support used in the previous reference. Unlike the native model, true triangular flat area supplies every node's mass, rho times one-third of adjacent rest triangle areas. Boundary polygon approximation is reported separately from physical area-change ratios. The experiment exercises independent modes only; it does not invent missing behavior.

* Tension: use measured bracketing force/width points and piecewise linear interpolation **only inside those measured strain intervals**, with a relative energy integral measured from the lower reported point. Weft E5 was rounded to zero and would not define near-origin stiffness; it is omitted, not guessed. The lab uses warp extension 0.08%, weft 0.065%, inside known intervals and existing global area bound. Neither extrapolation nor a compression law is supplied.
* Shear: local near-zero modal tangent using the reported FAST rigidity, angle in radians, probe 0.002 rad. This tests the implementation of a small linearized shear operator, not a measured full shear force or hysteresis curve.
* Bending: two pure cylindrical curvature tests, curvature 2 m⁻¹, chosen independently of the DC. Separate known bending axes only. No Poisson coupling, torsion, compression, shear-lock, damping, air drag, friction, or mixed-mode response is assigned a numerical value. These operators do not define a complete fabric constitutive law.

## Independent energy and virtual-work kernel

The two flat material axes and triangle shape gradients reconstruct the deformation gradient objectively. A reference-coordinate reproduction assertion checks that triangle gradients give the exact identity in the flat shape. Warp/weft stretches are the norms of those mapped columns. Shear is the change of their angle. Integrating the source traction over strain and actual triangle rest area gives J; differentiating gives the energy gradient (physical internal force has the opposite sign). The implementation reports virtual-work derivatives and net resultant, not an invented force from a Blender parameter.

For the modal flexure tests, each vertex has a two-ring material-coordinate quadratic fit with normalized local coordinates. The fit returns both tangent derivatives and curvature-bearing second derivatives in physical metres. Its normal and metric yield directional normal curvature. A pure directional bending energy B/2 times integral of curvature² over material area is integrated by tributary area. Analytic gradient differentiates the fit, normal and metric. The lab checks a finite difference of the exact energy along the prescribed curvature path and compares its virtual-work derivative to the continuum expected derivative. Each bending test is also translated and rotated to verify objective energy and gradient. The kernel is not a time integrator, general hinge model, contact-response law, or verified mixed curvature tensor.

The first execution caught an implementation error (transposed inverse flat-rest matrix, causing the measured-domain guard to reject the supposed strain before any result). Corrected row shape gradients; exact affine-reference reproduction added. No physical thresholds or input values changed.

## Actual single CPU run (two resolutions)

Used Blender 4.3.2 CPU/offline, one thread **only for independent BVH overlap checks**; NumPy performs the physical-coordinate calculations without native cloth. 45 s soft limit before each resolution, 60 s external hard limit for the process. The completed actual computation reported 7.28 s internally (not a production runtime).

| Scalar result | N=20 | N=40 |
|---|---:|---:|
| Vertices / triangles | 441 / 800 | 1681 / 3200 |
| Flat polygon area m² | 0.070613186 | 0.070667668 |
| Area-derived mass | 25.06203 g | 25.08137 g |
| Polygon/nominal disc mass error | 0.10278% | 0.02570% |
| Lumped-to-material-area mass error | 0 | 0 |
| Warp probe traction | 12.265 N/m | 12.265 N/m |
| Weft probe traction | 35.77147 N/m | 35.77147 N/m |
| Shear tangent traction | 1.476 N/m | 1.476 N/m |
| Worst declared membrane virtual work vs expected | <8.4e−10 relative | <6.8e−10 relative |
| Warp bend energy per material area J/m² | 0.0004031499 | 0.0004029385 |
| Weft bend energy per material area J/m² | 0.0005715393 | 0.0005712396 |
| Bend energy vs continuum worst relative error | 0.07693% | 0.02445% |
| Bend moment vs continuum worst relative error | 0.15395% | 0.04891% |
| Bend analytic vs finite-difference derivative relative error | <3.4e−11 | <3.3e−11 |
| Cylindrical total area ratio (both) | 0.999986900 | 0.999996919 |
| Fixture/inside/self overlaps | 0 / 0 / 0 | 0 / 0 / 0 |
| Center drift | 0 | 0 |
| Prescribed cylinder 512-pixel DC | 98.09698% | 98.21500% |

Exact expected pure-cylinder energy densities are 0.00040284 and 0.00057110 J/m². The resolution increase reduces bending energy and curvature-path derivative error; both satisfy predeclared fine-resolution <0.5% gates. This tests physical units/integration and derivative correctness *for those modes*, not accuracy for different loading paths. Calculated warp/weft traction values in the table are interpolants within the measured data; independent finite-difference and analytic derivatives test the coding and discretization, not a new material experiment. Finite differences were taken along the measured pure modes, not arbitrary unknown coupled deformation.

For the prescribed cylinder cases, the previous per-edge and per-face [0.92,1.08], total area within 0.1%, fixture triangle and nonadjacent self-overlap zero, and pin tolerance hold at both resolutions. The cloth lies strictly above the disk: the sampled BVH intersections are confirmed zero but **this does not test a supporting collision under gravity**. The shadow uses 512/256-pixel unions. The exact independently integrated shadow for the prescribed cylinder is 98.24877%; the 512-pixel numerical error drops from 0.15179 to 0.03377 percentage points. This confirms the silhouette operator on a known geometry, not the real FB1 drape. The measured 91.8% remains held out. No stationary state, gravity-supported material or causal wind/knee response was simulated; `accepted_equilibrium_dc=null`, `full_static_drape_pass=false`, and no synthetic steady-state claim replaces the previous gate. The modal laboratory is marked convergent; the actual cloth remains HOLD.

## Next requirement before full-garment motion

The operators are now physically dimensioned and their pure-mode refinement does not rely on retuning the bending slider. What remains is not another native adjustment. Need a single specimen with sufficiently measured tension across the full exercised domain, bias/shear and mixed curvature/strain coupling, contact/friction and time response, with rights compatible with the intended output. The 30cm static benchmark can then serve as a blind full-equilibrium reference (and separate silhouette/roughness checks), with every prior physical and contact gate intact, true support reactions and measurable rest velocity. A quasi-static, frictionless benchmark may be useful only if explicitly declared as idealized and uncertainty bounded, not labeled the real specimen. Do not set missing constitutive coefficients to convenient values or use FB1's numbers to complete sample C's record. If those data remain unavailable, proceed with scoped verified material-mode facilities and keep overall full cloth quality unaccepted.

Reproduction:
```sh
timeout 60s blender -b --factory-startup --offline-mode -t 1 --python-exit-code 3 -P tools/diagnose_measured_cloth_modes.py
```
The two-resolution results JSON contains only scalar evidence; no raw external datasets, meshes, GNM, model weights, screenshots or texture copied.
