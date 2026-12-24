# Anatomy, cloth and motion acceptance (design, not implemented)

Owner's priorities, 2026-12-24:
1. The garment hem reacts when the knee pushes it, and the free hem follows with a short, natural delay.
2. Raising the arm must not lengthen the sleeve or make it spread sideways unnaturally.
3. The rear foot must not kick upward during ordinary walking.
Treat these as high-priority moving-picture acceptance gates, not as solved by a still contact sheet.

## Body and clothing are separate systems

Use the existing 64-control GNM approximation with explicit anatomical landmarks and joint limits. Do not claim clinical accuracy, tissue simulation, or equivalence to the full official GNM deformation rig. Evaluate the body kinematics before cloth: hip/knee/ankle and foot segments for locomotion; clavicle/scapular complex, shoulder, elbow and wrist for reach. Fix joint-axis and support/contact artifacts before trying to hide them with fabric. Check bilateral motion and body proportion extremes. No single shoulder-to-arm ratio describes all participants and angles.

- [Healthy human walking biomechanics dataset (Scientific Data, 2022)](https://www.nature.com/articles/s41597-022-01817-1): motion and force observations across experimentally varied walking conditions. Use matched speed/step length and normalized gait phase; treat participant variation as variation, not an error.
- [Multi-segment foot biomechanics dataset (Scientific Data, 2024)](https://www.nature.com/articles/s41597-024-04166-3): foot and ankle motion/contact in stance. Preserve legitimate heel rise and toe-off; do not suppress them to remove a visual kick.
- [Unconstrained overhead reaching, bone-fixed sensors (2009)](https://pubmed.ncbi.nlm.nih.gov/19395283/) and [scapular-plane elevation study (2012)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3377910/): scapular motion contributes variably over the arc; raising and lowering are distinct. A constant ratio is only an approximation.

These references guide tests; raw observation data have not been acquired or compared in this design step. Any future benchmark must retain its source, license, measurement conventions, speeds and actual observed distributions; no external dataset or plugin is required for the present CI.

## Gate A: knee contact and hem inertia

A continuous hanging cloth mesh is necessary for the classical garment, not a copy of two leg surfaces. Keep shoulder/waist attachment, consistent rest lengths and fabric-specific bending/shear separate from free hem motion. Resolve body contact and self-contact; the knee surface and cloth must not interpenetrate during contact. Free fabric should lag motion without maintaining intersection, then settle naturally under gravity/damping. Do not achieve the delay by just shifting the pose phase or drawing extra waves.

Primary simulation references: [Provot (1995), deformation constraints](https://graphicsinterface.org/proceedings/gi1995/gi1995-17/), [Macklin et al. (2016), XPBD](https://mmacklin.com/xpbd.pdf), [An implicit frictional contact solver for adaptive cloth simulation (2018)](https://doi.org/10.1145/3197517.3201308). They motivate strain constraint, time-step-aware compliance and contact/friction; they do not supply material constants for this particular costume.

Acceptance: in a fixed-camera side/three-quarter authentic-GNM walk and kneel motion, record knee surface, neighboring cloth vertices, free hem displacement, time of motion onset/peak and post-contact settling, max strain and penetration. Preserve existing non-penetration tolerances without treating a delay as permission to intersect. Check repeated cycles, no wind and matched wind, fixed simulation step, 24/30/60 fps playback, rewind/reseek and repeated time; agree at identical sampled times. Use contact-time marks and inspect actual moving frames; a single still is insufficient.

## Gate B: sleeve length and width on reach

Separate sleeve rest geometry from body shell selection. Respect shoulder/elbow/wrist chain, wrist opening and fingertip exclusion; a hand-weighted vertex must not become a long-sleeve vertex solely due to vertical coordinate. In a future independent sleeve mesh, measure shoulder-to-cuff material path, cross-section perpendicular to arm axis and local bending, not the projected screen length. A loose sleeve can naturally swing or fold; it must not grow or inflate like elastic.

Acceptance: compare lowered, intermediate and raised arms and lowering, with matched identity, explicit sleeve length and fabric. Record left/right rest vs posed material edge-length/arc-length ratios, cross-section width, shoulder attachment and cuff/wrist placement; enforce existing body/cloth collision and no new exposure introduced by geometry. Calibrate reasonable strain/width bands per material and topology before checking final candidate. Inspect identical front and side close-ups and actual frames. Do not claim anatomical muscle response merely because LBS produces a pose.

## Gate C: natural walking, no rear-foot snap

At a supported gait cycle use the hip/knee/ankle and heel/toe/MTP landmarks. A planted foot retains its ground constraint; the heel may rise during normal terminal stance followed by toe-off and swing. The rear-foot kick means unexpected excessive heel/toe lift, abrupt knee flexion or large vertical velocity/jerk, not all ordinary toe motion. Compare matched step speed against observational motion trajectories before setting quantitative bands; do not clamp the toe to the floor through swing.

Acceptance: actual front/side gait frames over multiple cycles at matched speed; phase-aligned hip/knee/ankle angles, heel/toe heights and vertical velocities, ground contact time and horizontal slip, swing clearance and continuity across loops. Test slow/normal/brisk walking separately from running and verify left/right and different proportions without weakening foot-plant/collision regressions. Inspect side view pacing, upper-body counter-motion, rear-foot lift and transition at toe-off.

## Delivery and adoption

Current stationary diagnostic and collision tests are necessary but do not demonstrate these three gates. Introduce the body/cloth changes in isolated candidates, with CPU-bounded fixed-step work and compatible Python/Studio behavior. Preserve explicit clothing presets, existing safe coverage and the old main until real official-asset tests and actual temporal imagery pass. Log failures, reference/measurement limitations and remaining anatomy/cloth approximation honestly. Motion validation should use silent visual evidence; no new audio or external assets are required.

Additional measured-fabric reference: [Coltraro and Borràs, tracking cloth deformation dataset](https://zenodo.org/records/14644526), version 1, 2025. The indexed record describes 120 dynamic motion-capture trials, four fabrics, different speeds and collision/impact situations. This is a useful separate material-response reference, not a measured chiton, dress or human knee. The raw files have not been acquired, calibrated or incorporated into CI. Preserve source and use rights if a later benchmark actually obtains the data. Compare a moving contactor and free edge with contact on/off (off only for a diagnostic control) and two speeds; distinguish immediate local contact from delayed free-edge response.

Initial CI observations are intentionally sparse: side-view hem samples at 60, 78, 98, 114, 120 ticks of a 120 Hz observation lattice, legacy walk leg/knee curves; three labeled arm poses; and matched old/new step-phase side snapshots plus dense foot-joint traces. The 2 m aperture is fixed while the camera follows the hips horizontally; these are not continuous movies or calibrated reference curves. No animation, clinical or full coverage acceptance follows from the collection tests alone.
