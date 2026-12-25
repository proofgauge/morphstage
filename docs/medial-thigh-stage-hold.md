# Medial thigh intersection stage decomposition: HOLD

2026-12-25. Independent research parent
`f74133dd7d974ff1a10b1e924f4e2777bfd6aec6`. One fixed previous
quiet-stance pose, not the failed swivel candidate. Same official
registered actor, exact root XYZ=(0, 0.8823470768407092, 0) m,
neutral mid-envelope width 0.20097350150346757 m, same 17 cm
posterior-bin station target, same foot material references/anchors,
same zero-swivel ROM-rated control orientations and source shape.
No foot reduction, body change, Y/Z/width/angle optimization,
collision relaxation, new pose/animation, or production change.

## Relevant primary anatomy and limitations

Read 2026-12-25, no figures/images copied into this repository.

- Hirano et al. (2025), [DOI 10.3390/jfmk10030354](https://doi.org/10.3390/jfmk10030354),
  [publisher's PDF](https://www.mdpi.com/2411-5142/10/3/354/pdf).
  We inspected the actual experimental standing task photographs
  (Fig. 1, p.4) and dissected neutral/internal/external hip photographs
  (Figs. 5/6, p.6). Six fixed anatomical specimens and eight healthy
  MRI participants showed independent proximal muscle architecture
  and length changes under hip rotation; their MRI exercise measured
  T2 change, including 4.84±1.31% in the combined longus/brevis region
  after internal-rotation exercise versus 1.31±0.68% external. The
  corresponding pectineus values were 6.38±1.35 and 1.35±0.71%.
  This is evidence that particular muscle tissues react differently
  to joint loading/rotation. It is not a measurement of surface
  medial-thigh compression at this quiet stance; the MRI was supine
  and longus/brevis were combined where difficult to distinguish.
- Takahashi et al. (2025),
  [DOI 10.1152/japplphysiol.00600.2024](https://doi.org/10.1152/japplphysiol.00600.2024),
  [article PDF](https://journals.physiology.org/doi/pdf/10.1152/japplphysiol.00600.2024),
  [NLM record](https://pubmed.ncbi.nlm.nih.gov/40139264/). DTI-based
  fascicle reconstruction in 15 living young adults separated
  proximal/distal anterior and posterior regions of adductor magnus,
  the posterior plus distal anterior portions representing over 80%
  of volume and PCSA. Reported extension potential torque was more
  than twice adduction at the neutral hip. The retrieved figure 2
  description differentiates their spatial orientation; the
  publisher screenshot was inaccessible. Do not model the entire
  medial thigh as one uniform adduction-only bulge.
- Davis et al. 2012 (online 2011), [DOI 10.1136/bjsports-2011-090044](https://doi.org/10.1136/bjsports-2011-090044), [NLM](https://pubmed.ncbi.nlm.nih.gov/22006933/)
  (proximal tendon dissection of adductor longus, brevis and gracilis)
  in 10 cadavers identified different intramuscular tendon geometry.
  [Sitting tissue thickness MRI study](https://pubmed.ncbi.nlm.nih.gov/21647964/)
  measured tissue-specific compression under different hip positions
  and sitting load; it is a different anatomical location/loading
  regime and gives no quantitative prescription for thigh-thigh
  contact here.
- Prior Imai et al. pelvis/epicondylar plane measurements and
  quiet stance width references are retained in the parent studies.

Source GNM is a surface rig with identity shapes and deformation
joints; it does not provide explicit muscle/tendon/fascial contact
geometry, individual tissue stiffness/volume conservation, actual
contact force or a validated medial-thigh contact corrective for
this pose. No empirical basis for squeezing the thigh, shrinking its
shape or replacing the artist's identity is furnished by the cited
sources. Surface crossing is not realistic soft-tissue contact.

## Exact diagnostic from source to final runtime

Pin official GNM revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781` and weight SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Keep the accepted existing exporter pack including authored knee
proxy localization. `matched_asset` adds the existing official
paired identity coefficient -0.025362037122249603 and matching bind
to the fixed runtime basis. All other registration/source
parameters are unchanged. Source HOLD004 is used for rest-proportion
registration only. No captured movement or data is reconstructed.

At the fixed 17 cm pose both legs reproduce rated original zero
swivel, all 64 control parent-bone error 1.11e-16 m and unchanged
foot world matrix error <=3.365e-16. The official source supports
88 deformation joints including three twist helpers per thigh/shank
per side. Its declared rotation frame is bone-aligned. Convert the
same exact runtime local rotation matrices to axis-angle, perform
the official world-to-bone aligned conversion, and cross-check
the actual source forward transforms: same control world position
max residual 70.197 nm; local/world rotation max element residual
4.2994e-8 / 5.9605e-8. Root translation is the same. The official
direct model evaluation and its explicit deform-rig evaluator are
byte identical on the same raw registered bind, with no official
pose-corrective regressor. The source collapsed weights are byte
identical to the rig's collapse; the runtime normalization of the
same selected top four reproduces exactly.

The eight diagnostic stages are ablations on the **same control
pose**, not eight stance candidates. A-C are untranslated neutral
bind surfaces (no stance claim); D-H are posed control-identical
surfaces. D uses the complete official native deformation rig; E
removes only the helper distinction by using official full collapsed
control weights, F uses shipped four-weight LBS (same raw bind).
G applies the existing warped registered neutral basis, and H
adds all existing pose correctives. The actual final pose reproduces
the previous 279/38 pairs. Source raw rest default evaluation versus
direct registered bind differs at most 254.693 nm, explicitly
accounted for; all raw-weight comparisons use the same direct bind.
Same skin triangles, family labels and strict nonadjacent,
noncoplanar interior crossing code in every stage.

| Stage | all skin pairs | leg-associated pairs | L/R leg pairs | projected L/R leg X gap (mm) |
|---|---:|---:|---:|---:|
| A official mean bind | 234 | 0 | 0 | +8.024406 |
| B registered official raw bind | 234 | 0 | 0 | +7.192616 |
| C current registered runtime neutral basis | 234 | 0 | 0 | +7.192616 |
| D registered raw + official 88-deformation native LBS | 277 | 43 | **36** | −2.083123 |
| E registered raw + full collapsed 64-control LBS | 279 | 45 | 38 | −1.913927 |
| F registered raw + runtime top4 LBS | 279 | 45 | 38 | −1.913919 |
| G runtime warped registered bind + top4, no pose correctives | 279 | 45 | 38 | −1.913926 |
| H actual previous runtime, all current pose correctives | 279 | 45 | 38 | −1.827153 |

B to D creates 36 cross-leg pairs. D to E adds 3 and removes 1,
sharing 35 actual pair identities. E to F changes **no** pair
identities, and F to G changes **no** pair identities. G to H
adds 4 and removes 4 (34 shared cross-leg pairs). Thus no single
raw count masks actual changed faces. The final pair face centroids
sit roughly 61–74% of height from mean knee to mean hip. Strict
triangle geometry, not simply negative X gap, is the crossing
evidence; the checker excludes shared topology, tangency, coplanar
contact and non-skin parts. These are not contact pressures or
penetration depths.

### Fixed material evidence

The 38 final cross-leg pairs involve 18 left and 15 right unique
skin vertices. Their **same IDs** are tracked in every stage.
Their registered source raw Y spans about 697.6–759.7 mm. Official
left/right leg (thigh) control weights are 0.7731–1.0, median
0.98031/0.98028; hips median 0.01969/0.01972, knee and foot weights
zero. Full native deformation helper weight median 0.54722/0.51589
(min 0.15877 both; max 0.85491/0.83908). Native helper geometry is
genuinely involved, yet restoring it alone retains 36 crossing pairs.
No discarded top4 mass at these 33 vertices; E/F medians of full
surface movement difference about 60 nm, max ~120 nm, and exact
pair identities held.

- Mean to registered raw (A→B): these inner-thigh vertices move
  inward unposed by median L/R 1.77685 / 1.82353 mm. Registration
  narrows rest gap but does not itself create intersections. No
  inference excluding an interaction of identity with pose: the
  unregistered shape is not reposed against this registered actor's
  anchors and binds.
- Registered raw to official native posed (B→D): median inward
  X displacement 14.39987 / 14.90047 mm, max 18.05226 /
  18.56131 mm. This is the much greater finite geometric movement
  accompanying the fixed pose, not a muscle strain/pressure
  estimate. Official LBS without tissue contact already crosses.
- Native to full collapsed (D→E): median coordinate difference
  norm 0.91557 / 0.97060 mm; pair identity changes as above.
  Its small effect differs from the primary inward movement.
- Runtime warp residual (B→C or F→G): these fixed vertices
  change at most about 120 nm, effectively just the float residual;
  all crossing pair identities unaffected. Global warp/other body
  issues are not ruled out elsewhere. This specific inner-thigh
  region lies outside the old active rest Y warp range.
- Current pose correctives (G→H): actual combined displacement
  maximum 0.17603 / 0.18473 mm. Their authored local coefficients
  are flex_knee_l=.08107766, flex_knee_r=.08530600,
  crouch_compress=.01342028. Applied per-vertex corrective
  maximum in affected material L/R knee 0.21949 / 0.22823 mm,
  crouch 0.04348 mm each. Actual median inward displacement
  −0.04277 / −0.04294 mm, i.e. slight outward; some vertices
  move inward. Four changed pair identities each way, no net
  improvement. Existing correction must not be deleted to fake
  an improvement.

All five posed stages meet the old local fixed material-patch and
floor gates at the identical station; the official 88 rig's max
anchor error ~45.28 nm, floor minima +11.28/+12.21 nm and exact
coplanar contact area zero in each foot. The final actual previous
pose has max material anchor error 13.24 nm, +1.967 nm minimum
floor margin, optimistic plantar band 0.655486/0.626507 mm² and
zero exact area. F-only raw runtime offsets are −5.48/−12.93 nm,
within old tolerance but not truly nonpenetrating in the exact
sense; they are only intermediates, not candidates. All posed stages
have zero exact finite planar area. Nothing measures true plantar
pressure, mass CoM, muscle force or tissue displacement under load.

## Decision

**HOLD.** In this fixed stance, the new cross-leg penetration is
primarily introduced by posing the fixed soft-body surface even in
the official native deformation formulation. A change isolated
to collapsing twist helpers, top4 truncation, the old rest warp,
or the local knee corrective cannot eliminate the intersection.
This demonstrates a need for a contact-aware body/tissue formulation
or a verified physically admissible posture for this person's
unchanged shape, not a reason to erase the medial-thigh mass.
The measured source lacks a validated contact response basis;
we do not invent a muscle-specific, volume-preserving deformation
or scale the thighs to pass. No repair candidate or extra pose range
chosen. Further native-deform support might matter elsewhere, but
it is **not** a cure here.

Worst remaining faults: (1) actual inner-thigh intersections even
under official native posed deformation; (2) finite plantar support,
physical compression/mass/loads missing; (3) no calibrated muscles/
ligaments or person-specific anatomy and standing balance. No
natural standing or gait claim. No main changes or new dependencies,
no paid resources. No raw or derived mesh or original research
photograph is saved/redistributed.

## Reproduce with licensed local assets only

```sh
PYTHONPATH=/path/to/pinned/gnm/source python -B tests/diagnose_medial_thigh_stage_audit.py \
  /path/to/verified/Walk_Random_Take_004.bvh /path/to/verified/gnm-pack \
  /path/to/pinned/gnm_body.npz
pytest -q tests/test_medial_thigh_stage_audit.py
```

Actual source export SHA256 body.bin
18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228,
body.json 03b6fcee6592ab796d7af1a799b44a0a92828e7a682d05a638fd0006eba9fb13.
One CPU BLAS/OMP thread; exact pack export 6.1351 s, model load
3.5388 s, actual all eight stage diagnostics 43.3222 s. First
in-memory harness had a missing constant in a trimmed imported
helper; corrected without changing repository code or the scientific
settings. Four data-free kernel tests passed (axis-angle inverse
and proper-matrix/ambiguous rotation checks, material-indexed
signed inward motion, nonfinite/empty-stat rejection). Full
scalar stage results are reproducible with the source entry point.
