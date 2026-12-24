# Source heel/chord and shank alignment: one fixed right-foot pitch hypothesis — HOLD

## Scope and sources

This continues the prior immutable [plantar-area/region audit](hold-plantar-area-audit.md)
at cea62d94. Same authenticated local HOLD original Take004, citation and
CC BY 4.0 source/official GNM Body 4.0 provenance as that audit; original
[HOLD reference](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh)
SHA-256 `b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`;
GNM weights `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Actual same previous accepted b33712c8 exporter/loader and pack: body.bin
SHA-256 `18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`;
all recorded pack hashes matched again. Source use restricted to the
existing authorized local files, no original capture or GNM derivatives
written/published. Previous 36-sample benchmark and all failed
experiments retained. Original 2913–2948 times and dt=.008333 s, lower
body only, no normal gait/production integration.

Primary clinical and kinematic references reviewed **2026-12-25 JST**:
- Owen, Fatone & Hansen, [Prosthetics and Orthotics International 42
  (2018) 394–401](https://journals.sagepub.com/doi/10.1177/0309364617728119).
  Ten able-bodied women, 120-Hz marker capture, shoes with zero/different
  heel-sole differences. The paper defines **shank-to-vertical** separately
  from **foot-to-horizontal**, and assumes heel strike at minimum shank
  angle. Table 3 no-heel shoe mean shank angles at 0/30/50% cycle:
  −22.4/+9.9/+26.0° (reclined, progressively inclined).
  Their actual foot-angle sign is opposite to this research's
  heel→toe-positive-up convention; reported no-heel shoe angles
  −32.6/−1.7/+7.7°, respectively. Different markers, shoes and subjects
  make this context, not reference targets injected into our solver.
  **Visually inspected their actual recorded-video Figure 3
  [0%,30%,50%](https://journals.sagepub.com/cms/10.1177/0309364617728119/asset/35bc5f40-e8cc-4176-807a-f84c4c19ffc6/assets/images/large/10.1177_0309364617728119-fig3.jpg)**
  and [Figure 2 measured angle curves](https://journals.sagepub.com/cms/10.1177/0309364617728119/asset/f80c3d73-660a-44a7-b502-ed94363cab07/assets/images/large/10.1177_0309364617728119-fig2.jpg):
  barefoot lead leg at initial contact has a reclined shank and
  elevated forefoot; midstance shows nearly horizontal sole and the
  progressing shank; later shank inclines forward and support transfers
  toward the anterior foot. The different footwear changes foot
  alignment without identical changes to shank alignment. This makes
  both angles important. No still, graph or source model copied.
- [Foot orientation and trajectory variability in locomotion: Effects of
  real-world terrain](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0293691),
  healthy ten-person study, shoe IMU. A positive sagittal foot angle
  describes heel-first initial contact in level walking; negative
  forefoot-first strategy was found on stairs. Different surfaces and
  subjects mean we cannot simply prescribe a population angle to HOLD.
- Willems et al., [Am J Phys Anthropol 162 (2017), 782–793](https://pmc.ncbi.nlm.nih.gov/articles/PMC5363246/),
  ten healthy South Indian adults, ankle goniometers and accelerometers
  during barefoot/shod walking; ankle orientation is referenced to
  static standing, not global sole angle. Early loading ankle
  plantarflexes following initial contact, then dorsiflexes during
  stance; late stance plantarflexion at toe-off. McHenry et al.,
  [Gait & Posture 72 (2019), 57–61](https://pubmed.ncbi.nlm.nih.gov/31151088/)
  directly measured talocrural/subtalar motion with fluoroscopy in
  13 healthy men. Barefoot talocrural position at observed heel strike
  was plantarflexion 4.2°; this is a relative bony-joint reading, not
  an instruction to set global foot pitch. These independent observations
  reinforce differentiating heel-first **global sole** angle, shank
  orientation and actual joint angle. The plantar-area study separately
  documents load-bearing pressure and soft-tissue deformation.

No source provides the HOLD subject's ground forces, exact load timing,
individual toe geometry or clinical ROM. Do not substitute clinical
means for measured source motion.

## Root cause and the one hypothesis (ours)

Review exact calibrated source estimated heel/toe marker coordinates and
source shank (ankle→knee projected into the progression sagittal plane,
positive means knee ahead/forward incline). Define source chord elevation
= atan2(toe.y−heel.y, horizontal chord magnitude), positive toe-up.
During the prior "unanimous right heel marker" 2931–2934, the **original
source itself** has:

- estimated heel marker y-floor −.298 to −.114 mm; toe marker even lower,
  −1.550 to −.769 mm. Source toe below heel by .500–1.436 mm.
- heel→toe chord elevation −.715 to −.247° (toe slightly lower), not a
  recorded heel-first initial-contact angle. Source shank remains reclined
  −8.380 to −5.965°.
- The preceding nine zero-vote unknown 2920–2928 samples all have a
  positive source chord +1.156 to +13.100°, source heel marker still
  .136–12.517 mm above estimated floor, shank −18.732 to −11.382°.
  Thus a later slow/stationary heel-marker classification does not
  identify true impact onset. These nine remain unknown contact state.
- Robust estimated toe marker 2941–2948 chord −2.172 to −1.030°,
  source heel 1.930–4.196 mm above estimated floor, estimated toe
  −.276 to −.091 mm. No actual force observed.

The old source-to-target whole-foot rotational map uses skeletal frames,
not matched plantar chord. Using **the same two fixed material vertices
through every pose** (not framewise minima), select the lowest official
neutral material point in the previous fixed posterior region (14.247%
longitudinal foot length, toe weight 0) and in the distal toe region
(83.698%, toe weight .986269). These are anatomical *proxies*, not
clinical markers or pressure points. Old true weighted target chord
at estimated heel marker is −3.290 to −2.507°, more toe-down than source.
Do not confuse these fixed-point angles with a pose-varying lowest-point
chord, which has another angular baseline.

One independent candidate only: rotate the whole right foot around the
horizontal transverse axis perpendicular to the old articulated material
chord's horizontal projection, by the angular difference between source
chord elevation and old target chord. Relative toe leaf rotations remain
unchanged, exact original chord heading and length preserved by the
rotation (not a new Euler decomposition or a flattening of the mesh).
Do not clip or impose any angle from clinical papers. Before unknown
interval keep previous right rotation/pose exact. Across unknown
2920–2928 apply the **existing** quintic transition factor whose endpoints
are 2919 and 2929, no tunable time span; unknown contains no imposed
contact. On 2929–2948 use exact derived pitch difference. Existing root,
pelvis, left leg, other body, source time, stride and target bone lengths
fixed; resolve only right leg constrained ankle target. Maintain **the
same two previously fixed world material stations, identity and exchange
fraction**, and all existing floor/anchor/slip/ROM gates. No selecting a
new station, changing a stride length or lowering the sole after skin.
Right ankle goals come from same station minus the corrected articulated
geometry vector; use the previous nonnegative KKT gap calculation
only in the original nine unknown ticks. Left/upper pose explicitly
pinned and earlier right branch fixed; candidate solve chooses from
existing analytical ROM/reach branches. No floor-dependent orientation
fit and no iteration after rejection.

## Actual weighted GNM results

Exact original 36-tick numerical pass rerun before candidate. Both actual
legs, 36 frames, same skin/proxy, no new measurements. Target left foot
skin **component difference zero** and all non-right-lower-leg pose
components **zero**. Original right toe articulation unchanged, source
root/pelvis unchanged, max bilateral chain length error 2.78e-16 m.
All 36 target right existing ROM and reach tests pass, no block stitching.

| Metric in original 4 estimated heel-marker ticks | Old | Single pitch candidate |
| --- | ---: | ---: |
| True weighted fixed sole chord | −3.290 to −2.507° | **−.715 to −.247°** (measured-source chord matched) |
| Actual shank progression inclination | +2.890 to +5.253° | +1.993 to +4.167° |
| Posterior material above actual sole minimum | 15.704–16.513 mm | **10.938–11.163 mm** |
| Strict plantar facet area (all within legacy 16.021 µm band), cm² | .002208–.002477 | .004534–.004937 |
| Strict posterior area | 0 | **0** |
| Right posterior optimistic depth to reach geometric 20 cm² | 21.692–22.714 mm | 15.749–16.041 mm |
| Existing floor gate | pass | pass |

Applied sagittal correction 2.260–2.575° during estimated heel phase
and 2.887–2.926° during estimated toe phase. Corrected actual 4-tick
weighted chord matches source to <2e-6 degrees; neither old nor new
weighted shank direction matches source reclined direction
−8.380 to −5.965°. The target stance leg is already forward-inclined.
This discrepancy exposes an upstream coupled leg/root/contact-position
issue; choosing foot pitch alone cannot make the marker interval a
physical heel strike. Raw pressure not observed. Both strict areas are
tiny near-floor **forefoot** facet sums, not pressure.

Whole-window regressions, no acceptance:
- Actual same-ID fixed anchor and horizontal-slip gates pass old and
  new in both phased station intervals. New right phase 2929–2946
  fixed anchor max .06274 µm, slip .01012 mm/s, old .10842 µm and
  .01431 mm/s. Existing normalized limits unchanged.
- **Right 2947–2948 actual nonpenetration/stance-floor FAIL**:
  minimum −.606373 mm (old near nanometre), maximum −.566134 mm.
  This exceeds 16.020899 µm old band by >35 times. The two preserved
  station ankle goals at the original interpolated exchange (fraction
  .27101224918 of tick 2946→2947) no longer meet: **.638698 mm
  discontinuity**; corrected old/new geometry gap .638495 mm.
  No artificial new station or local height adjustment introduced to
  hide this. Larger measured-band projected region area at a penetrated
  surface is not improvement; exact-minimum coplanar finite faces still 0.
- Right max ankle target departure from old 8.144 mm. Source 36-tick
  finite-difference max velocity/acceleration/jerk .7874 m/s,
  15.8029 m/s², 2262.497 m/s³. Old actual .7874 / 13.7616 /
  893.699, new .7874 / 13.7616 / **2166.943**. Original source-relative
  ankle jerk <=1.15 still passes (.395005→.957766), but peak jerk
  worsens 2.425×. Right semantic joint vector peaks velocity /
  acceleration / jerk (degree-based) old 301.492 / 19820.544 /
  2836031.315, new 305.400 / 19940.745 / 2836031.315; these
  are not physiological limits. Existing finite-difference checks
  preserved, **strict continuous transfer fails**.
- Source estimated toe phase target chord −5.064 to −3.956° before,
  −2.172 to −1.030° after. Posterior gap decreases from
  17.350–20.142 to 11.180–13.981 mm, but the late two ticks
  penetrate; no acceptance claim.
- Exact-minimum coplanar face count zero in all inspected candidate
  right support samples. Neither candidate has a finite physical
  load-bearing heel/forefoot patch model; no target clinical toe ROM.

A different pose might improve foot region timing but this source
set lacks pressure, true strike timing and independent clinical toe
channels. The old world station constraints are intentionally retained;
changing them, the shank/pelvis trajectory or material heel geometry
would require a newly scoped design with physical timing/region evidence
and same numerical guards, not automatically treating these samples as
heel strike. This result must **not** be promoted to production.

## Reproduction

Same source dependencies as [plantar audit](hold-plantar-area-audit.md).
Run against exact separate current b337 verified GNM pack as previously
documented. Official GNM source available locally via PYTHONPATH.

```sh
python -B -m pytest -q tests/test_heel_chord_pitch.py
PYTHONPATH=/local/official/GNM OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_heel_chord_pitch.py /local/Walk_Random_Take_004.bvh /local/verified_b337_GNM /local/gnm_body.npz
```

Four new mathematical test bodies ran and passed in memory, exact actual
current exporter 8.42 s, raw official topology/bind check 4.21 s,
diagnostic 22.21 s (one BLAS/OpenMP CPU thread). No dependency or paid
resource added, no CI or production edit. Prior tests and source
unchanged. New branch is independent research HOLD; not a visual rating.

**Worst three faults, worst first**:
1. Estimated heel phase source marker is not verified heel strike;
   actual target shank is already inclined forward while source is
   reclined, and corrected heel is still 11 mm above the floor, no
   posterior finite pressure patch.
2. Keeping prior source/clock/stations, the single pitch correction
   causes .639 mm support exchange closure failure, .606 mm penetration
   and larger ankle jerk despite all legacy ROM/reach/anchor guards.
3. Real sole tissue deformation and toe/midfoot segmentation/ROM,
   source force/timing, upper body, COM and actual natural full gait
   on a path (including cloth) remain unavailable/unaccepted.

`accepted=false`; source-derived pitch improvement is not an adoption.
