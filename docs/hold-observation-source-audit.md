# HOLD 002/004 observation provenance and uncertainty audit

**Decision: do not smooth the public BVH to manufacture a passing jerk
result.** The source material is processed optical skeletal kinematics,
not synchronized raw marker observations plus a documented uncertainty
model and force/pressure measurements. We can account exactly for how
our fixed-station geometry transforms the *published* observations, but
cannot separate residual optical/rig-solving noise from actual human
high-frequency foot movement or certify the relevant physical station.
The prior [Take 002 numerical HOLD](hold-cross-source-002.md) and
[exact mathematical decomposition](hold-cross-source-002-jerk.md) stand.
No code, new data, processing, correction, pose export, dependency,
training, visual or production change in this documentation-only audit.

## Exact first-party materials checked (2026-12-25 JST)

The original data is RAI Institute/Boston Dynamics, HOLD: Humanoid
Omniskill Loco-manipulation Dataset, October 2026. Pin the existing
source repository revision `f80b04d384d4ec8922c88deada878c88597a3cf9`.

- [Official README at the fixed revision](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/README.md),
  blob `c879c0d7eb6fed83b7aff44e98956d4bc23b8e70`.
- [Official processing documentation](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/docs/process.md),
  blob `e46c453cfe033602dd9c6c5225e9b7eda3c45ce0`.
- [Official preview index](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/docs/preview.md)
  distinguishes original/mirrored and 100%/80% for both exact takes.
  Its video, still and GIF listings are not ground-force records; no
  new media fetched in this audit.
- [Official G1 derivative specification](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/docs/g1.md)
  identifies HDF5 trajectories as robot retargeting from reduced-scale
  BVH, not the original human capture.
- Zhang et al., RAI Institute/Boston Dynamics, [HuMBLE: Human Motion-Driven
  Behavior Learning for Embodied Locomotion, arXiv:2610.10489v1](https://arxiv.org/abs/2610.10489v1),
  dated 2026-10-07. [Methods (PDF p.12)](https://arxiv.org/pdf/2610.10489#page=12),
  subsequent command annotation discussion; [Supplementary S2 (PDF p.21)](https://arxiv.org/pdf/2610.10489#page=21).
  These are the actual authors' primary descriptions linked by the
  dataset, rather than a third-party synopsis.

Full fixed-revision repository tree was enumerated (not truncated).
It contains 1,104 BVHs, 251 HDF5 files **all under data/g1**, preview
images/movies, Markdown and a preview-generation shell script; no C3D
or equivalent marker/time/residual files, force-plate/pressure data,
calibration-session files, per-take gap-fill masks or source-processing
implementation in that public tree. No raw capture data was downloaded.

## A. Exact local public-source provenance

Official original 100% Git-LFS pointers were re-read at fixed revision
and checked against existing local byte counts/SHA-256. No LFS data
download or re-export occurred.

| Take (original human-scale, not mirrored) | Bytes | Local/official SHA-256 | Motion header |
| --- | ---: | --- | --- |
| [002](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_002.bvh) | 3,113,381 | `4b8c308a98816e31fca3b735d1c027b15e318b355d48d547dcc8e0c0762cbc9f` | 3900 frames, .008333 s |
| [004](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh) | 3,052,341 | `b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576` | 3824 frames, .008333 s |

The LFS pointer blob identities are respectively
`613a521653dd243fbb6acb36e6634100210da2a0` and
`55fcad5824eb332343183d0e15f42d76bd2b6261`.
No 80% data and no output retargeted robot motions used. The original
100% files already contain processed human skeletal animation, not
unprocessed marker trajectories; “original” here is the distributor's
scale/mirroring category, not absence of signal processing.

The nominal 120-Hz acquisition is documented. BVH's decimal header
.008333 s corresponds to about 120.0048 Hz, relative difference from
1/120 about 40 ppm. Use the header for both source and target, as before;
a uniform change of delta-t multiplies the third differences of both
by the same dt^-3 factor and cannot turn the 1.442086 jerk ratio into
a <=1.15 pass. There are no per-frame hardware timestamps/jitter records.

## B. Sensor, marker and filtering findings

| Question | Confirmed public primary evidence | Missing for the two exact takes |
| --- | --- | --- |
| Capture hardware | Vicon optical motion capture, nominal 120 Hz; calibrated marker set and performer-specific character rig (Methods p.12). | Camera models/count/placement, lens and reconstruction parameters, capture-volume calibration report, sync/timestamp error, per-marker accuracy or covariance. |
| Gap treatment and filtering | Missing raw marker observations repaired with interpolation and skeletal constraints, then high-frequency suppression; rig fit to refined markers before BVH export (Methods p.12). | Filter family, cutoff in Hz, order, passes/phase, implementation, padding/end handling; exact gap interpolation method, max gap, gap IDs/ticks, per-take settings and pre/post-filter residuals. |
| Coordinate system | Both BVH roots named Z_UP_WORLD_ORIGIN; zero root bind offset. Official estimated soles near z=0 in modeled flat double support, local Z gravity-aligned and X directed toe-ward; rotations specified by each BVH joint's channel order. | Measured ground-plane coefficients/residuals, exact global axis registration to a force system, per-take floor calibration, attachment-marker coordinate scheme. |
| Physical foot marker placement | Actual author processing explicitly notes original foot-bone errors from calibration/marker movement; four appended Estimated sole bones are constructed skeletal features, not measured skin markers. | Raw anatomical marker names/positions on actual performer, cluster layout, shoes/sole thickness, exact actor static/dynamic foot calibration, true anatomical MTP axes and ROM. |
| Support/contact | Official heuristic uses foot/toe height and velocity during candidate double support to solve a constant sole-bone pose; admits floor/heuristic failure and reuse from a similar take where needed. | Exact threshold values/cost weights and fit residuals, per-take list of manually reused estimates, synchronized foot pressure/force/contact truth and center of pressure. |
| Reduced scale | More compact variant is 0.8 geometry and frame time scaled by sqrt(.8) without resampling in that variant, to preserve nominal gravity. | Exact rig solve implementation, but reduced version irrelevant to these two verified 100% takes. |

### Important distinctions from the primary paper

The dataset itself is an optical motion library. The separate later
robot-reference/command-annotation workflow includes estimated torso
velocities, a low-pass filter and a backward time shift for intended
steering. That is **not** a documented filter or timing offset for the
published human-foot BVH samples. The paper's ground reaction force
limits and end-effector wrenches belong to robot policy training/simulation
termination or privileged observations (supplement S5/Table S4), not
measured human ground forces for 002/004. The authors' later [HLO-AMP
object-interaction article](https://rai-inst.com/resources/blog/teaching-humanoids-to-move-with-the-objects-they-carry/)
describes a different research task, not evidence of these two walking
takes' sensors. We therefore say no pressure/force data was available
for our captures, not that no force plate ever existed in the lab.

Both actual headers have individual channel orders:
root and Foot X/Z/Y, ToeBase X/Y/Z, Estimated soles X/Z/Y.
The previous parser uses each declared ordering rather than imposing a
global Euler convention. Estimated heels are children of their Foot
and estimated toes of their ToeBase. The numeric length units are not
explicitly declared in the BVH headers or fixed repository processing
specification; paper's actor height 178 cm and its conceptual 1m→.8m
scaling make metre values plausible but do not establish an explicit
per-file coordinate-unit declaration. Keep our prior explicit
anatomy-relative conversion, not silently replace it.

A direct lightweight header-only comparison (no frame FK/optimization)
confirms the foot/toe bind segment offsets are otherwise the same in
these two takes, while the *Estimated* sole offset differences in
native units are:

- right heel vector difference 0.00634661,
- right toe 0.00100419,
- left heel 0.00106626,
- left toe 0.00083457.

Thus even corresponding estimated sole bone names need not be one
identical model/material landmark across takes. These are differences
between **estimated local bind offsets**, not observations of absolute
skin slip or physical sensor error. Nothing in the public per-take
metadata identifies whether the reuse fallback occurred in 002 or 004.
Our 12-condition marker analysis is separately declared, not a
reproduction of the distributor's undocumented heuristic thresholds.

For context only, manufacturer's [subject calibration guidance](https://www.vicon.com/support/faqs/why-should-i-complete-a-subject-calibration-within-nexus/),
[system-performance variables](https://www.vicon.com/support/faqs/what-variables-can-affect-a-systems-performance-and-how-can-i-maximize-the-effectiveness-of-my-system/)
and [Plug-in Gait lower-body markers](https://help.vicon.com/space/Nexus220/897716549)
explain sensitivity to skin marker movement and actual heel/toe marker
placement. These are generic Vicon references, **not** evidence HOLD
used Nexus/Plug-in Gait, that exact marker template, or any claimed
accuracy from product marketing.

## C. What can and cannot be identified from our current data

The earlier Take 002 failure is a deterministic fact about the public
processed sequence and the fixed-station model:
original source ankle peak 349.918 m/s³; station-corrected target peak
504.612 m/s³ on the same stencil ending643. Existing 1.15 threshold
would permit 402.406 m/s³; excess 102.206 m/s³. The previous exact
decomposition attributes the computed target trajectory to mapped foot
rotation at a real target lever arm and leaf rotation, rather than
numerical IK inability or a changing material ID.

However the original processed BVH rotation is itself the result of
raw observation, missing-marker interpolation, constraints, temporal
filter, and skeletal mapping. Without their numerical details or a
second synchronized measurement, the apparent high frequencies in
that exported orientation cannot be uniquely classified as human
movement, marker error, solving artifact, or filter effect.
Post-filtering those rotations yet again and choosing parameters to get
under 1.15 would evaluate a different observation hypothesis and
conceal the original failure.

Illustration only: prior 4-tick third-difference sensitivity is
8 epsilon/dt³ for independently bounded positional error epsilon at
each sample. 1 µm → 13.83 m/s³, 10 µm → 138.26 m/s³. A hypothetical
0.01° rotation perturbation at the actual 164.125 mm bind lever could
move a point by about 28.65 µm in the unfavorable direction, yielding
a worst-case finite-difference bound near 396 m/s³. None of these
errors is a measured property of the actual Vicon trial; the actual
temporal correlations from filtering and skeletal fitting are unknown.
Do not infer noise from these sensitivity examples or use them as a
tolerance added to the existing result.

An estimated foot bone position close to the floor does not identify
a fixed material point, ground reaction force distribution, or toe
rolling phase. A measured center-of-pressure trajectory, if obtained,
would itself represent distributed load and not necessarily one
material vertex. Current 004 limited numeric passes and 002 HOLD are
judgments of conditional geometry and finite sample constraints, not
certificates of natural physical locomotion.

## D. Independent future study design (no model or code implemented)

1. **Freeze today's benchmark.** Keep exact source hash, full sample
   range, raw published-BVH diagnostics and failure results. Never call
   the exported processed BVH unfiltered raw motion. Any new research
   candidate is a separately versioned method. Preserve current strict
   geometric/floor/ROM and jerk labels independently of uncertainty.
2. **Obtain authoritative observability before de-noising.** Needed:
   raw calibrated labeled marker positions and visibility flags,
   original hardware timestamps, actor/foot static and dynamic
   calibration with footwear/sole geometry, camera/floor calibration
   residuals, exact gap-fill masks and interpolation method/limits,
   exact filter transfer function and edge handling, skeletal solver
   parameters/fit residuals, and per-take sole-estimate reuse/failure
   annotations. Do not reverse-engineer an arbitrary Butterworth cutoff
   from a desired pass. If these artifacts are unavailable, classify
   physical-vs-observational origin as unresolved rather than filling
   them with typical Vicon values.
3. **Independent contact reference.** Obtain an explicitly authorized,
   synchronized force-plate/insole pressure measurement with laboratory
   coordinates, timing and calibration uncertainties, plus side/front
   synchronized observation images. Establish force/contact definitions
   and onset/offset tolerances before analyzing model success. Compare
   predicted geometric bearing points, actual contact timing/area and
   pressure center as distinct observables, not identical labels.
4. **Uncertainty propagation with a held-out method.** If supplier
   calibration gives a numerical covariance for processed marker/pose
   observations, propagate it through source joint/foot/toe/point
   geometric Jacobians. The covariance for the third difference should
   include the four-sample covariance blocks (including filter-induced
   temporal and source ankle/rotation cross correlations), e.g.
   D Σ D^T for the actual fixed finite-difference stencil. Treat bias
   (floor/marker offset) separately from temporal observation noise and
   from modeled station mismatch. Pre-register any statistical or error
   set, and report original published-sample numerical results,
   uncertainty intervals, and physical-truth validation separately.
   An interval that crosses a physical acceptance boundary is
   indeterminate, not a pass. An unsupported assumed uncertainty is
   not permitted to relax the 1.15 numerical guard.
5. **Reproduce documented processing before any experimental smoothing.**
   If the actual filter and raw data are authorized, reproduce the
   official pipeline from raw source, compare export residuals and
   independent pressure/marker truth, and identify whether uncertainty
   is adequately explained. A future noise-aware solver/rolling
   contact hypothesis must be justified by these measured residuals
   (not target ratio tuning), versioned separately and evaluated on
   frozen held-out trials/actors/morphologies, all original geometry
   checks, source displacement, jerk and actual rendered natural motion.
   If the needed independent measurements don't exist, hold that
   claim rather than “repairing” archived observations.

No external contact has been sent to the authors. Any request for
additional nonpublic sensor/calibration data would need separate
authorization and suitable access.

## E. Usage conditions

HOLD's fixed-revision
[CC BY 4.0 license](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE)
([official legal text](https://creativecommons.org/licenses/by/4.0/legalcode.en))
permits use and adaptation including commercially within its scope,
requiring retained credit/license/source and indication of changes
when sharing; no additional restrictions incompatible with that license.
Credit RAI Institute and Boston Dynamics, exact dataset/revision/take,
and state when coordinates or motion have been transformed. The license
does not itself clear all privacy/publicity/moral rights, and supplies
no empirical accuracy warranty. Existing project boundary remains
more conservative in handling local capture assets: no raw files,
marker samples, source motion arrays, source/target meshes or preview
media reuploaded; only public source references and aggregate
diagnostic notes. The article also carries CC BY 4.0 as indicated on
arXiv HTML. No direct source text or third-party images are copied into
the project.

**Final audit state:** source acquisition and format provenance are
authenticated; numeric uncertainty, actual marker placement,
sample-wise correction history, exact filter and human contact forces
are not available from these primary records. The physical origin of
the 002 jerk excess is unresolved. Continue to distinguish deterministic
code/geometry evidence from unobservable physiology, keep both previous
positive limited tests and independent HOLD, and do not alter production.
