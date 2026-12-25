# One anatomy-inspired pelvis-relative hinge swivel: HOLD

Date: 2026-12-25. Parent research commit
`0653cf6d2149b0ecdf428c14cdd6b252688c9fa0` fixed one quiet-stance
foot-width probe. Its 17 cm posterior-bin target retained exact
point contact but introduced 38 strict cross-leg pairs. This study
changes neither width nor model height/shape/feet/time. It asks
whether the existing geometry IK zero-swivel convention is already
near the pelvis-relative knee hinge plane suggested by clinical
anatomy, and whether correcting that one proxy removes the crossing.
Not a personal medical assessment, production controller or gait.

## Primary anatomical sources and observed limits

All read 2026-12-25; original source images were observed, never
copied into this repository.

- Imai et al. (2017), J Orthop Surg Res 12:136,
  [DOI 10.1186/s13018-017-0642-8](https://doi.org/10.1186/s13018-017-0642-8),
  [publisher](https://link.springer.com/article/10.1186/s13018-017-0642-8),
  [published PDF](https://d-nb.info/1145221270/34). We inspected the
  original femoral-neck CT and axial condyle/epicondylar drawings
  (Fig. 1/2, p.3), and Table 3 (p.5) visually. In 68 healthy middle-aged
  Japanese participants, the clinical epicondylar axis (CEA) was
  approximately aligned with the anterior pelvic plane (APP)
  transverse direction: male 0.10±3.60°, female −0.50±4.11°.
  Estimated tibial AP deviations from the pelvis AP direction
  averaged 0.33±4.03° and 1.56±5.51°. Their KRA measurement was
  made supine; the standing measurements concerned extended knees
  and prescribed toe orientation. The authors note variability,
  differing measurement planes and their middle-aged sample. These
  values describe these participants, not a ROM limit or a clinical
  target for every bent-knee stance.
- Grood & Suntay (1983),
  [DOI 10.1115/1.3138397](https://doi.org/10.1115/1.3138397).
  Six-component joint coordinate descriptions distinguish relative
  femur/tibia rotations and translations; a model-space Euler angle
  is not a clinical femoral or tibial torsion measure.
- Thomeer et al. (2021), [DOI 10.1007/s10439-020-02646-2](https://doi.org/10.1007/s10439-020-02646-2),
  [NLM abstract](https://pubmed.ncbi.nlm.nih.gov/33094419/).
  Biplane X-ray motion monitoring in 10 participants across standing,
  walking and other daily activities found weak relations of flexion
  to tibial rotation/abduction and patellar tilt/rotation. The
  independent axial motion, translations and medial pivot are not
  represented by our fixed single hinge.
- Hudson (2016), [DOI 10.1016/j.gaitpost.2016.08.004](https://doi.org/10.1016/j.gaitpost.2016.08.004),
  [NLM abstract](https://pubmed.ncbi.nlm.nih.gov/27513740/) measured
  femoral/tibial torsion, hip rotation and foot progression in
  102 healthy volunteers; opposing torsion patterns occur. Cibulka
  et al. (2016), [NLM](https://pubmed.ncbi.nlm.nih.gov/27274426/),
  healthy 60-person gait study, associated passive hip internal
  rotation and tibiofibular torsion with foot progression, combined
  adjusted R² .39. Thus neither the projected foot axis nor its toe-
  out angle alone determines a true knee anatomical axis. These are
  walking studies, not a static swivel prescription.

The preceding static width report separately used McIlroy/Maki
(1997) quiet-preference statistics. GNM's fixed skeleton includes
control joint centres but lacks directly calibrated CEA, femoral
neck condyles, tibial plateau/patellar ligament landmarks, true
torsion calibration and pressure for this actor. `_frames` builds
a geometric knee basis by projecting the native pelvis lateral
vector perpendicular to the neutral lower-leg segment. This is a
model proxy only; the pelvis lateral vector is hip-centre-derived,
not radiographic APP. The reference therefore motivates **one
pelvis-relative orientation test**, not an anatomically validated
clinical correction or a way to infer the subject's true torsion.

## Exactly one geometric candidate, predeclared

Unmodified registered identity coefficient -0.025362037122249603,
official source shape and pack; sole material references and X
anchor pair from the failed 17 cm stance remain unmodified. Root
hip midpoint (0, 0.8823470768407092, 0) m, neutral foot-envelope
width 0.20097350150346757 m, both world foot rotations I,
same knee hinge angle and upper/lower segment lengths. No width, Y,
Z, foot toe angle or shape fitting to the output. No new dynamic
motion. One static pose at the original initial station.

Old `fit_leg_candidates` uses shortest alignment of the flexed
chord and then a twist lattice; as previously rated, take its original
fixed-zero branch. For the **new** trial, let unit n be the fixed hip-
to-ankle chord, a the existing world hinge-normal proxy obtained from
the old proximal rotation and geometry hinge, and b the native pelvis
lateral direction. Project/normalize a and b onto the plane normal
to n, giving A and B. Select exactly

```
theta = atan2(n dot (A cross B), A dot B)
Rhip_new = Rotation(n, theta) @ Rhip_zero
Rknee_new = Rknee_zero
Rfoot_new = (Rhip_new @ Rknee_new).T
```

This preserves the endpoint chain, knee angle and world foot rotation,
and aligns the **projected** hinge direction as closely as possible
to the pelvis lateral direction on its chord-constrained azimuth.
It cannot independently align the normal's component parallel to
the chord. Refuse degenerate/antiparallel ambiguity and reject on the
existing hip/ankle semantic decoder and fixed ankle residual gate;
no rounding or clipping to the previous integer-degree lattice.
No alternative swivel signs/angles or collision-optimized pose,
no global claim about all feasible swivels. The neutral foot axis
remains distinct from the proximal hinge proxy. The new angle was
specified before evaluating any collision.

## Result: the small alignment adjustment does not fix the leg crossing

Exact source-mesh and rig evaluation of the previous and new
quiet-stance poses, with the same strict skin triangles, controls,
source weights and source pack. Original 279 all-skin and 38
cross-leg pairs reproduce. Left model swivel +0.216649823°,
right −0.230764062°. Remaining projected-chord azimuth error
at numerical zero. Model hinge horizontal azimuth relative to
pelvis lateral was already within 0.31° at the fixed-zero branch.
This small departure is not evidence of a clinically misaligned
knee, especially given the actual human measurement variation.

| Measured model quantity | Prior zero swivel | Single anatomy-inspired alignment |
|---|---:|---:|
| hinge horizontal azimuth relative pelvis lateral L/R, degrees | +0.289538 / −0.303136 | +0.073755 / −0.073297 |
| hinge horizontal azimuth relative foot lateral L/R, degrees | −7.022157 / +7.049415 | −7.237939 / +7.279254 |
| knee flex L/R, degrees | 11.350872 / 11.942840 | exact same |
| hip semantic flex L/R, degrees | 5.556223 / 5.832735 | 5.535856 / 5.811027 |
| hip semantic yaw L/R, degrees | −0.331338 / −0.319000 | −0.116539 / −0.090209 |
| hip semantic roll L/R, degrees | 6.155101 / 6.148454 | 6.174609 / 6.169248 |
| ankle semantic yaw L/R, degrees | 0.765752 / 0.775430 | 0.549135 / 0.544719 |
| finite projected knee chord radius L/R, mm | 44.978382 / 47.101243 | same |
| actual knee X change L/R, mm | reference | −0.170046 / +0.189675 (inward) |
| actual overall foot axis separation, degrees | 14.6642455 | unchanged within float error |
| actual posterior foot-bin proxy width, mm | 171.985691 | 171.972936 |
| actual mid-envelope width, mm | 202.959193 | 202.946438 |
| actual foot X gap, mm | 101.715203 | 101.689693 |
| actual left/right leg-category X gap, mm | −1.827153 | **−2.015489** |
| skin height, mm | 1705.501437 | exact same |
| actual maximum all 64-joint parent-bone error, m | 1.11e-16 | 1.11e-16 |
| actual pelvis midpoint error | 0 | 0 |
| actual ankle pivot error max, m | 7.60e-17 | 1.831e-16 |
| actual material patch error max, nm | 13.244620 | 13.244620 |
| lowest actual foot floor gap L/R, nm | +1.966953 | +1.966953 |
| whole mesh min floor gap, nm | +1.862645 | +1.862645 |
| full skin strict crossing pairs | 279 | **281** |
| leg-associated pairs | 45 | **47** |
| left-leg/right-leg pairs | 38 | **40** |
| left-leg/torso pairs | 7 | 7 |

There are five new strict pairs and three removed pairs, all between
left/right leg-category triangles (276 total shared old/new pairs).
Counting only net change would hide new contact. Pair-face-centroid
Y of old cross-leg intersections is 722.135–774.495 mm; new
715.952–774.525 mm. Normalized from mean knee Y to mean hip Y, that
is 60.963–73.721% old versus 59.456–73.728% new, i.e. the inner
upper thigh, not the ankle/toe. These are intersection **pair face
centroids**, not exact spatial intersection points, cartilage, or
penetration depth. Mesh X overlap is suggestive, strict nonadjacent
noncoplanar triangle crossings are the direct evidence. The same
existing skin-only checker excludes tangent/coplanar/adjacent faces,
not a complete collision proof.

The actual knee moves slightly inward, not apart. Hip and ankle
semantic rotations shift with this one swivel, but both pass old
ROM; exact knee rotation is preserved. All non-leg joint world
positions and matrices are byte exact. Existing flex-knee corrective
weights are exact; the existing `crouch_compress` weight changes from
0.013420283525372232 to 0.013397596027428304 as a consequence of the
changed hip flexion, not an independently edited parameter. Source
skin, morphs, assets and corrective formula are unchanged. We do not
attribute all surface differences solely to rigid swivel, because
that existing coupled corrective participates. No fit branch selection
based on a rendered or collision result.

## Decision and limitations

Both feet pass the original material anchor, point/floor, ankle,
corridor and ROM checks. Pressurised/compliant foot tissue is
unmodelled. As in the previous trial, exact finite coplanar floor area
is zero on both feet; 16µm-band optimistic plantar projected sums
0.6554858/0.6265073 mm² remain the same. This is not a loaded support
area. The exterior skin area centroid remains in the optimistic
4mm material-patch hull (ML projection margin 137.166885 ->137.165008
mm), not true CoM/force support; toe ROM is unmeasured. The old
standing candidate remains non-natural, not improved by this one
clinically motivated constrained alignment.

Worst faults, in order: (1) unresolved and slightly worse upper-
thigh cross-leg intersections, (2) no finite exact support area or
compliant shoe/skin/force, (3) shallow-bent standing knee and
simplified torsion/hinge proxy not anatomical calibration. The data
rule out **this correction** as a solution; they don't prove that
all possible swivel or anatomically different motions are
impossible. The old zero branch already approximates this particular
pelvis-relative orientation, so no reason to blindly sweep larger
twists after this outcome. Next independent design should examine
source medial-thigh geometry/skin deformation and true anatomic
joint/control constraints as necessary, not hide overlap by reducing
the foot or altering multiple variables. No alternative trial is
included here.

**HOLD. No main modification, no timing or walking candidate.**
Source-only branch. No raw/derived geometry, source picture, new
package or additional expenditure.

## Reproduction

```sh
PYTHONPATH=/path/to/pinned/gnm/source python -B tests/diagnose_quiet_hinge_swivel.py \
  /path/to/verified/Walk_Random_Take_004.bvh /path/to/verified/gnm-pack \
  /path/to/pinned/gnm_body.npz
pytest -q tests/test_quiet_hinge_swivel.py
```

Exact same pinned authorised official GNM revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, weights SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
The already-fixed HOLD004 is used only for rest proportions. No
captured movement is used or reconstructed. Existing local accepted
pack in memory (body.bin
18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228,
body.json
03b6fcee6592ab796d7af1a799b44a0a92828e7a682d05a638fd0006eba9fb13).
One BLAS/OMP thread, pack export 8.527 s, model load 2.620 s,
actual weighted full-mesh geometry/strict intersections 26.254 s.
Four data-free exact-kernel tests passed (signed mirror and zero,
orthogonal-projection reconstruction and parallel-component
preservation, invalid/degenerate/antiparallel direction rejection,
horizontal signed yaw). No artistic acceptance or fresh render
claimed. 
