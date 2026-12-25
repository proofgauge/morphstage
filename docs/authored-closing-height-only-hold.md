# One Y-only minimum-jerk closing trajectory — still HOLD

2026-12-25. This is a separate authored diagnostic from
[339e69c closing step](authored-closing-step-hold.md). It keeps the old
first 241 samples and all 481 timestamps, all sole world sites, swing and
stance clocks, fixed foot orientation, registered GNM shape, pelvis
orientation, root XZ, existing ROM and numerical acceptance bands.
Only modeled bilateral hip-midpoint Y in the already present 0.8 s right
closing swing changes. No new movement is obtained from the captured
004; its role remains rest anthropometry only.

## Measured human reference, with distinctions

- Wu, Simpson, van Asseldonk, van der Kooij and Ijspeert, *Mechanics of
  very slow human walking*, 2019,
  [DOI 10.1038/s41598-019-54271-2](https://www.nature.com/articles/s41598-019-54271-2.pdf).
  Eight valid adult subjects walked on force-sensing treadmill at about
  0.1, 0.3, 0.5 and 0.6 m/s and self-selected speed. Marker/force
  data resampling to 100 Hz and 20 Hz low-pass, derived OpenSim
  joint/force results low-pass 6 Hz; no filter transferred to our
  authored model. The directly inspected publisher PDF Fig. 4 on
  p.5 shows low-speed stance knee near extension, with most large knee
  flexion in swing; both ankle and hip coordinate with the knee.
  Fig. 2/3 description and source text report longer support times,
  reduced force/power magnitudes and shallower transfer slopes as
  walking slows; at 0.1 m/s reported double support about 55% versus
  12% at self-selected speed, single-support percentages decrease.
  This specifically challenges sharp vertical/stance-extension
  acceleration in our slow closing movement. Force plates and joint
  kinetics are essential for validation, not a numerical threshold
  for the modeled root. PDF p.5 viewed, p.3/4 images blocked during
  screenshot; used their source text and figure descriptions instead.
- Massaad, Lejeune and Detrembleur, *The up and down bobbing of human
  walking*, 2007, [DOI 10.1113/jphysiol.2007.127969](https://pmc.ncbi.nlm.nih.gov/articles/PMC2075334/).
  Six adults, six speeds 1–6 km/h, treadmill force gauges and segment
  kinematics at 100 Hz. From measured GRF divided by body mass the
  investigators obtain whole mass-centre acceleration; its time
  integrations give velocity and displacement. At the lowest speed,
  normal walking vertical mass-centre peak-to-peak excursion about
  15±3 mm; at highest 34±4 mm. Flattening at all speeds elicited
  increased flexed-limb behavior and higher energy cost; this is a
  warning against suppressing vertical movement by forcing crouch.
  Study Fig. 1's text relates hip, knee, ankle angles and vertical
  movement. We did not copy figure or impose its numeric amplitudes
  on a stopping hip midpoint. Here the previous starting deep knee
  requires 63.672 mm rise of the modeled hip midpoint to close feet;
  the measured steady-walk mass-centre excursions are not the same
  physical variable and do not establish that this rise is healthy.
- Tesio et al. 2010, [DOI 10.1016/j.jbiomech.2009.10.049](https://pubmed.ncbi.nlm.nih.gov/19959172/):
  eighteen adults and instrumented treadmill, 0.30–1.40 m/s,
  1296 strides; three-dimensional mass-centre path derived from
  forces, including nontrivial lateral movement and speed-related
  vertical excursion. No independent hip-only vertical trajectory
  can replace a coupled three-dimensional body dynamics model.
- Lin, Gfoehler and Pandy, *Quantitative evaluation of the major determinants of human gait*, 2014,
  [PMID 24582352](https://pubmed.ncbi.nlm.nih.gov/24582352/):
  twenty-three healthy young adults at three speeds; analysis of
  hip flexion, stance knee flexion and ankle-foot interaction effects
  on sagittal CoM; hip adduction and pelvic obliquity important
  laterally. This motivates retaining bilateral constraints and
  measuring knee derivatives, but not copying joint traces.
- Ryckewaert et al. 2014 ([PMID 24930945](https://pubmed.ncbi.nlm.nih.gov/24930945/))
  and Kwon et al. 2023
  ([DOI 10.3390/app13127323](https://www.mdpi.com/2076-3417/13/12/7323))
  measured planned stopping and the braking/lateral CoP transfer
  before terminal standing. Earlier audit inspected actual walking
  frames from Lavikainen et al. 2024 and the planned-stop schematic.
  The present fixed authored clock and support transfer are separate
  geometric choices, not measured reconstructions. Captured
  stop/force data matching this unusually slow, fixed-XZ closing
  movement are absent.

**Measured force-to-mass-centre acceleration is not modeled hip-root
acceleration.** No measured force, segment mass or true CoM is
provided by this GNM pack. The inequality from Newton's vertical
balance cannot be used to claim actual loads from arbitrary root Y.
No clinical thresholds or data-driven human timing/curves imported.

## One phase-locked endpoint solution, not a filter

Let new closing time u=(t−2)/0.8 for t in [2,2.8]. Previous Y
endpoints are exact: Y0=0.8186754260917357 m, Y1=0.8823470768407092 m
(difference 63.671650749 mm), zero velocity and acceleration at
both. Define q=10u³−15u⁴+6u⁵, the exact original horizontal foot
progress. Candidate Y=Y0+(Y1−Y0)q, hold Y1 until t=4.
This polynomial is the unique minimizer of integral squared Y jerk
with all six endpoint conditions fixed (Euler–Lagrange y^(6)=0;
the positive quadratic norm on the admissible variation gives
uniqueness). No retuned smoothing scale, lower vertical path
optimized from frame feedback, modified timestamps or axis changes.
This is a **kinematic planning design** for continuous height, not
an empirical claim that humans minimize root jerk.

Reach: stationary L upper cap constant; R upper cap is
base Y + nonnegative swing lift + sqrt(R²−fixed X separation²−
affine-in-q Z separation²). The radical function is strictly concave
in the bounded horizontal interval. R cap lies above its endpoint
chord plus the nonnegative lift, and candidate Y is that same
phase chord between old Y endpoints. Thus reach reserve is at
least the lesser endpoint margin; L cap is constant and global
lower ceiling from old proof applies. Actual same bounds verified
every sample (old reserve intact), same non-antipodal unique hinge
branch checked; rated hip/ankle ROM sampled all 241. This is not
force balance or continuous semantic ROM acceptance.

### Root-cause decomposition before changing Y

Using exact same actual registered offsets and swing geometry, reconstruct
both reach caps and their analytic time derivatives. The left U is constant.
For the right U the horizontal radical and nonnegative lift have known
polynomial derivatives. With soft-min weights w_i, the previous height
acceleration is sum(w_i U_i'') minus the weighted variance of U_i'
divided by 0.001 m. Evaluate both terms without smoothing or retiming.
At t=2.3333333 s the right cap slope = 0.2537524 m/s, right weight
0.404218. Weighted cap acceleration **−0.5039008 m/s²**, negative
slope-variance **−15.5068443 m/s²**, total **−16.0107452 m/s²**.
This directly attributes the old large acceleration to the soft-min
crossover term. The previous 120 Hz second-difference range was
−14.005349 to +1.857758 m/s². The analytic sampled range
−16.010745 to +1.859256 m/s² explains why the finite differences
understate its peak. These are root kinematics, not body mass CoM
acceleration or actual ground reaction force.

### New root and joint derivative comparison

| Quantity, added 0.8 s motion | Old soft-min | Same clock endpoint min-jerk Y |
|---|---:|---:|
| Peak root speed (m/s) | .305797 | .149187 |
| Peak root acceleration (m/s²) | 14.005349 | .574106 |
| Peak root jerk (m/s³) | 1049.226983 | 6.774148 |
| L support knee peak angular rate (°/s) | 360.227 | 87.542 |
| L knee angular acceleration (°/s²) | 23351.917 | 681.978 |
| L knee angular jerk (°/s³) | 2255653.092 | 15335.101 |
| R swing knee peak angular rate (°/s) | 332.217 | 131.212 |
| R knee angular acceleration (°/s²) | 18702.347 | 1812.967 |
| R knee angular jerk (°/s³) | 2336351.789 | 65480.516 |
| L closing flex angle range (°) | 4.348–44.824 | 5.553–44.824 |
| R closing flex angle range (°) | 4.115–24.618 | 4.115–37.319 |
| L/R final knees (°) | 5.553/6.567 | 5.553/6.567 |

Analytic exact velocity magnitude bound .149230 m/s, acceleration
.574388 m/s², supremum of jerk inside swing 7.461522 m/s³,
integrated squared jerk 8.907889 m²/s⁵. Endpoint jets y,v,a
are mathematically exact; jerk steps across the static boundaries
(C2 not C3), disclosed. Candidate rises monotonically from .818675426
to .882347077 m, maximum difference from prior Y −41.5664 mm;
therefore knee articulation necessarily changes even though no foot
or other root attribute changes. Both knees remain inside rated ROM,
but the R swing peak increases by 12.7004° and L support starts in
the inherited deep flexion. No clinical angular-rate acceptance is
inferred. The combined 481-sample root peaks are again the unchanged
old first step peaks .264262 m/s, .579272 m/s², 32.791577 m/s³,
including that earlier path's acceleration discontinuities. Combined
knee peak jerk L 64341.322 / R 73541.179°/s³ (unchanged old maxima).

### Strict weighted 481-sample result

Exact same verified GNM source hash
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
exact current b337 exporter localized knee proxy, actual body.bin hash
`18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`,
same native registration coefficient. Full weighted 37,105-vertex
skin old 241 and new 241 evaluated; shared endpoint included once in
the combined clock.

- All-time reach lower margin .495720233 m, L cap minimum
  margin .001482448 m and R endpoint chord minimum .001000000 m.
  Both fixed zero branches geometrically nonsingular throughout;
  per-sample rated ROM 241/241 for each leg, old 241 all hold.
- All 64-joint parent-link length max residual 1.6653e-16 m;
  ankle reconstruction max 2.8610e-16 m; actual whole skin floor
  +1.863 nm and both sole minimum floors +1.967 nm in stance.
- Actual root midpoint XZ, source clocks and foot sites remain as
  before; combined material patch intervals unchanged:
  L0 ticks0–113, L.25 ticks210–480, R0 ticks0–240, R.25 ticks336–480.
  Combined stance anchor max errors L24.594 / L28.514 /
  R24.659 / R57.344 nm, corresponding slip 3.576 / 3.576 /
  3.576 / 0 µm/s. Full actual corridor max L.245860 / R.247439 m
  below .30 m. Combined target ankle jerk ratios L1.00000000000244 /
  R1.00000000000537 (original 1.15 relative gate; no weakening).
- At shared t=2.0 actual all joint positions and rotations,
  corrective weights and full mesh bytes exact. Discrete secant
  root speed before/after 0 / .085016 mm/s; second differences
  before/at/after 0 / .010202 / .059933 m/s², not instantaneous
  jets. Closing landing neighboring quick second differences
  .059933 / .010202 / 0 m/s². Final hold all 145 samples identical
  joint/corrective inputs; first and last full mesh byte identical.
- All old scoped numerical gates pass. Finite contact gate fails:
  no nonzero-area exact coplanar minimum faces, geometric band
  upper sums only .6555 mm² L and .6265 mm² R. Toe ROM missing,
  neutral foot orientation and neutral upper body unchanged.


## Residual failures (worst first)

1. **Lateral transfer and finite physical support are still unproved.**
   On closing left-only reference 95/95 samples the full exterior-skin
   area centre is outside the optimistic 4-mm geometric hull,
   distance 153.953–155.481 mm, ML signed projected margin
   −149.851 to −149.590 mm. X-like proxy exterior 153.985–156.228 mm,
   ML margin −150.034 to −149.407 mm. Ideal inferred U-like exterior
   149.367–157.374 mm (previous upper extent 637.280 mm) improved
   sagittally, but ML still −150.620 to −148.612 mm. ML centre
   velocity −.885 to +1.055 mm/s. These are kinematic surface
   quantities, not true mass CoM/XCoM/COP, force or loaded BoS,
   and cannot certify falling or human dynamic stability.
2. **Initial deep supporting knee and vertical travel remain.**
   L starts 44.824° because of the locked previous staggered stop;
   right swing flexion reaches 37.319°. New Y smoothes the height
   transition without changing its 63.672 mm endpoint rise. Actual
   biological forces and matching measured motion are absent; normal
   steady-walk mass-centre excursions are not model pelvis targets.
   Retained first-step route acceleration jumps and all missing
   upper-body, lateral pelvis and heel-toe roll remain.
3. **No natural-looking stop or whole walk is accepted.** Large
   acceleration/jerk defect isolated and resolved in this Y-only
   numerical comparison; angular derivatives still unvalidated
   against speed-matched human data, no rendered motion or cloth
   accepted. Do not equate easier foot constraints with genuine
   moving human support.

**Decision: retain this single Y-only candidate as bounded research.**
No old thresholds changed; do not integrate into actor. Natural gait,
full stop and finite physical support remain HOLD.

No raw source/body data, photographs or derived meshes published.
Source-only branch; main untouched. Reproduce with the already
authorized fixed 004 BVH, exact GNM source weights and official
pack from 339e69c, using the existing installed dependencies:

```sh
python -B -m pytest -q -p no:cacheprovider tests/test_closing_height_only.py
python -B tests/diagnose_closing_height_only.py /path/Walk_Random_Take_004.bvh /path/verified-pack /path/gnm_body.npz
```

Four synthetic unit guards passed in memory. Formal CI not run.
Timings: single exact in-memory export 34.15 s, model load 16.71 s, full 481 actual diagnostic 157.53 s under concurrent shared CPU load; not a timing comparison.
