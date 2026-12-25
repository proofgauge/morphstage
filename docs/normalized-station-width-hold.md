# One normalized walking-width probe; stationary width is different — HOLD

2026-12-25. This source-only study follows
[a046449 fixed-Y lateral failure](fixed-y-lateral-transfer-hold.md)
and preserves the successful Y-only root geometry from 5d2c072. It
examines one predeclared change in bilateral world-foot material
station X separation. The official source morphology, actual
neutral material support point IDs, root X=0/Y/Z, foot-goal Y/Z,
feet/toes orientation, timing, phase labels and all previous
acceptance limits stay unchanged. Previous ±50 mm lateral path is
a **mathematical diagnostic** about width capacity only, not used
to generate this candidate's actual weighted poses.

## Primary studies, differing width definitions and model size

- Donelan, Kram and Kuo, *Mechanical and metabolic determinants of
  the preferred step width in human walking*, 2001,
  [DOI 10.1098/rspb.2001.1761](https://pubmed.ncbi.nlm.nih.gov/11571044/),
  [authors' university-hosted full paper](https://stripe.colorado.edu/~kram/DKKwidthPRSL2001.pdf).
  Ten adults at fixed 1.25 m/s, enforced widths 0–.45L, with L
  standing height to greater trochanter. Individual freely chosen
  step width measured between foot midlines was .13±.03L, widest
  foot width .11±.01L, metabolic minimum .12±.05L. Broadening
  from .15 to .45L increased their measured mechanical/metabolic
  cost, and very narrow conditions also incurred lateral swing
  clearance costs. No values are clinical limits or copied pose
  requirements. Fig. 1/2 descriptions and the paper methods/results
  reviewed; image screenshot blocked. Actual model does not have
  a labeled greater trochanter surface landmark.
- Wu et al. 2019, *Mechanics of very slow human walking*,
  [DOI 10.1038/s41598-019-54271-2](https://www.nature.com/articles/s41598-019-54271-2.pdf).
  Eight valid adults, 0.1,0.3,0.5,0.6 m/s plus self-selected,
  normalized by leg length .908±.041 m. Step-width fit's
  dimensionless offset .132, slope .068±.069, p=.0527
  (no significant speed trend in their tested range); unlike
  step length and phase timing. Fig. 4 actual image reviewed
  in earlier Y-only audit. Their data are not a specific stop
  width or our particular anatomy; no extra source downloaded.
- Cho, Park and Kwon 2004,
  [DOI 10.1016/j.clinbiomech.2003.10.003](https://pubmed.ncbi.nlm.nih.gov/14967577/).
  98 healthy Korean adults, barefoot at comfortable walking speed,
  optoelectric kinematics and force plates. With similar reported
  pelvis width between groups, normalized gait still differed:
  women had narrower step width and different hip orientation.
  Actual width is therefore not a fixed ratio of anatomical hip
  spacing alone.
- McIlroy and Maki 1997,
  [DOI 10.1016/S0268-0033(96)00040-X](https://pubmed.ncbi.nlm.nih.gov/11415674/):
  262 subjects 19–97 y, free quiet-standing footprint tracings;
  heel-centre spacing mean 0.17 m, 14° between long foot axes,
  widespread individual variation. Different measurement and
  behavior from walking foot-midline width. A separate force-
  platform study *Feet distance and static postural balance*
  ([PMID 25226972](https://pubmed.ncbi.nlm.nih.gov/25226972/))
  found natural standing distance 16.5±3.8 cm under its protocol.
  **Neither static average is the candidate walking width.**
- Honeine et al. 2016, actual 15,30,45 cm stance-width initiation
  experiments, [DOI 10.3389/fnhum.2016.00445](https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2016.00445/full).
  Prior lateral audit directly inspected actual Fig. 3/4:
  greater starting width demands greater lateral CoP/CoM
  separation and hip-muscle/knee coordination. Real step
  initiation contacts/forces and anatomy cannot be deduced from
  an arbitrary sole vertex, or by imposing a static foot width.

Our only proposed parameter is width **W = .13 × model-specific
registered neutral hip joint centre height above mean foot minimum**.
This is a body-size proxy for Donelan's greater-trochanter height,
not an exact anthropometric marker. The registered mean two-link chain
length and body height are reported independently for normalization.
A foot's geometric world-X envelope midpoint at neutral (with original
foot yaw) is a fixed size-dependent midline proxy; posterior-bin
center is measured separately as a heel-region proxy, and actual
ankle and lowest-material site widths separately. Preserve each
material point and all source geometry; shift both X station arrays
equally and oppositely, keeping the old mean lateral position unchanged.
Constant width across authored stop and walk deliberately tests one
variable, not a claim that the same width is suitable for both
quiet stance and walking. A dynamic midpoint axis/heel landmark
system or person-adjustable stance design remains future work.

## Actual shape and exact admissible width interval

For every old fixed-clock Y/Z and root X, the left/right ankle
target X moves affinely by ±(W−W_original)/2. In the existing rated
knee hinge distance interval, the Y/Z contribution is fixed and
the lateral term has the form
\[
d_s^2=(X + H_{sx}-A_{sx}^{old}-\sigma_s(W-W_{old})/2)^2+
      (Y+H_{sy}-A_{sy})^2+(Z+H_{sz}-A_{sz})^2.
\]
Here sigma left +1, right −1. Solve both exact scalar interval
limits for W; refuse any sample where the lower reach bound would
give a disconnected set. These are the real model's geometric
necessary bounds, not continuous-time or other joint ROM,
collision, or load envelopes. Intersect across 481 ticks; also
evaluate the *old failed* lateral X path as a separate sampled
interval only. Apply no lateral path to the actual width candidate
and do not select an alternative width from the intervals.

Actual registered official GNM measurements, fixed source
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
exact b337 exporter with localized knee corrective and ocular defaults,
actual body.bin
`18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`.
No new morphology or asset. Native hip-center height above mean
sole minimum .872068514 m; mean actual two-link length .800396284 m,
skin extent height 1.707461834 m. Hip X-joint spacing .188051790 m
(.21564 hip-height). Foot transverse widths .09268345/.09414172 m,
projected X widths .10330163/.10315773 m, longitudinal lengths
.25248409/.25195850 m; X projected widths include actual source
orientation rather than assuming straight anatomical footprint.

| Distinct bilateral X measure | Original | Original / model hip-height | Original / hip joint width | One candidate |
|---|---:|---:|---:|---:|
| Geometric foot mid-envelope | 373.098 mm | .427831 | 1.9840 | 113.369 mm |
| Posterior-bin geometric heel proxy | 342.124 mm | .392313 | — | 82.395 mm |
| Native ankle centers | 339.627 mm | .389450 | 1.8060 | 79.898 mm |
| Actual lowest sole material sites | 320.528 mm | .367549 | 1.7045 | 60.799 mm |
| Model hip-joint widths | 188.052 mm | .215639 | 1 | unchanged |

Original mid-envelope width / mean chain length .46614, material
reference width / chain .40046. These are visually/biomechanically
much broader than the published foot-midline .13L mean, although
the model and study measurement proxies differ. The model's original
material reference width must not be called actual anatomical
step width. The selected width = .13×.872068514 = **.113368907 m**;
left anchor shifts −.129864379 m and right +.129864379 m, at every
original corresponding station; root and longitudinal path unchanged.
For neutral flat feet, horizontal X-separation gap reduces from
269.868 mm to +10.139 mm. Conservative strict X-envelopes-disjoint
mid-envelope width must exceed .103229679 m. Candidate is above that
foot-only neutral bound, which does not protect thighs/shanks.

| Fixed-clock simultaneous necessary width interval | All-sample range |
|---|---:|
| Existing X=0 root, fixed Y/Z | [51.562,391.235] mm |
| Earlier attempted ±50-mm X transfer, fixed Y/Z | [151.183,322.921] mm |

The former interval is limited by tick 210, with initial/final
static interval [41.838,401.456] mm. Intersecting with foot-only
strict projected neutral clearance gives width >103.230 mm and
≤391.235 mm at X=0; this is not a leg-skin or ROM certificate.
For the ±50-mm diagnostic, max lower endpoint comes from tick163
and min upper endpoint tick118. Old width .373098 misses upper
bound in preparation-to-lift phase, 434/481 both reachable
(the previously found 47 left failures). **The one new width
.113369 also misses this separate lateral interval, through the
opposite leg**: all L but only 416/481 R reachable, ticks118–182
(65). These are mathematical necessary checks without solving any
new lateral pose or selecting another width. The nonempty middle
interval is evidence that width changes contribute to the old
lateral failure, but in isolation neither endpoint choice of
width solves the whole transfer. The selected actual width-only
candidate at X=0 lies inside the original root's range for all 481
samples; no change of Y or Z is needed for that geometric check.


## Actual full weighted pose/leg geometry

**Actual X=0 width-only candidate, 481 weighted full meshes**:
all 481/481 bilateral rated hinge/hip/ankle fixed0 branch and
other rated neutral ROM pass. No clips or retiming. All 64 joint
parent-link length drift max 1.6653e−16 m; ankle reconstruction max
2.1104e−16 m; whole skin lowest +1.863 nm; stance lowest sole
material point and foot surface +1.967 nm. No real heel load
claimed. Existing fixed patch anchor error max 56.859 nm,
all four stance intervals horizontal slip **0 reported** at actual
sampling precision; previous anchor/point/floor/slip gates intact
for the newly prescribed constant sites. Actual bare-foot route
corridor max L .135647/R .136538 m (<.30 m); ankle jerk relative
L1.00000000000619/R1.00000000000490 (limit1.15). Same original
root Y/Z and timing. Full local angle diagnostics: knee jerk
L48223.948 / R50199.469°/s³ (earlier Y-only width at X=0:
64341.322/73541.179); no clinical movement threshold.

| Actual frozen stationary tick | Old knee L/R | One candidate knee L/R |
|---|---:|---:|
| 0, initial parallel | 5.553 / 6.567° | 8.848 / 9.590° |
| 240, intermediate staggered hold | 44.824 / 4.115° | 45.515 / 7.946° |
| 480, final parallel | 5.553 / 6.567° | 8.848 / 9.590° |

No independent quiet-standing width selected or claimed by using
the same walking-width constant. Foot-only geometry is not
sufficient: actual foot X envelopes have positive gap
14.0576–14.0757 mm on every sample, yet **actual leg-category exterior skin X envelopes overlap** −17.4924 to −15.0792 mm
on every sample (3,141 category vertices per side). Overlap of
scalar intervals does not prove intersection. Therefore use
earlier exact strict triangle crossing helper for 3 stationary
poses and worst projected interval sample (4 distinct ticks).

| Tick (original / candidate) | Original strict cross-leg pairs | New strict cross-leg pairs | New leg-associated pairs | Additional all-skin pairs |
|---|---:|---:|---:|---:|
| 0 | 0 | 132 | 168 | 185 |
| 31, worst projected gap | 0 | 132 | 168 | 185 |
| 240 | 0 | 28 | 71 | 82 |
| 480 | 0 | 132 | 168 | 185 |

Original full skin has 234 strict pairs in all these selected
poses, candidate 419/419/316/419. Do not count already-existing
unrelated pairs as new candidate defects. New cross-leg and
leg-associated pairs are directly measured actual nonadjacent
skin triangle crossings, not just an AABB overlap. The strict
test excludes grazing/coplanar contact/shared topology, and these
are selected sampled poses, not an all-time whole-body contact
certificate. **Even the candidate standing design is not
collision-free.** It is rejected although the ankle and ROM
gates succeed.

Old no-lateral wide stance proxy versus this width-only, no-lateral
candidate at the same support times:
- First right-only 96: ML projection margin previously about
  −149.230…−149.019 mm, now **−19.904…−19.343 mm**.
  Geometric 4-mm hull exterior unsigned distance 27.471–116.854 mm,
  all 96 exterior.
- Closing left-only 95: previously −149.851…−149.590 mm, now
  **−19.803…−19.203 mm**. Exterior unsigned distance
  23.869–25.992 mm, all 95 exterior.
Large model proxy improvement from foot placement alone, but
no true mass-centre or loaded support. This case does not
calculate a real XCoM and must not be called stable walking.
Actual geometric band upper sums .6555/.6265 mm², exact finite
floor-coplanar area zero for all checked stance samples.


## Residual faults

1. **Strict whole-leg crossings make the candidate invalid even
   for quiet standing.** Model's unloaded feet are separated,
   yet narrowed whole-body stance has new actual thigh/leg-skin
   crosses. A foot-only gate or only bones/ankles/ROM would
   misleadingly pass. No clipping, slimming, pushing legs apart,
   or selection of another width done.
2. **One narrow width cannot explain both body-support transitions.**
   Prior ±50 mm root transfer mathematically permits only a
   mid-envelope width interval [151.183,322.921] mm under
   fixed Y/Z. Original wide width misses one side, this narrow
   choice misses the other. That interval not tested with any
   alternate actual geometry; no measured force or true COM
   constraint proven. Existing static stance and walking width
   may need distinct foot placement states; not fabricated here.
3. **Naturalness and physical contact unresolved.** Reduced
   lateral mass-free proxy deficit is meaningful but all samples
   remain exterior; zero actual finite sole contact area; no
   pelvis roll, actual mass/force, ankle/toe roll, natural arm
   movement, or continuous strict body collision validation.
   Model-specific geometry or support requirements, rather than
   unprincipled Y or width tuning, must guide any next study.


**Decision:** source-only research HOLD, preserve prior Y-only
candidate. No source raw/derived asset, photo, downloaded code
or new dependency published. Main unchanged. The exact earlier
user-repository strict triangle source helper is reused by its known
blob; it was read-only and unchanged, no collision solver edited.

## Reproduce

Using existing fixed authorized 004 rest geometry, licensed GNM
exact weight/pack (same 5d2c072):

```sh
python -B -m pytest -q -p no:cacheprovider tests/test_station_width_probe.py
python -B tests/diagnose_station_width_probe.py /path/Walk_Random_Take_004.bvh /path/verified-pack /path/gnm_body.npz
```

Four data-free guards executed and passed in memory; formal CI not
run. Actual source helper `tools/arm_source_contact.py` exact prior
repository blob `b4ddae3aef72eeee893418e7b8fc27c713628ca0` restored
unchanged in this separate research branch. Timings: exact export 12.19 s, model load 7.31 s, actual all 481 mesh/geometry and 8 strict selected body checks 154.16 s on existing one-thread CPU; shared load varied.
