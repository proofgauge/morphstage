# Bilateral hip morphology / pelvis reference registration — HOLD

## Scope and anatomy

This is a single bounded research candidate after
[the exact shank-phase no-go](hold-shank-phase-causal-audit.md), 6bafd053.
The earlier rotation mapping was correct; source root→hip offset
versus GNM offset differed by ~27 mm and exact phase under immutable
old ankle stations was not rated-ROM feasible. Here target morphology
and coordinate origin are registered from a **single neutral rest
geometry** rather than solving body translation separately for each
frame. Source original world anatomical midpoint path and timing,
mapped pelvis/foot rotations, old world material stations/IDs,
all existing lower-chain lengths and contact/ROM/jerk bands retained.
No physical pressure, loaded foot shape, new motion, main changes
or clinical COM inference. Not a production body morph.

Primary anatomical sources read **2026-12-25 JST**:
- Wu et al. [ISB joint coordinate recommendation (2002)](https://pubmed.ncbi.nlm.nih.gov/11934426/)
  and [hip coordinate document](https://www.isbweb.org/standards/hip.pdf).
  Clinical pelvic coordinate systems use specific bony landmarks
  (ASIS/PSIS) and specify joint-center reference positions explicitly;
  therefore two skeleton nodes named "hips" need not be anatomically
  homologous origins.
- Harrington et al. [MRI-based prediction of hip joint centre (2007)](https://pubmed.ncbi.nlm.nih.gov/16584737/),
  eight adults, fourteen healthy children and ten children with CP.
  Their comparison found earlier regression errors up to 31 mm in
  adults; multiple pelvic dimensions matter. The source/target
  datasets here lack subject ASIS/PSIS or MRI evidence; a modeled joint
  coordinate match is NOT a measured femoral-head centre.
- [Hip joint center location from palpable bony landmarks,
  cadaver series (1995)](https://pubmed.ncbi.nlm.nih.gov/7673267/)
  shows width alone is insufficient for clinical HJC position. The
  paired width control below matches only the *two modeled joint
  separation*, not entire clinical pelvis anatomy.

Official Google GNM [source at local revision 69a73d4](https://github.com/google/gnm/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781)
official Body documentation describes axial skeleton-scale modes
`skel_<Child>` and grouped symmetric hip-width control (Hips→L/R Leg).
The actual official
[joint_positions_bind_pose implementation](https://github.com/google/gnm/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_xnp.py)
uses the linear joint identity basis. No protected images/assets/code
copied. This is source documentation and actual local model evaluation,
not an invented arbitrary joint edit.

Same authorized local [HOLD original 004](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
CC BY 4.0, hash
`b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`;
same official GNM 4.0 weights
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
actual exact b33712c8 accepted exporter/loader, body.bin
`18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`.
All other [pack hashes](hold-roll-local-c2.md) match. No original
or derived private arrays/mesh/model are published.

## Definition: one paired identity coefficient, one fixed optical-model
## reference registration (ours)

Source zero-channel rest (except constant outer root) maps into
the same pelvis anatomical axes as the current runtime. Actual
original 36 moving source samples independently reproduce the local
hip offset coordinates within 2.22e-16 m. Source `Hips` node is
**exactly at modeled bilateral UpLeg midpoint**. Neutral local origin
offsets from actual GNM joints differ:

| Local modeled hip offsets (mm) | X | Y | Z |
|---|---:|---:|---:|
| Source L | +94.026 | 0 | −.03352 |
| Source R | −94.026 | 0 | +.03352 |
| Old GNM L | +96.161 | −24.686 | +10.617 |
| Old GNM R | −96.784 | −24.846 | +10.686 |

A shared linear hip-width coefficient on ONLY official
`skel_left_leg`, `skel_right_leg` fits the measured *separation
vector* in least squares; all 350 other coefficients zero. The
objective depends only on bilateral separation, not frame, root
position or fitting contact. Predeclared conservative coefficient
magnitude ≤.05 (ours local research bound, not a clinical/API limit).
Actual coefficient −.025362037. Official
`joint_positions_bind_pose` and actual vertex evaluation verify
matching changed source joints and neutral geometry. New runtime
positions = exact old neutral positions + (official changed raw
vertices − official zero raw vertices); preserves existing warp
residual to 7.45 nm numerical error, all other existing
morph/corrective/skin-weight arrays same objects, no fake warp of joint
locations independently of official shape. This is an in-process
research neutral asset, not a new official pack or exported morph.

Official source geometry results:
- GNM width 192.945358 → **188.051867 mm**, observed source modeled
  width 188.051935 mm. Directional separation residual .155866 mm
  (asymmetric rest geometry not arbitrarily corrected).
- All non-root→hip bone vectors differ by at most 7.51 nm,
  total left/right internal leg lengths differ −.000193/+ .000882 µm.
  Exact linear joint oracle max error 4.02 nm. Actual official raw
  mesh maximum displacement 2.470 mm; no unrelated control modified.
- New modeled offsets L (+93.722, −24.060,+10.348) mm,
  R (−94.329,−24.216,+10.415) mm. Width changed while the main
  remaining difference is **model origin**, not width.

One fixed pelvis-local origin offset o = source hip-pair average
minus new target hip-pair average = (+.303589,+24.137884,−10.381708)
mm. For every original measured pose,
`native_target_root(t) = original_source_root(t) + pelvis_rotation(t) @ o`.
This is a rigid **reference-point registration**, not independent
per-frame fitting, smoothing or movement derived from floor/ROM
success. The target homologous midpoint exactly follows the
original source modeled midpoint trajectory, rather than pretending
the two native `hips` reference points coincide. Source scale,
pelvis orientation, sample times untouched; explicitly the native
target root positions themselves are not byte-identical to old root
(which had been equated to the wrong homologous reference point).

Actual midpoint path max error 2.49e-16 m; old 27.0/27.17 mm left/right
hip world mismatch → .077933/.077933 mm. Fixed registration has
native root displacement norm 26.278 mm, its world components
X +9.642…+11.889, Y +22.820…+23.552, Z −6.954…−4.810 mm over this
sampled interval (varies only by measured pelvis orientation).
Modeled midpoint FD velocity/acceleration/jerk unchanged to numerical
precision 1.371902 m/s, 6.329337 m/s², 434.28981 m/s³. Native
root-point derivative peaks after this fixed registration are
1.365505 / 5.708591 / 381.790510. These are geometric point
tracks, not validated full-body COM or continuous source dynamics.

## Bilateral old-world-station feasibility before visual work

Re-solve original 36 ticks on the actual changed GNM with BOTH legs
and same old rotations, time, station material identities and
fixed world stations. Recompute local foot vectors from official
changed rest shape and matching joints, not independent foot shift;
their difference from old geometry max left 16.41 nm/right 13.05 nm.
Same anchor goals differ left 1.42 nm/right 11.37 nm. Same old
2946→2947 station-exchange fraction geometric ankle closure error
8.52 nm. Nine unknown ticks use the existing nonpenetration gap
objective only, no invented contact. Use old normalized gate
denominators explicitly (do not move thresholds with float32
roundoff). No re-fit of origin or width following solve outcome.

Actual original baseline GNM 36-tick weighted point checks pass
again. Candidate unfortunately fails two-leg feasibility:

- **Right reach rejected 20/36** (2922–2930 inclusive and 2938–2948
  inclusive). Rated hinge maxima L .799671684 m/R .800968909 m,
  unrestricted sum-of-two-bones R .801044956 m. Every one of the
  20 rejected right distances exceeds even unrestricted two-link
  length: +.046–3.044 mm, and rated analytic hinge maxima by
  +.122–3.120 mm. This is an actual necessary reach impossibility
  for these fixed goals/root/reference, not a failure to choose the
  best twist grid value.
- Left reach 36/36; **left existing ROM rejected 8** (2934–2941).
  Its reach ceiling still has ≥1.967 mm reserve, so this is a
  separate existing solver/ROM obstruction, not lack of total length.
- Only two disjoint bilateral valid blocks: 2913–2921 (9 ticks)
  and 2931–2933 (3 ticks). Never stitch them into a walk. First block
  actual weighted left support 2913–2919 all old station/floor/anchor/
  slip gates pass; bilateral nonpenetration and segment error
  2.22e-16 m pass. Left and right original-clock ankle jerk ratios
  .42557 and 1.0 in this block. Second block <4 samples, no defined
  old third-difference guard; no stitched or valid full-cycle claim.
- Separate exact continuous-twist source sagittal-angle feasibility
  on same registered shape/root and old goals: left 7 conditional
  samples yield 14 analytical roots, all fail existing rated ROM;
  right 20 conditional samples yield zero feasible exact roots.
  No additional pose output or threshold loosening.
- Complete whole-skin geometric center proxy is intentionally **not
  evaluated** for a discontinuous invalid entire pose sequence.
  The diagnostic contains a source-only area-weighted body-center
  comparison for a future feasible all-tick result (same old
  neutral surface weights). It is explicitly NOT true mass center,
  COP, support polygon or balance. Physical force and mass
  distributions remain unobserved; no attempt to rate COM by
  relabeling or interpolating invalid poses. Existing true-contact
  and gait gates remain HOLD.

Thus morphology/reference correspondence is measurably corrected,
but **not feasible with the old station/stride prescription and the
same original clock/shape/ROM**. The 20 positive reach excesses and
old support/phase uncertainty mean the new registration cannot be
adopted as a motion generator. The next separate study may design
fixed world references from a declared new authored one-step planner
and actual registered GNM sole, rather than moving the old stations
within stance or fabricating unknown source support. Do not retime
HOLD, change body root ad hoc or flatten feet to fit this result.

Worst three remaining faults: (1) existing old world stations and
registered morphology fail bilateral reach/ROM; no complete valid
sequence. (2) finite-area load-bearing tissue, source support timing
and exact source shank/leg agreement, target true toe ROM unproven.
(3) complete body/COM and physical dynamic continuity, route/cloth
behavior and actual visual acceptance cannot be rated on two
disjoint lower-body blocks. **HOLD**.

## Reproduce

Exact prior b337 verified GNM pack generated separately (same
[hashes](hold-roll-local-c2.md)), official GNM implementation from
authorized local source, same original source BVH and weights.

```sh
python -B -m pytest -q tests/test_pelvis_reference_fit.py
PYTHONPATH=/local/official/GNM OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_pelvis_reference_fit.py /local/Walk_Random_Take_004.bvh /local/verified_b337_pack /local/gnm_body.npz
```

Actual current exporter and model verification repeated, final
diagnostic runtime 24.38 s (one BLAS/OpenMP thread). Reach-margin
addition was observation only: exact structured previous actual
diagnostic result reproduced unchanged apart from the new margin
fields. Five data-free numeric tests executed (rest separation,
fixed rotating reference, coefficient/rotation rejects, exact hinge
distance extrema). No paid operation, new dependency, source data
publication, production CI or visual approval. This research branch
is separate. `accepted=false`.
