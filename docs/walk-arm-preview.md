# Arm-only ordinary walk comparison (isolated experiment, not accepted)

The actual official GNM bind upper arm is approximately 44° from down:
left elbow minus arm = (0.1806, -0.1844, -0.0138) m; right mirrors it.
The ordinary current clip leaves both arms approximately 40–49° outward.
Its semantic shoulder flex multiplier is -0.15 and elbow flex multiplier
is zero. Actual sagittal upper arm remains approximately -11° to -1.7°,
elbow bend roughly 17.2°. A global SIGN change would also affect authored
raised arms, praying, reaching and other existing clips.

The experiment computes a matrix from the true bind upper/forearm vectors
and the desired torso-relative posture. Splay 8° is a comparison value,
not an anatomical population limit; opposite upper-arm sagittal swing
±13°, elbow 15–25°, existing bind wrist/fingers and actual bone lengths.
Counter-phase is tied to ipsilateral heel strike rather than a sine that
peaks halfway into support. The original root, legs, torso, clavicle,
face, camera-independent support and wardrobe/collision path remain
unchanged. The existing full-body skin uses the same direct world
transform for each arm and its descendants; elbow corrective flex follows
the new bend and arm raise corrective is disabled on the lowered arm.
No global SIGN, mesh asset, fit heuristic or ordinary clip is changed.
The experiment rejects other clips and conflicting articulated controls.

Reference evidence: [Hejrati et al. (2016)](https://pubmed.ncbi.nlm.nih.gov/27367784/)
measured both shoulder and elbow over differing walking speeds/slopes;
[Collins et al. (2009)](https://pmc.ncbi.nlm.nih.gov/articles/PMC2817299/)
compared natural counterphase and artificially reversed arm swing.
These motivate an ordinary reciprocal, mainly sagittal movement, not an
exact fit of the GNM actor to measured trajectories.

## Actual numerical results and remaining blockers

Read-only experiment on the parent-approved actual official GNM pack,
muscular `sport_set` scene (same baseline), before any visual approval:
- Eight ordinary phases, both sides, 8° and 12° thorax splay: disjoint
  high-influence distal arm/hand skin vs torso/leg surface nearest-normal
  proxy reported **zero** negative-penetration vertices at every sampled time.
  This excludes the contiguous shoulder/axilla seam; it is not an exact
  all-triangle self-intersection proof. At phase 0, the existing full
  body garment and layer clearances passed both baseline/8° experiment.
  Additional bidirectional disjoint skin vertex + triangle-center and
  source-linked garment-arm vs torso proxy checks reported zero violations
  at that phase. The true full geometry at phases 0 and .25 had identical
  legacy root and leg joint positions between variants.
- At 8° phase 0, torso-relative shoulder motion is now -13°/+13°, natural
  elbow geometry is 15°/25° rather than frozen, and wrist-to-middle-finger
  direction bends about 6.24° relative to forearm. Actual world splay is
  about 3–13° over the sampled phases instead of 40–49°. No finger scale
  or hand mesh edit has been made.
- **Deformation regression remains open**. Phase 0 original arm-affected
  edges have no >2× stretch; experiment has 65 of 30,926 such edges
  (99th percentile 1.525×, maximum 5.258×, e.g. a 0.64 mm bind edge to
  3.36 mm at a steep shoulder blend). Phase .25 has 60 such edges.
  In a separate four-phase source-skin sweep 12° lowers worst ratio to
  4.79× and count to 57, but does not fix the shoulder blend. Exploring
  clavicle depressions 4–20° did not resolve it. A read-only diagnostic
  smoothing 914 shoulder blend weights reduced relative stretch but
  increased absolute worst stretch and modified existing weights;
  this is **not included or accepted**. A read-only dual-quaternion
  skinning diagnostic on arm-affected vertices also worsened the four-phase
  8° peak edge ratio (5.26→5.47) and maximum absolute stretch
  (14.27→15.80 mm); the 12° alternative likewise regressed. Neither
  shoulder weight smoothing nor dual-quaternion skinning is included.
- More sampled phases, body/garment self-collision, neighborhood edge and
  triangle deformation, arm silhouette, arm/cloth/hair interaction and
  actual full-speed motion are needed. Do not hide shoulder deformation,
  change source weights by fiat, lower gates or adopt merely on a useful
  still image. The foot-only solver and this arm-only experiment have not
  been combined. No additional assets or audio are involved.
- The isolated actual-bind regression evaluated 25 phase times and six
  unsupported/override cases (seven direct test cases passed read-only;
  not formal pytest collection or official CI).

## Optional diagnostic renderer

The comparison entry points reuse the old gait and same asset, scene,
lighting, pelvis, foot support, original upper-body solve and
wardrobe. Only arm subtree transforms/correctives differ. Capture same
scene, true 24/30 FPS, same fixed world camera, different output folders.
The camera wrapper uses the same static world coordinates as the isolated
weighted-foot preview (first orbit/elevation/distance; nominal
mid-duration travel Z, override both with the same
`MORPHSTAGE_PREVIEW_TARGET_Z`). It never animates camera, target or lens.

```bash
MORPHSTAGE_PREVIEW_VARIANT=baseline blender -b -P blender/preview_arm_walk.py -- scene24.json --out baseline-fixed
MORPHSTAGE_PREVIEW_VARIANT=arm MORPHSTAGE_PREVIEW_ARM_SPLAY=8 blender -b -P blender/preview_arm_walk.py -- scene24.json --out arm-fixed
```

An already available Blender bpy interpreter can invoke the same script
directly. Check `MORPHSTAGE_PREVIEW_FIXED_CAMERA` logs for exact same
camera/target/lens. This is a **diagnostic** to investigate remaining
deformation, not a release candidate. Do not merge it into production
until independently accepted after full geometry, motion and nonregression.
