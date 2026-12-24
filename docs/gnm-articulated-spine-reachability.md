# Articulated spine next step — reachability only, not implementation

After the C1 field experiment failed on actual skin/cloth and length
preservation, a separate read-only sagittal reachability calculation
used the original verified Body 4.0 joint-aware pack (fd3324).
Preserve fitted identity bind; spine_1 position stays fixed (parent hips),
spine_2, spine_3, neck are successive children. No world-height field on
arm geometry. Each actual bind link keeps its x displacement and its
original yz length. Target neck translation is the old *neutral*
hard endpoint delta × current slider, added to the actual identity
neck position. Fix cumulative upper frame pitch to 0.28rad × slider.
Subtract rotated third link from target; solve remaining two fixed-length
links in the sagittal plane by the law of cosines. Do not clamp an
unreachable target. Both elbow branches are checked against current
spine ROM and continuity; the solution at zero must be native identity.

Six actual profiles (neutral/default/short-heavy/tall-feminine/
broad-muscular/athletic) at slider .04/.5/1 all had a reachable target
before authored pose composition. The neutral link lengths were
111.834, 95.257, 196.852mm. Candidate first branch local angles in
degrees (spine_1,2,3) were:
- neutral .04 (-1.818,4.924,-2.464), .5 (-4.662,22.714,-10.031),
  1 (0.789,23.900,-8.646)
- athletic .04 (-1.758,4.584,-2.185), .5 (-5.472,21.766,-8.272),
  1 (-1.676,23.801,-6.083)
- broad muscular .04 (-1.732,4.447,-2.073), .5 (-5.759,21.324,-7.543),
  1 (-2.546,23.541,-4.952).

The second branch routinely needs spine_2 negative around -19 to -38deg,
outside current limits. First branch is nominally within isolated ROM
but concentrates curvature into one joint and can violate ROM after
walk/raised/prayer composition. It is not a validated human slouch. A
less rigid target/upper frame optimization or distributed curvature
with explicit target residual may be more anatomically sensible.
Target position and orientation cannot be silently changed to hide an
infeasible constraint. Neither skin nor cloth nor posed eye clearance was
run for this new design. Keep identity morphs and posture distinct;
apply the new pose once and preserve actual fitted segment lengths.
The C1 failure remains recorded; no source or production changes.

Next meaningful experiment is bounded: neutral/default/short-heavy/
broad/athletic representative 0/.04/.5/1, actual ROM composition,
body and garment strict pair sets, matched root/foot and eye local
geometry, then independent actual views. It is deferred in favor of
the more independently proven eye-only optional endpoint experiment.
