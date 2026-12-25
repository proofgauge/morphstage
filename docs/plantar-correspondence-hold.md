# Plantar region correspondence on one existing actual stance: HOLD

Date: 2026-12-25. Research parent
`93e9df10fb7ab3fa1c8664a6dddc58a855e83ea2`. This reproduces
the **old uncorrected** 004 actual 3169–3224 window, not the
discarded chord pitch candidate. No more pitch correction,
no source-motion retiming, no new material contact flags,
no invented heel/midfoot deformation, no morphology or
foot-size modification, no production change. This is a
diagnostic only.

## Real plantar anatomy and movement sources

Read 2026-12-25; original primary sources referenced, no
external model/image/observation copied into GitHub.

- Nester et al. (2014),
  [DOI 10.1186/s13047-014-0051-8](https://doi.org/10.1186/s13047-014-0051-8),
  [publisher full text](https://link.springer.com/article/10.1186/s13047-014-0051-8).
  Five-segment human foot kinematics in 100 pain-free participants
  walking barefoot: calcaneus-tibia, midfoot-calcaneus,
  medial/lateral forefoot-midfoot and hallux-medial forefoot
  moved in different directions and degrees throughout gait.
  The lateral forefoot relative to midfoot dorsiflexes earlier
  (0–10% gait) than medial; lateral forefoot-midfoot and calcaneus
  invert later in stance; hallux dorsiflexion reaches about 40°
  before toe-off. The authors explicitly warn against rigid
  lumping or universal averages. The article figure/table
  descriptions were read; the direct figure image was unavailable.
  These measured joints are absent from the simplistic source
  foot skeleton, not permission to manufacture missing rotations.
- Leyh & Feipel, *Impact of Sex and Velocity on Plantar Pressure
  Distribution during Gait* (170 participants, 2022),
  [DOI 10.3390/jfmk7040106](https://doi.org/10.3390/jfmk7040106),
  [publisher](https://www.mdpi.com/2411-5142/7/4/106).
  Directly viewed original Fig.1(a–c) footprint/pressure plot.
  The lateral heel, lateral midfoot and lateral forefoot
  pressure peak times displayed near .23, .29 and .52 s,
  respectively (across the measured sample/conditions),
  and medial forefoot about .58 s. Midfoot loads vary with
  speed and arch shape; none of those aggregate times can
  be imported as this actor's contact transitions. The
  medial and lateral foot zones were physically measured.
- Takata et al. (2021),
  [DOI 10.1016/j.dib.2021.106990](https://doi.org/10.1016/j.dib.2021.106990),
  actual barefoot walkway pressure distribution in ten
  anatomical regions (heel medial/lateral, midfoot, five
  metatarsals, hallux, lateral toes). Previously viewed
  anatomical Fig. 1. Our five bins are coarse geometric
  proxies, not their ten plantar-pressure sensor zones.
- Mei et al. (2020), *Foot shape and plantar pressure relationships
  in shod and barefoot populations*, [DOI 10.1007/s10237-019-01255-w](https://doi.org/10.1007/s10237-019-01255-w),
  [NLM 31705337](https://pubmed.ncbi.nlm.nih.gov/31705337/).
  Barefoot/shod morphology-pressure associations differ;
  plantar area/pressure cannot be inferred solely from
  a foot outline or two estimated markers.
- Cleland et al. (2023),
  [DOI 10.1098/rsif.2023.0052](https://doi.org/10.1098/rsif.2023.0052),
  [NLM](https://pubmed.ncbi.nlm.nih.gov/37376872/).
  High-resolution in-shoe pressure traces across tasks
  demonstrated that measured centre of pressure may lie
  outside actual loaded contact regions. A minimum mesh
  point or area-weighted proxy is neither load nor CoP.
  This protocol differs from barefoot trials and is evidence
  for preserving the distinction, not numerical calibration.

The previously examined Ren 2010 and Hansen 2004 rollover
studies and prior plantar-area analyses are retained.
The actual HOLD004 capture provides a kinematic skeleton
with estimated sole markers, not pressure plates or raw
plantar surface/segment motion. Footwear and whether the
performer is barefoot cannot be established from this
BVH alone; do not describe BVH marker information as
measured barefoot pressure data. Anatomical barefoot
comparison in this diagnostic comes from independent
primary human research.

## Source to target correspondence

Authorized prior source 004 pinned SHA256
`b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`,
previously source-only chosen 3169–3224, 56 ticks at
.008333s. Retain geometry route placement (root horizontal
arc 0.37942268875987434m original, 0.37942268875987430m
placed), all source times, uncorrected whole-foot/leaf
mapping, same world anchor events 3198→3199 and
3223→3224, same existing IK/ROM and current exact
verified runtime skin. Source estimated right heel-only
3169–3174, both estimated markers 3175–3182, toe-only
3183–3224. Left marker votes are all zero in every frame:
**support unknown**, not flight. Root and bone data and
all previous collision results belong to the same old
motion, not a new pose.

First compare the model-defined source neutral skeleton
(reference zero-channel pose with fixed outer root, not
an observed clinical neutral standing event) and the
actual official target raw rest surface. Source labels
show only each Foot parent, single ToeBase child,
estimated heel attached to Foot and estimated toe
attached to ToeBase, no independently observed midfoot,
metatarsal, hallux or pressure landmarks. Target official
control/skin hierarchy Foot→single leaf ToeBase, no
children below it, no explicit toe ROM and no native
deformation helper joints attached to foot or toe (88
deformation rig includes other limb helpers, not these).

Using the unchanged source geometry foot frames and
paired morphology scale, compare marker offsets relative
to ankle in those foot-frame axes against **actual
official material** posterior and distal lowest proxy
vertices in the raw target. These are different
definitions, intentionally not forced into equivalence.

| Model-defined neutral | Source estimated heel→toe | Target raw material heel→distal |
|---|---:|---:|
| Left chord length, mm | 98.192668 | 182.882950 |
| Left chord absolute elevation, deg | 22.193739 | 0.540919 |
| Right chord length, mm | 104.654564 | 175.600474 |
| Right chord elevation, deg | 18.288290 | 0.008149 |
| Right heel/toe longitudinal local offsets from ankle, mm | 50.402 / 138.554 | 15.874 / 173.869 |
| Left heel/toe longitudinal local offsets, mm | 58.720 / 137.629 | 14.744 / 178.705 |

This is a **landmark correspondence mismatch** even before
movement: the estimated markers are not matched physical
heel/toe surface points on the target. These metrics do
not say the source's anatomical foot is incorrectly short
or that its physical sole was inclined by those angles.
The two marker offsets and actual target geometry use
different definitions. The old mapper aligns segment
bases, not a measured plantar anatomical surface map.

Skin material is not rigidly assigned wholly to one foot
joint. For example right anterior (before toe-base) 214
vertices foot-weight range .790845–1, leaf toe 0–.209155;
right distal (499 vertices) foot 0–.893798, toe .106202–1.
Left anterior (218 vertices) foot .685670–1, leaf 0–.314330,
distal (494) foot 0–.855797, leaf .144203–1. Rear and midfoot
bins also contain non-foot controls near the ankle/skin
boundary. None has an independently measured midfoot or
separate medial/lateral forefoot articulation. Changing
only toe/foot pitch would not supply those independent
observational degrees of freedom.

## Exact plantar material classification

Start from the existing four-region geometry/material
partition and fixed official raw surface. For measurement
only split the middle bin along the native horizontal
ankle→toe-base axis. Transverse sign is side-aware
(left outer is left, right outer is right). The resulting
five proxies are posterior heel, lateral midfoot, medial
midfoot, anterior forefoot, distal toe. Exact barycentric
cuts on original triangles, no geometry added/deformed.
Raw material 3D area conservation error <1.56e−19 m².
The geometric cuts are not clinical arch, bone or
pressure landmarks. Keep all source-derived downward
faces that remain downward posed; regional min is taken
from the exact subdivided faces, not just their source
vertices. Thus these gap quantities can be very slightly
different from previous nearest original vertex gaps.

For each actual weighted frame:
- Compute true finite planar floor-coplanar area, and
  projected facet sum in the unchanged strict floor band
  (approximately 16µm, exact previous relative
  floor tolerance). The band is an optimistic geometric
  upper area, not a force-bearing area.
- Compute the regional lowest Y minus whole-foot lowest
  Y. For any shared vertical translation the least
  attainable maximum absolute floor error of these two
  levels is half their gap. For both levels to enter
  the old ±tol band, regional gap must be <2tol.
  This is a **necessary geometric condition**, not
  another sole translation or contact fit.
- At adjacent ticks intersect the two actual height
  bands in fixed barycentric coordinates of the same
  material subtriangle. This shared area is in
  **neutral 3D material surface metric**, not projected
  world area, not contact area/pressure, not a true
  interpolation of sub-tick motion. Also intersect all
  original ticks in each observed phase and entire
  window. No repeated material-point selection and no
  unsupported interpolation is performed.

56/56 old rated poses reproduce, actual 64-control
parent-bone length error 2.776e−16m, root unchanged.
Right material station residuals match old phases
88.407 / 76.002 / 26.608 nm; right ankle jerk ratio
1.7127192433604121 exact prior value (gate 1.15 remains
failed). Actual whole skin min floor error −7.451 nm;
right true whole-foot min floor gap −7.346 to +11.280nm;
left actual whole-foot above floor 12.054–45.493mm,
left ankle jerk ratio ~1 as before. No changed pose,
so prior actual 40/56 cross-leg intersection failure
remains; no new motion/collision repair claim.

## Actual regional mismatch

Both raw and exported runtime neutral region gap
measurements are identical. Right raw rest lowest heel;
regional gap from that lowest point in mm:
[0, 1.418085, 1.415239, 1.294185, 0.024974].
Left [0, 2.000628, 2.002436, 3.102466, 1.726539].
Actual natural standing is not diagnosed merely from
a neutral binding pose.

| Right material region, entire 56 tick interval | min-to-whole-lowest gap, mm | old floor-band projected area range, mm² | positive band ticks | could region & whole minimum simultaneously lie in old band (necessary only) |
|---|---:|---:|---:|---:|
| posterior heel | 11.208453–40.666099 | 0 | 0/56 | 0/56 |
| lateral midfoot | 6.231593–21.195788 | 0 | 0/56 | 0/56 |
| medial midfoot | 8.991936–24.733302 | 0 | 0/56 | 0/56 |
| anterior forefoot | 0–1.192247 | 0–0.485727 | 31/56 | 31/56 |
| distal toe | 0–0.386821 | 0–2.590631 | 26/56 | 26/56 |

Right regional material gap at exclusive 6 heel marker ticks:
- posterior heel 11.208453–12.802345 mm, minimax common
  vertical floor error 5.604226–6.401173 mm (over 350×
  the old approximately 16µm tolerance), 0/6 feasible
  even under any common pure vertical translation;
- lateral midfoot 6.231593–6.839564 mm, minimax
  3.115797–3.419782 mm, 0/6;
- medial midfoot 8.991936–10.031735 mm, minimax
  4.495968–5.015868 mm, 0/6;
- forefoot 0 gap, actual floor-band projected area
  0.308583–0.485727 mm², 6/6;
- distal toe 0.327141–0.386821 mm above global min,
  0/6 even under the old two-level band feasibility.

Both-marker 8 ticks: posterior minimum gap 12.857338–
13.685301 mm, lateral midfoot 6.856650–7.227457mm,
medial midfoot 10.065311–10.496933mm; all 0/8;
forefoot positive band 8/8, distal 0/8.
Exclusive toe 42 ticks: forefoot positive band 17/42
(16 have lowest original forefoot vertex), distal
positive 26/42, posterior and both midfoot bins zero.
Right source estimated marker heights relative to
declared floor over the entire window: heel +0.164932
to +24.395912mm and toe +1.483860 to +3.622989mm.
Their marker speed ranges are .003027–.177517 / .001445–
.068416 m/s. The marker ensemble claims no ground
reaction force or heel/midfoot/forefoot pressure. The
lateral-midfoot and forefoot **source** regions are
unobserved, not assigned source support or noncontact.
Left entire actual floor band area 0 for all five regions
and all 56 ticks, reflecting actual floor separation,
not measured flight classification.

### Continuity of actual *material band*, distinct from contact

Across each of 55 adjacent right tick pairs, there is
a positive *same fixed material subtriangle* band subset,
neutral 3D material area range 0.241734–1.568086 mm².
This discrete continuity witness uses anterior forefoot
and/or distal toe only; no posterior or either midfoot
material appears in any adjacent shared area. Therefore
we cannot describe it as anatomical heel→lateral-midfoot→
forefoot→toe support. The entire 56-tick phase has no
single shared material region (0 fragments, 0 area).
Exclusive heel and both-marker phases have shared
forefoot neutral material areas 0.267360 and 0.261308
mm² (7 fragments each); exclusive toe phase has zero
material fragment shared for every tick. Left all 55
adjacent pairs have zero shared floor-band material area.

True exact finite floor-coplanar area on both feet is
**zero for every actual original frame**, regardless of
positive tolerance-band projected/neutral shared areas.
Nothing asserts continuous physically loaded area from
this discrete mesh or constructs a fictitious sole to
pass. No actual in-between motion/finite force contact
verified; no inference of a pressure-CoP path. The
same-material band trajectory has a finite proxy path
between already wrong anatomical regions, which is
quite different from proving natural gait.

**Decision: HOLD.** This source supplies fewer
landmarks/segment controls than actual barefoot
anatomy, and the neutral estimated heel/toe markers
and actual target material footprints are
geometrically different before mapping. The unchanged
actual pose never brings heel/midfoot into even the
strict floor-band projection when a source heel marker
is supported. A common vertical station shift cannot
solve this without changing the allowed floor error;
an observed multi-articular foot and tissue/contact
basis would be required to define a physically grounded
new contact candidate. Repeating heel pitch is expressly
not attempted. No support deformation based on an
estimated point or a different clinical population
is introduced. Worst faults: (1) true anatomical
marker/material mismatch and missing multi-segment
observations/DOFs; (2) absent true finite plantar
contact, despite small adjacent geometric material
band overlap; (3) previous jerk/cross-leg failure,
unmeasured toe ROM and force/load. No new shape,
foot/clock/root or production integration.

## Reproduce

```sh
PYTHONPATH=/path/to/pinned/gnm/source python -B tests/diagnose_plantar_correspondence.py \
  /path/to/verified/Walk_Random_Take_004.bvh /path/to/verified/gnm-pack \
  /path/to/pinned/gnm_body.npz
pytest -q tests/test_plantar_correspondence.py
```

Official GNM revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, weights SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Current accepted pack body.bin
18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228,
body.json
03b6fcee6592ab796d7af1a799b44a0a92828e7a682d05a638fd0006eba9fb13.
Source unchanged old geometry/roll from preceding
research. One CPU BLAS/OMP thread; actual source
and full weighted pose/region/temporal diagnostic
14.611 s after pack/model setup. Four data-free
test functions pass: exact intersecting temporally
shared polygon fractions, disjoint patches refusal,
nonfinite/inverted bands, area-conserving left/right
material split. Only source code and scalar reasoning
saved; no raw or derived mesh, trajectory, imagery or
third-party data. No added costs or dependency.
