# Dynamic-support interpretation and one closing-stance endpoint — HOLD

Date read and measured: 2026-12-25. Prior research:
[72af503 registered reach-height](registered-material-reach-height-hold.md).
This review preserves its **exact** authored 241 samples, root path, time,
hip-width registration, source-independent neutral torso/arms, and fixed sole
references. It neither changes the prior actor candidate nor recovers
unmeasured motion from the 004 reference. The only additional posed
candidate is a **separate stationary endpoint**, not a simulated closing step.

## Primary reference observations

- Hof, Gazendam and Sinke, *The condition for dynamic stability*, 2005,
  DOI [10.1016/j.jbiomech.2004.03.025](https://pubmed.ncbi.nlm.nih.gov/15519333/).
  The static mass-centre/BoS rule is insufficient during motion. An
  idealized inverted pendulum gives XCoM from actual mass CoM's horizontal
  position and velocity, using the pendulum's natural frequency.
  Experimental examples use force-plate-based measurement; an arbitrary
  surface centroid cannot substitute for that mass estimate.
- Curtze, Buurke and McCrum, *Notes on the margin of stability*, 2024,
  DOI [10.1016/j.jbiomech.2024.112045](https://pubmed.ncbi.nlm.nih.gov/38484652/),
  [publisher search text](https://www.sciencedirect.com/science/article/pii/S0021929024001222).
  Instantaneous extrapolated-CoM margins and overall gait stability or fall
  risk are different. In ordinary forward gait the AP XCoM can exceed the
  current support boundary; velocity, chosen boundary and axis matter.
- Ryckewaert et al., *Biomechanical mechanisms and centre of pressure
  trajectory during planned gait termination*, 2014,
  DOI [10.1016/j.neucli.2014.03.004](https://pubmed.ncbi.nlm.nih.gov/24930945/).
  Thirty healthy participants, 90 trials, optoelectronic tracking plus force
  platform: in this task the subjects stopped in two steps, with
  longitudinal braking, lateral CoP transfer and settling. This is a
  specific protocol, not a universal mandatory step count.
- Kwon et al., *Kinetic and Kinematic Analysis of Gait Termination: A
  Comparison between Planned and Unplanned Conditions*, 2023,
  DOI [10.3390/app13127323](https://www.mdpi.com/2076-3417/13/12/7323).
  Twenty young healthy subjects, 100 Hz motion capture and 1000 Hz
  force plates. Planned stopping ended with the trailing foot closing to
  parallel stance and a 3 s upright hold, whereas sudden stopping differs.
  Their planned-stop average velocity 1.11 m/s is substantially higher
  than our authored 0.25 m/s peak. Their Figure 2 was directly inspected
  ([image](https://mdpi-res.com/applsci/applsci-13-07323/article_deploy/html/images/applsci-13-07323-g002-550.jpg)):
  illustrative schematic, not a photograph. Terminal planned stance
  shows feet close and knees near upright rather than the bent, staggered
  sudden-stop diagram. The paper's joint ranges and experimental stop time
  are **not** thresholds for this authored slow one-step.
- Hase and Stein, *Analysis of Rapid Stopping During Human Walking*,
  1998, DOI [10.1152/jn.1998.80.1.255](https://doi.org/10.1152/jn.1998.80.1.255).
  Published experiment describes different stop-step solutions depending
  on phase, with a trailing recovery step in some situations. A staggered
  braking pose may be valid for a particular stop, not a reason to force
  every stop to feet together; their sudden stops are not our planned
  stationary finish.
- Lavikainen et al., *Gait data from 51 healthy participants with motion
  capture, inertial measurement units, and computer vision*, 2024,
  DOI [10.1016/j.dib.2024.110841](https://www.sciencedirect.com/science/article/pii/S2352340924008059).
  **Actual published video frames** inspected directly:
  [Fig. 2](https://ars.els-cdn.com/content/image/1-s2.0-S2352340924008059-gr2.jpg)
  and [Fig. 4](https://ars.els-cdn.com/content/image/1-s2.0-S2352340924008059-gr4.jpg).
  Visible adult walking in the lab: rear heel raised and forefoot bearing,
  leading foot down, slight knee bend, trunk upright but arms not fixed
  in an A-pose. This is mid-walk, not an actual terminal photo. The protocol
  subsequently returns the participant to a stationary orientation like
  the initial one. It has synchronized 42 marker/video 100 Hz and force
  plate 1000 Hz recordings and anthropometry; actual video not included in
  the open raw dataset; no new raw data downloaded. Useful future
  validation source if separately authorized and if the terminal force
  measurement window actually exists. Photographs, images and code were
  not copied into this repository.
- For quiet upright control, *Behavioral effect of knee joint motion on
  body's center of mass during human quiet standing*, 2014,
  [PMID 25248799](https://pubmed.ncbi.nlm.nih.gov/25248799/) measured eight
  adults on force platform. Even real quiet standing is multijoint, not
  merely a locked-knee pose. We therefore use the actual model's own
  initial standing knee values as an authored consistency diagnostic,
  not prescribe a clinical normal angle.

## Re-evaluation of the exact motion

From the same 37,105-vertex weighted full GNM mesh, compute the
area-weighted exterior-skin centre `p` using fixed neutral triangle
area shares. It is a **surface** mass-free proxy. For XZ only use
unchanged 120 Hz samples, centered second-order finite differences
(with endpoint differences), no filtering or pose changes. Declare
the ideal-model length 0.800396284 m (mean actual two-link chain
length), g=9.81 m/s², 1/ω=0.285639345 s. Illustrative quantities:
`Xlike=p+p_dot/ω`, `Ulike=p-p_ddot/ω²`. The latter follows the
ideal constant-height point-mass/no-counter-rotation pendulum only;
it is not measured centre of pressure. The actual Y is varying; full
mass, GRF, COP, angular momentum and contact pressures are missing.
The geometric 4-mm material patch hull is an optimistic footprint,
not the loaded base of support. ML and AP signed projection intervals
are reported separately; even an inside rectangular bound is not
proof of inside convex hull. Negative projected margin means outside
that axis only.

| Right-only support (96 original ticks) | Hull exterior (all 96) | ML signed margin | AP signed margin |
|---|---:|---:|---:|
| Skin-area centre | 156.114–197.933 mm | -149.230 to -149.019 mm | -108.877 to +36.980 mm |
| X-like | 163.622–213.672 mm | -149.348 to -148.882 mm | -134.928 to -19.316 mm |
| U-like | 152.350–225.798 mm | -149.805 to -148.404 mm | -153.206 to +111.771 mm |

During right-only support the area-centre ML velocity is only
-0.826 to +0.573 mm/s; AP velocity +3.464 to +283.077 mm/s.
ML acceleration -7.084 to +8.969 mm/s²; AP -0.6795 to +1.1021 m/s².
The significant **ML** offset remains after the velocity term; one
cannot explain it away with the normal AP extrapolation in forward
walking. This identifies absent lateral body transfer in this model
proxy, not a measured human dynamic instability or fall. Current
loads, physical COP and true XCoM remain unknown. On terminal double
support (31 ticks) both centre and X-like are inside the optimistic
geometric hull; last centre speed is numerical zero. The endpoint
is kinematically stationary but may have an unacceptable knee pose.
No inference of physiological balance or real contact made.

Original fixed-point weighted checks reproduced bit-for-bit aggregate
values from 72af503:
- max bone drift 1.6653e-16 m, ankle residual 2.5019e-16 m,
  whole-skin floor +1.863 nm.
- max stance anchor errors 26.248 nm / 24.660 nm, horizontal slip
  3.576 µm/s per side; min foot floor 1.967 nm above plane.
- thighs, ankle goals, body root trajectory, time, yaw and support
  identity all unchanged; previous numerical acceptance retained.
  True finite load patch was never established.

## Why simply changing Y cannot fix the stopped knee

At the old stationary end with old fixed supports (left station .25 m,
right station 0) and unchanged modeled midpoint XZ at (0,.25) m,
left knee flexion is **44.82447°**, right **4.11521°**. The original
initial stance had left **5.55309°**, right **6.56738°**. Use these
two exact initial flex angles as each side's *own-model* cap alongside
the old rated lower flex limit; constrain only the hinge geometry.
No ROM metadata or clinical thresholds edited. Let hip be above its
fixed ankle and solve the exact per-side interval for modeled hip
midpoint height from the unchanged kinematic chain.

| Old final fixed anchors | Y interval for at most that side's initial flex |
|---|---:|
| Left | 0.882347077–0.883829525 m |
| Right | 0.817540818–0.819675426 m |

There is no overlap, gap **62.67165 mm**. With this fixed pelvis
orientation, XZ and ankle goals, an arbitrary height correction cannot
deliver both knees at-or-below their original initial angles. This is
a geometric necessity, independent of soft-min design, IK grid, visual
appearance or dynamics. A staged stop may temporarily bend a knee;
the designated quiet final stance should not entrench that bend.

## One separate stationary candidate: trailing foot closes

Choose the same terminal **route station** .25 m for the right sole
(reference XZ=(-.160574861,.159527157) m), leaving left terminal sole,
root XZ, shape, solver, foot orientation fixed. This is not a re-anchor
while standing: the original right sole remains fixed for its entire
recorded authored one-step. The separate static pose represents a
possible position **after** a further completed closing step. That
additional step and its clock/support transfer are absent; do not add
it to the old one-step or assume it physically occurs. There is no
joint optimization of Y, route and foot sites. The previously defined
one-mm softened upper reach formula is evaluated at this one changed
stationary anchor configuration, not re-tuned. Midpoint Y becomes
0.882347077 m, identical to actual former initial standing height
(and 63.67165 mm above original stopped midpoint). The right site and
left site are the initial site pair translated exactly +.25 m in Z.
Thus near-initial knee values are a predicted geometric outcome,
checked on actual weighted skin:

| Actual isolated endpoint | Left | Right |
|---|---:|---:|
| Knee flexion | 5.55309° | 6.56738° |
| Existing rated zero-twist ROM | pass | pass |
| Floor gap | +1.967 nm | +1.967 nm |
| Fixed anchor error | 26.248 nm | 57.344 nm |
| Initial-foot translation difference | 52.154 nm | 59.605 nm |
| Actual whole-foot route-corridor reach | .245860 m | .247439 m |
| Existing floor-band projected upper sum | .655485 mm² | .626507 mm² |
| Exact finite coplanar area at minimum | 0 | 0 |

All bone drift max 1.11e-16 m; ankle residual 5.00e-17 m. Full skin
minimum +1.863 nm; surface-area centre inside optimistic geometric
hull (0 m unsigned exterior distance). Natural stationary endpoint
geometry significantly improved but still **no real finite contact**,
no known mass COM or CoP. A single isolated sample speaks neither
to slip nor acceleration nor settling dynamics. The prior actual
one-step motion is untouched.

## Decision and residual faults (worst first)

1. Neither existing nor alternate endpoint provides finite measured
   load area or actual forces; upper body and lateral mass transfer
   remain unverified. The dynamic ideal proxy is **not** real XCoM.
2. The closing foot needs an additional explicit bilateral support
   transfer, timing and acceleration/jerk/contact checks; no such
   sequence exists here. Do not splice the isolated pose onto the
   moving body or relabel the old fixed station.
3. Actual toes/heel-roll, independent mass and upper-body/arm motion,
   natural look and cloth have not been validated. Quiet stance
   duration and stop strategy from human experiments cannot be inferred
   from a static frame.

Status: old scoped fixed point result preserved; separate stronger
stationary geometry only. **Whole gait, stop, dynamic support HOLD.**
No production changes.

## Reproduce / cost

Source-only research, same exact pack hashes and official licensed sources
described in 72af503. All observations evaluated in controlled memory on
the existing free one-thread CPU. Successful run exact export 4.91 s,
model load 3.37 s and 241 full meshes plus single static candidate
33.56 s. First run completed geometry but JSON NumPy bool serialization
failed; corrected explicit bool and re-ran, no numerical logic changed.
Four data-free synthetic guards passed in memory. Formal CI not run.
No raw source, rendered image or derived geometry committed.

```sh
python -B -m pytest -q -p no:cacheprovider tests/test_terminal_support.py
python -B tests/diagnose_terminal_support.py /path/Walk_Random_Take_004.bvh /path/verified-pack /path/gnm_body.npz
```
