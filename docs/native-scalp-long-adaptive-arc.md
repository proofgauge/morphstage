# Curvature-adaptive native arc sampling — HOLD experiment

The prior fixed dense-root experiment resolved the three former long-root
path failures, but introduced longer chord errors elsewhere and failed
another two routes in a prefix. This separate experiment retains one
near-root knot (nominal 3.5 mm at .10m), root and tip, then allocates the
remaining native knots at the largest actual guide polyline chord error
in the current segment partition. Candidate knots come from the genuine
interior guide path before the shortened tip. The interpolation remains
deterministic per strand, with a smooth nominal-length transition from
the original uniform short sampling. Physical radius taper follows each
strand's new arc parameter. Keeps eight real native control points and
full strand count, root/guide paths and existing strict contact gates.

Two local synthetic tests passed: exact original short parameter storage;
individual sharp bends at different positions captured by the adaptive
knots, lower synthetic chord error versus uniform samples and retained
root/first-knot/tip. Actual long groom, all-control arc length distribution,
prior failed rows and whole contact proof remain unverified. The
geometric simplification metric by itself does not prove external contact,
continuous finite-radius curves, real style or dynamics. No renderer,
main, asset, dependency or CI change.
