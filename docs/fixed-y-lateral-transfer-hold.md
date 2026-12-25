# One fixed-Y bilateral lateral transfer probe — HOLD

2026-12-25. Independent authored two-step research, following
[5d2c072 fixed-Y closing improvement](authored-closing-height-only-hold.md).
The previous model had no meaningful mediolateral body transfer. Only
modeled bilateral hip-midpoint X changes in this single candidate; the
old Z centerline, prior Y (including the improved endpoint polynomial),
all 481 timestamps, surface anchor coordinates, foot orientation,
support labels, and source-registered GNM shape are untouched. No
recovery of captured motion, no force/COP/clinical interpretation.

## Primary human evidence and the chosen geometric scale

- Honeine, Schieppati, Crisafulli and Do 2016,
  *The Neuro-Mechanical Processes That Underlie Goal-Directed
  Medio-Lateral APA during Gait Initiation*,
  [DOI 10.3389/fnhum.2016.00445](https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2016.00445/full).
  14 healthy adults, paired force platforms, 23 markers sampled at
  140 Hz, force 560 Hz and EMG 1000 Hz, and initial 15, 30 and 45 cm
  stance widths. Actual published [Fig. 3](https://www.frontiersin.org/files/Articles/213970/xml-images/fnhum-10-00445-g0003.webp)
  and [Fig. 4](https://www.frontiersin.org/files/Articles/213970/xml-images/fnhum-10-00445-g0004.webp)
  inspected visually. The medium (30 cm) condition's representative
  participant shows roughly 0.08 m mass-centre excursion toward
  stance, and the mean medium group CoP-to-CoM separation at peak
  mass-centre shift during step execution is about 0.087 m (approximate
  graphical read, not digitized raw measurements). CoP first shifts
  toward the stepping foot, mass centre toward supporting side
  before heel-off; then load moves to support, lateral centre
  motion peaks near mid-stance and reverses in preparation for next
  support. Medium first-step execution .629±.06 s, forward velocity
  at contact .80±.14 m/s; not our authored slow stopping task.
  Knee flexion and hip abductors contribute to the whole process;
  **a root translation alone is not equivalent to those forces**.
- Rankin, Buffo and Dean, *A neuromechanical strategy for mediolateral
  foot placement in walking humans*, 2014,
  [DOI 10.1152/jn.00138.2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4064420/).
  Measured stance foot to sacrum displacement and swing gluteus
  medius activation; interventions on swing placement of tens of
  mm support a causal relationship between stance mechanics and
  next foot placement. Sacrum timing approximates lateral COM,
  but does not capture full-body mass/arm motions. Feet and pelvis
  are co-dependent; preserving prescribed anchors while attempting
  one pelvis shift is only an isolating experiment.
- Tesio et al. 2010 ([DOI 10.1016/j.jbiomech.2009.10.049](https://pubmed.ncbi.nlm.nih.gov/19959172/))
  and 2011 ([PMID 21075377](https://pubmed.ncbi.nlm.nih.gov/21075377/)):
  18 healthy adults, speed .30–1.40 m/s, actual ground forces
  integrated to obtain a 3D bow-tie mass-centre path. Its axes
  are of several-centimetre scale rather than zero; lateral
  excursion changes with walking speed. Not a universal amplitude
  or a root trajectory to copy.
- Lin, Gfoehler & Pandy 2014
  ([DOI 10.1016/j.jbiomech.2014.02.002](https://pubmed.ncbi.nlm.nih.gov/24582352/)):
  over three speeds and 23 adults, hip adduction and pelvic list
  notably contribute to mediolateral CoM path. Wu et al. 2019
  ([DOI 10.1038/s41598-019-54271-2](https://www.nature.com/articles/s41598-019-54271-2.pdf))
  measured longer double-support and shallower force transfer at
  very slow walking; their measured knee/hip/ankle curves viewed
  in the prior Y-only audit remain relevant. Ryckewaert et al.
  2014 ([PMID 24930945](https://pubmed.ncbi.nlm.nih.gov/24930945/))
  actual planned-stop platform measurement also implicates a
  lateral CoP transfer; not a mandate for a static CoM hull.

The old surface-area proxy was outside even the optimistic 4-mm
geometry hull in *all* right-only (96 samples) and left-only (95)
samples, directional ML margin around −149 to −150 mm. This
is the model's mass-free proxy only, not a measured human centre
or proof of falling. Primary measurements support lateral timing
and coupling, and give an order of magnitude. The single **ours**
conservative 50 mm modeled pelvis-centre shift toward each
stance side is less than the representative 80 mm mass-centre
excursion in 30-cm initiation; it is **not** an inferred optimal
or clinical amplitude. No amplitude is changed after seeing
the actual model. The actual mapped anchor, ankle and hip widths
are distinguished below because material reference sites and
study heel/platform widths are not the same anatomy.

## Fixed clock, two zero-jet lobes, no phantom movement in holds

Use one complete X(t) design over 481 ticks (120 Hz, 4.0 s), with
the former scalar quintic q(s)=10s³−15s⁴+6s⁵ between fixed phase knots.
First lobe toward right stance (negative X):
zero before 0.25 s, from 0.25 to 1.35 rise to −50 mm,
return to zero by 1.75 s. Root was already advancing during this
preparation; original left-foot lift .95 s, stance right.
Second lobe toward left stance (positive X): from 2.0 to 2.4
rise to +50 mm, return to zero at 2.8 s. Old right-foot closing
liftoff at 2.0 leaves no time for a positive pre-shift without
violating the former explicitly stationary hold 1.75–2.0.
This is acknowledged, not patched by pretending a hold contains
movement. Old rest t=0–.25, t=1.75–2.0 and t=2.8–4.0 exactly
unchanged in X/Y/Z. Zero analytic first and second X derivatives
at lobe endpoints and peaks, no arbitrary frame adjustment.
Prior Y and Z curves remain untouched, including the first
step's known acceleration discontinuities. Quintic lobes have
a defined derivative boundary jerk jump; no claim of C3.

## Actual geometry and no-go test

For fixed Y,Z and fixed original ankle A_s, hip offset H_s,
compute squared hinge endpoint distance
\[
d_s^2=(X+H_{sx}-A_{sx})^2+
      (Y+H_{sy}-A_{sy})^2+(Z+H_{sz}-A_{sz})^2.
\]
The lower rated hinge-distance bound is inactive at all checked
samples (if it would split the interval the helper refuses
the proof). The maximum distance gives exact admissible scalar
lateral interval around (A_sx−H_sx) with radius
sqrt(Dmax_s²−fixed YZ squared distance). Intersect left/right;
a proposed X outside this cannot be fixed by different local
hip twists. Necessary reach diagnostic never modifies X or Y to
force a pass. Actual exact existing solver also checks the rated
hip/ankle ROM and prespecified fixed0 twist branch at each sample.

Actual verified neutral GNM body registered as before. Source weights
SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
same exact b337 exporter and body.bin
`18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`.
Actual bilateral hip X width 188.052 mm; initial material-site X
separation 320.528 mm and initial modeled ankle-centre X separation
339.627 mm. Those numbers are not the measured human initial heel
stance width, and reveal the model's wide fixed foot geometry.

| Sample scope | Left | Right | Both |
|---|---:|---:|---:|
| Fixed-Y lateral hinge reach | 434/481 | 481/481 | 434/481 |
| Actual rated ROM plus existing fixed0 branch | 434/481 | 481/481 | 434/481 |
| Explicit reach rejection | 47 | 0 | 47 |
| Additional full-grid rated ROM or fixed0 rejection | 0 | 0 | 0 |

The left (contralateral) leg cannot reach on ticks **81–127**, i.e.
0.675–1.058333 s (33 still double reference, 14 right single
reference). This conclusion is independently reproduced by exact
actual solver; not a finite-grid twist problem. Max imposed
lateral position outside the shared left limit 25.0883 mm, actual
two-link maximum distance excess 3.22521 mm. If Y were allowed to
change, maximum necessary downward change at those failed samples
would be 3.36208 mm just for geometric reach. **No such lowering or
lateral clipping is applied.** The nearest shared X interval width
is 31.25742 mm; min negative capacity during right-only reference
13.82270 mm, min positive during left-only reference 9.09430 mm,
varying along the fixed poses. The maximal planned signed shifts
themselves are within the simultaneous geometry envelope:

| Peak tick | Candidate X | Exact shared X interval |
|---|---:|---:|
| 162 (1.35 s right support) | −50 mm | [−160.961, +9.261] mm |
| 288 (2.40 s left support) | +50 mm | [−163.974, +201.049] mm |

The **transition to first lateral loading**, not the peak position,
fails with the existing bilateral extended height. All 95 new left
single-support ticks reach; only 82/96 first right single-support,
257/290 double-support ticks reach. The entire candidate cannot be
connected. No claim of continuous all-time reach from sample checks.

Root candidate finite-difference peaks (entire attempted 481
root positions, **not** a feasible full-body motion):
speed 0.268579 m/s, acceleration 1.882134 m/s², jerk 48.655803 m/s³;
X alone 0.234104 m/s, 1.801554 m/s², 38.391113 m/s³. Compare
preserved sagittal/vertical Y-only path's combined .264262 m/s,
.579272 m/s², 32.791577 m/s³. The analytic X C2 support does
not itself prove natural velocity or acceleration.


Only truly both-rated contiguous partial pose fragments may be
weighted using official GNM. Each computed fragment checks actual
feet/skin and immutable original material stations, without
derivative interpolation across missing ticks. No absent pose or
unsolved skin returned. Explicit original static holds checked for
preserved world root/pose and full endpoint mesh identity.

Actual full 37,105-vertex weighted skin was computed only for valid
both-rated ticks **0–80 (81)** and **128–480 (353)**, total 434.
There are no invalid pose or mesh samples at 81–127, and neither
slip nor jerk differences cross this gap.

- Max actual all-64-joint link length residual 1.6653e−16 m;
  ankle reconstruction max 2.3917e−16 m; whole skin minimum
  plane +1.863 nm.
- Both stance sole minimums/lowest material points +1.967 nm.
  This is not anatomical heel load or measured pressure.
  Max anchor residual 57.344 nm, horizontal slip 3.576 µm/s
  (right final fragment zero), actual corridor L .245860 m,
  R .247439 m below .30 m. Every computed fixed-point stance
  fragment passes the original unchanged floor, slip, anchor
  checks; geometric-band downward area upper sum ~.6555 mm² L /
  .6265 mm² R, exact coplanar finite patch zero in every tested
  stance fragment.
- Fragment 0–80 ankle goals stationary; both numerical jerk gates
  pass. Fragment 128–480 moving ankle peak relative jerk
  L 1.00000000001471 / R .99999999999665, old 1.15 limit;
  no full-sequence derivative rating. Local angular dynamics in
  valid fragments include L knee jerk peak 434407.272°/s³
  (versus Y-only full old 64341.322), R 56106.168°/s³.
  Absolute angular motion remains problematic, despite fixed
  points passing.
- Holds 0–30, 210–240, 336–480 all keep previous root bytes;
  all actual joint/corrective inputs identical within each
  hold and first/last full-skin bytes exact. Candidate achieves
  stationary endpoints of all independently valid held intervals.
  This does not bridge the missing movement.

| Valid single-support fragment | Old surface ML margin (all corresponding supports) | New surface ML margin on rated ticks only | New unsigned hull exterior |
|---|---:|---:|---:|
| Left closing, all95 | −149.851 to −149.590 mm | −149.707 to −110.061 mm | 115.744–154.936 mm, 95/95 exterior |
| Right first, valid82 of96 | −149.230 to −149.019 mm | −149.016 to −109.493 mm | 124.317–197.931 mm, 82/82 exterior |

These are surface-centre mass-free geometric margins, not
XCoM or COP. Closing support improvement on all95 sampled
ticks at best is real for that *proxy*, but still outside even
optimistic 4-mm geometrical hull, and worst unchanged. For right,
14 failed support samples are excluded, so its aggregates are
not an equal-window comparative pass. No force or actual support
is inferred. No derivatives of mass proxy across missing motion.


## Remaining faults

1. **Geometric failure of one 50 mm X-only transfer** on 47
   contiguous samples. The first preparation-to-lift transition
   needs increased contralateral reach with old height or changed
   other physical degrees of freedom. The exact peak shifts
   individually reaching is not a solution. No arbitrary change
   in Y, toe angle, support, anchor or timing was made. No complete
   481-tick actual pose/ROM/floor/jerk admission possible.
2. **No measured lateral force/COM support despite proxy improvement.**
   All valid left/right single-support centre projections remained
   outside even the optimistic 4-mm hull; exact finite coplanar
   support zero; a loaded BoS is unknown. Primary experiments
   identify anticipatory movement before lifting, while the
   prescribed closing clock would require moving in a declared
   static hold to pre-load before t=2.0. Such motion is explicitly
   not fabricated here.
3. **Jerky local knees, wide reference placement, incomplete
   body motion.** The altered lateral root increases L knee
   derivative peaks even inside valid blocks. Natural hip/pelvis
   obliquity, hip abduction, compliant sole/toes, actual mass and
   arms, force and cloth still absent. No aesthetics/whole gait
   claim and no drive to fit results by testing more amplitudes.


Decision: HOLD for full trajectory and natural movement. No change
to main or prior Y improvement; raw assets and derived geometry
not published.

## Reproduction

Existing unchanged authorized rest-only 004 and GNM official source
weights/pack from 5d2c072, no new download/package/cost:

```sh
python -B -m pytest -q -p no:cacheprovider tests/test_lateral_transfer_probe.py
python -B tests/diagnose_lateral_transfer_probe.py /path/Walk_Random_Take_004.bvh /path/verified-pack /path/gnm_body.npz
```

Four synthetic unit checks passed in memory. First harness import
failed before actual evaluation due omitted unused prior module
functions in the compact read-only source loader; resolved by
including exact unchanged prerequisite definitions. No model or
candidate change. Final timings: final exact export 3.23 s; official model load 4.92 s; actual 481 solver + 434 weighted skins 47.70 s, one-thread shared CPU.
