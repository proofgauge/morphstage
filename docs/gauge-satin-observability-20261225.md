# GAUGE satin: source geometry, real video and observability audit

**Reference data audit PASS. Source-grade physical forward simulation HOLD. No cloth candidate or production change.** This branch extends the exact prior [intake](gauge-real-satin-reference-20261225.md), with trials 1–3 solely for characterization, no scoring against held-out trials 4–20. It neither mixes FB1/linen C with satin nor derives historical garments from this modern fabric. No external asset, video frame, measured trajectory array or third-party source code is added to this repository.

Source read 2026-12-25 JST: [GAUGE v2](https://arxiv.org/html/2608.05948v2) Sections 4.1, 5.1, Appendix A.2 / B.1, [dataset release, MIT](https://huggingface.co/datasets/InternRobotics/GAUGE-Dataset/tree/033bbe0ecc5283128cae590c447875066847f298), revision 033bbe0ecc5283128cae590c447875066847f298. All actual fetched input bytes were bounded and pinned SHA-256 validated, no external scripts executed. All work uses original Python/NumPy and existing FFmpeg/Pillow, CPU, no paid tools. This follow-up corrects the earlier intake's lack of direct video viewing.

## 1. Direct source video observation (not time synchronized)

[Trial 1 video](https://huggingface.co/datasets/InternRobotics/GAUGE-Dataset/blob/033bbe0ecc5283128cae590c447875066847f298/data/textile/textile%20bending/video/satin/1.mp4), 7,759,357 bytes, SHA256 bc5960f3f28303d242b2770fbe9279a432ca5bea49a6c8df2096c8c2a1b7f9a7. Successfully decoded and visually inspected frames at **video** times 1.0, 1.4, 2.1, 2.8, 3.5, 4.2, 5, 9 and 13 seconds. The source MP4 has 458 frames in 15.248 s; marker trajectory has 385 samples spanning 12.8 s. Video frames viewed in a contact sheet and a tighter crop of the apparatus, with global gamma 0.64 solely to make the dark fabric and rods visible. No alterations to geometry and no frames redistributed. Observations:

| video time | directly observable configuration |
|---|---|
| 1–1.4 s | Narrow near-horizontal dark fabric span; the long thin fixed rod and robot fixture are visible, moving side primarily off to the right. |
| 2.1 s | The moving side comes leftward; the right side reveals a shallow, curving downward arc, not a straight planar displacement. |
| 2.8 s | Gravity-facing lower region forms a deep, smoothly rounded, asymmetric U in projection. Local specular response varies with changing surface normals; the midspan is visually flexible, not hard panel-like. |
| 3.5 s | Robot moves the rod above the fixed rod, closing the horizontal separation. The upper portion now resembles a nearly vertical curtain; below the fixed rod, the cloth continues into a rounded turn, rather than cutting off at the support. |
| 4.2–5 s | Raised moving rod held almost still, folded lower cloth visibly changes shape across these successive frames. Small reflective edge markers visible. |
| 9 and 13 s | Broad near-vertical upper panel and hanging folded lower region persist; visually similar but this does not demonstrate true static equilibrium. |

Oblique camera perspective, dark cloth/background, support fixture occlusion and a single view hide parts of the cloth, attachment region and possible self-contact. The video must not be used as calibrated spatial or timing ground truth. No synchronization between video clock and JSON clock is asserted; the observed phase ordering complements (but is not paired to) the measured geometry. No quantitative fit to the pixels.

## 2. Actual nominal geometry from pinned author assets

Read the following OBJ bytes only as numeric text; no model rendered, copied or executed:
- [rod-40.obj](https://huggingface.co/datasets/InternRobotics/GAUGE-Dataset/blob/033bbe0ecc5283128cae590c447875066847f298/assets/obj/rod-40.obj), 588,368 bytes, SHA256 6f5c8ae8f420240c4a0606810e9623805c97d6f858caeb61fbd0c95eab528a23.
- [textile-40_40.obj](https://huggingface.co/datasets/InternRobotics/GAUGE-Dataset/blob/033bbe0ecc5283128cae590c447875066847f298/assets/obj/textile-40_40.obj), 808,494 bytes, SHA256 cbe1caa4697aaa37f161e9a34cdbbeac2278f3fc65b7cd258f94e296d70d9142.
- [task manifest](https://huggingface.co/datasets/InternRobotics/GAUGE-Dataset/blob/033bbe0ecc5283128cae590c447875066847f298/metadata/textile/textile%20bending.json) and the same three pinned trajectories described in the prior note.

The rod asset is an objectively measured **nominal simulation asset**, a finite circular cylinder with length 0.400 m, radius 0.002 m, original local axis +Y, 4,482 vertices and 8,960 triangles (all edges have incidence 2). Author's mesh is not proof of actual lab-rod diameter or gripping fixture dimension. A plain ideal cylinder with this geometry suffices for sparse contact observability; no reason to copy its mesh. Source sheet is flat in local YZ, extent ±0.2 m on each axis. 81×81 vertices (6,561), 12,800 triangles, 19,360 unique edges, 320 boundary edges, uniform 5 mm rectangular pitch, edge lengths 5 and 7.071 mm, all-edge mean 5.684650516 mm. Surface area sums to 0.16000000000000003 m². The new offline audit derives these from the source vertices and face indices, rejects nonfinite/nontriangle/degenerate/mismatched data.

**Attachment ambiguity:** manifest nominal rods are 410 mm apart along X, sheet centered between them and rotated +90° about Y. Consequently each undeformed nominal sheet edge is 5 mm from the rod axis, **3 mm of air gap** to its cylindrical surface, not touching. Source metadata states edges attached, but does not give physical clamp/joint geometry, local anchor offsets/bond width, slip/roll constraint, exact loaded/rest transition, or whether there is extra edge material. Do not set pins at rod centers, snap sheet edges, invent pre-tension, or declare this geometric gap to be missing physical cloth. Real initial rods' measured center distance ~404.65 mm differs from nominal; actual first marker rows already curve and have left/right differences. In trial 1, first-frame edge-mid marker heights are 282.481/293.288 mm vs end rows 294.510/296.380 and 292.719/300.608 mm. Those are measured marker samples, not a full photographed 3D surface. The 14 markers are in two chains, nominally 50 mm apart and exclude the attachment lines. Fixture occlusion and unobserved interior make full initial state indeterminate.

## 3. Same satin material: calibration closure, and what is not identified

| Parameter, same satin bending metadata | Audit |
|---|---|
| Area mass | 0.07121 kg/m² × 0.16 m² = 0.0113936 kg, closure exact. Thickness 0.00014 m. Uniform area mass is a reasonable source-model convention, not a separately measured local density field. Paper states 8 mm reflective adhesive markers of negligible mass for deformables. |
| Gravity | Standard terrestrial reference g=9.80665 m/s² gives total weight 0.11173304744 N and areal gravity load 0.6983315465 N/m²; local g not measured in these files. Lab up/down is apparent from observations; no source measured acceleration calibration supplied. |
| Membrane | K_s=77.15638 N/m, K_sh=1.00797 N/m. A.2.1 uses Style3D instrument tests in warp/weft/bias; final stretch value averages warp and weft. A.2.2 defines free-transverse tangent stiffness, not complete nonlinear directional constitutive law. Transverse response/Poisson coupling, stiffness curves and mixed strain are absent. |
| Bending | Kθ=1.47498e−6, discrete hinge torque/angle slope (paper A.2.2). No thickness-power or continuum flexural modulus may be read from its value alone. Calibration specimen dimensions, separate directional stiffnesses, raw angle/moment curves and hysteresis not supplied. A.2.1 reports cantilever instrument and one-square-meter hanging check, but does not give a verified same-satin physical equilibrium target/edge conditions in this released trial set. |
| Friction/restition | Metadata fabric friction .476749, restitution .22468; rods wood friction/restitution .1/.1. A.2.1 reports incline and collision methods. One friction value is not independent static/kinetic, self-friction, directional or contact-pair coefficients. Exact anchor interactions, rubber/pad/clamp contacts, latency and cloth thickness/contact offset unknown. |
| Dynamics | Bulk translational inertia from area mass; no measured distributed rotational inertia field, structural damping, air density/velocity/permeability/drag or full reaction-force time series. Input rod poses sampled at 30 Hz, source acquisition 180 Hz downsampled; intersample motions/forces not measured. Cloth acceleration from noisy sparse 30 Hz samples cannot resolve a full force budget. |

Recompute author's *mapping conventions* solely as diagnosis. Isotropic plane stress has E=K_s/t=551,117 Pa and ν=K_s/(2K_sh)−1=37.27315, outside ordinary positive-ν interval. In their Isaac mapping a fixed fallback ν=.45 preserves stretch but not measured shear; their mesh-specific bending input Kθ/(4t³)=134,382.289, not general intrinsic modulus. Genesis nominal distance/hinge compliances are 1/K_s=.0129606910 and 1/Kθ=677,975.2946: per-constraint coefficients with mesh/substep-dependent effective response; no independent shear channel. Their Newton VBD replaces shear with K_s/2.7=28.576437 N/m, **28.35 times measured shear**; derived area coefficient 30.774625, edge input Kθ/mean_rest_edge_length=.000259467138 for the measured source mesh. These effective mapping numbers describe the paper's configuration; none turn incomplete measurements into complete physical law. The paper's Section 5.1 and Table 3 report best normalized bending RMSE 7.94× physical repeat baseline for satin; Table 5 is a **cross-engine** 1m four-corner simulated sag comparison, not a physical measured target. Satin simulated center sag differs 126.626–170.289 mm across solvers there. It cannot be adopted as real experimental ground truth or used to tune our independent model.

The nominal source square-plate hinge convention and discrete triangle density are now known, but the identifiable bending-only coupon protocol of the source instrument is not. The moving-rod experiment mixes membrane, bending, friction/attachment, initial curvature, gravity and transient motion. No known separate pure bending torque/displacement curve with those exact specimen conditions. This precludes an honestly calibrated standalone forward simulation or static whole sheet reconstruction from these inputs.

## 4. Quantitative observable stationarity and contact screen

The original tool `tools/audit_gauge_satin_observability.py` uses verified files and prior marker correspondence (only first-frame XY for labeling). Scans all contiguous 61-sample windows, whose first/last samples are exactly 2 s apart. Paper A.2.2 static simulated-sag criterion: <0.2 mm peak-to-peak and <0.05 mm difference of half-window means. Here apply those numbers to mean mid-edge-sag (two edge chains, **not** unobserved cloth center), and additionally require every observed marker and both modeled rod geometry proxies to stay <0.2 mm from its own first position across the window. Rod proxies consist of two axis ends and four side points retaining measured XYZW roll. First/last 30 samples form halves, midpoint excluded. Additional full sampled point/rod displacement criterion is this audit's conservative eligibility check, not claimed as published author criterion.

| Measured trial | 1 | 2 | 3 |
|---|---:|---:|---:|
| frames | 385 | 434 | 422 |
| possible 2 s windows | 325 | 374 | 362 |
| scalar mean edge sag criterion passing windows | 7 | 51 | 16 |
| rod tip and side point criterion passing windows | 241 | 288 | 273 |
| also all 14 measured marker positions pass | **0** | **0** | **0** |
| least max(marker, rod) excursion window starting frame | 321 | 367 | 359 |
| within that window, largest marker displacement (mm) | 1.21111 | 1.01817 | 1.00666 |
| within that window, rod proxy displacement (mm) | .08843 | .12029 | .09801 |
| mean edge sag in that window (mm) | 83.7894 | 83.7813 | 83.8130 |
| peak mean edge sag over whole record (mm) | 107.4985 | 103.0790 | 107.4792 |
| first peak sample time (s), JSON clock | 1.5000 | 1.5000 | 1.7333 |
| largest 3-point curvature (m⁻¹) | 43.6671 | 42.4493 | 43.7003 |
| closest measured marker to modeled rod surface (mm) | 7.6778 | 14.5836 | 7.2040 |
| sampled marker points inside modeled rods | 0 | 0 | 0 |

Mean edge sag is scalar reduction; prior intake reported maxima over either chain individually, so its peak values differ. The near-constant proxy late in each recording conceals millimeter-scale marker motion. This may reflect actual residual motion, mocap uncertainty, or both. We do **not** declare stationary ground truth merely because the rods/one scalar are near steady, nor extrapolate unobserved equilibrium. No genuine strict static test state is identified under the predeclared eligibility screen. No all-surface force/contact determination.

Contact screen uses analytical capped-cylinder signed distances, derived source asset dimensions plus recorded rod position/quaternion. Control at rod center returns −2 mm, as expected. All real marker samples outside the two *modeled* cylinders only; not proof of no cloth penetration, unseen contact, cloth-to-fixture interaction, true attachments, or self-contact. At closest moments there are still >7 mm between sampled markers and modeled surfaces. Preserve strict existing candidate full triangle-interior and material-area gates, including edge/face sample and swept contact/self-contact. Sparse source points cannot validate hidden cloth geometry. The rod proxy geometric motion can be measured despite unresolved fixture dimensions; it does not validate the constraint at a real attachment.

## 5. Reproduction, metrics, next decision

```sh
python -B tools/audit_gauge_satin_observability.py \
  --manifest 'textile bending.json' --trajectory 1.json --trial 1 \
  --rod-obj rod-40.obj --textile-obj textile-40_40.obj
```

All source digests required, including geometry; no default input substitution and no external network used by the tool. Original metric code imported from earlier independent intake. Actual runs at all three pinned trials obtained [scalar audit results](gauge-satin-observability-results-20261225.json) in ~6.08 s CPU analysis wall time (excluding data acquisition). Diagnostic checks: exact source replay prediction yields zero spatial, curvature and event-time error; 3-frame delayed marker-only control detects exactly +0.1 s event delay in all three, without adjusting actual rods/time; center test detects −2mm modeled-cylinder interior. Earlier intake tested 1mm position shift independent of curvature. A future prediction packet is still required to use exact labels, original sample times and both source rod transformations. Score **absolute position and vertical RMSE, p95, curvature-vector RMSE, peak sag magnitude and signed peak event timing error, modeled-rod sampled contact separately**. No registration, retiming, target matching or change in allowed strain/contact thresholds. No solver was run and no claim of achieving physical shape/motion fidelity.

Before a future forward candidate, require same-satin directional/nonlinear membrane/bending calibration and definition of Kθ fixture/discrete conversion, physical attachment and unloaded/rest geometry, measured damping/airflow and relevant friction pairs for rapidly moving cloth. Obtain a verified actual static state or single identifiable instrument mode with same calibration specimen; otherwise report source-limited HOLD instead of guessing. For garment adoption, independently prove cloth length and strain, near-leg/sleeve anatomical contact, measured gravity/dynamics, finite-segment/triangle and continuous swept contact and realistic camera-visible motion. Source video suggests rounded evolving folds and delayed lower cloth motion, but supplies no human-motion bridge. Seventeen other trials remain untouched; do not treat these three examined records as held-out data. No production integration.

Worst unresolved issues in order:
1. Actual anchor/rest tissue configuration and entire initial/loaded surface are unknown; cannot even reconstruct all boundary constraints faithfully.
2. Directional stretch/bend and cross-coupling/damping/air/contact parameters insufficient to identify correct physical time response. Published isotropic priors would exceed measured shear by ~28×.
3. There is no qualified full measured static state, no video time synchronization or full surface/nonpenetration ground truth. Further numerical tuning now would not resolve these gaps.
