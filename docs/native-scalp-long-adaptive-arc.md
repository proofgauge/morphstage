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

## Actual full new-pool proof for nominal .10m, idle t=0

Same real official head-restored/face-calibrated source pack SHA
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
new coverage sampling blob `1252b498e9137e3ad2f519e4aff73f4fd60bc5d6`,
storage-precision V5 contact helper. Short .035m athletic t=0 actual
guide paths, all points and radii byte-identical to the previous comb.

For .10m idle all 120,000 root positions, guide paths and root/tip
radii are byte-identical to the prior uniform-arc comb. Original guide
and all-child local-radius gate passed; guide arc .9999971–1.0000017.
Median control-path arc 93.437 → 94.041mm; full per-strand arc ratios
.996642–1.150083, zero outside [.90,1.18] (the previous fixed dense-root
experiment had minimum .91167). The three previous actual first-link
failures remain eliminated: two raw clear, one 0.797mm maximum correction.
The first 8,192 exact triangle/ray/radius-sample checks had seven problem
strands, all corrected and no shape/old proxy failure; max 3.144mm.
The whole 120,000-strand contact proof was then performed independently,
not inferred from the prefix:

| metric | old uniform .10m V5 | curvature-adaptive .10m V5 |
|---|---:|---:|
| initial problem strands | 547 | 63 |
| repaired paths | 544 | 63 |
| unresolved route count | 3 | 0 |
| remaining control/departure/root-ray/other-ray/radius-sample | 0/3/3/0/2 | 0/0/0/0/0 |
| changed old proxy / arc / kink failure | 0/0/0 | 0/0/0 |
| max displacement | 7.980mm | 5.064mm |
| actual triangle stage seconds | 544.85 | 211.19 |

This actual adaptive initial count included 3 control, 7 root departure,
11 root ray, 54 other ray and 67 local-radius-sample events (one strand
may have several events). All were corrected. Final corrected path arc
ratios relative to the uncorrected adaptive bundle .9999975–1.0000023;
all roots and all radii byte-exact through the correction. Original
all-control proxy was already clear and corrected controls rechecked.
Different concurrent CPU load prevents a matched performance guarantee.

This is an actual **one-pose** sampled contact PASS, no longer the
previous unresolved prefix/whole contact result. It is not a guarantee
of continuous finite-radius/smoothed curves, every motion frame, longer
hair, hair/hair, body/cloth collision, style, visual or commercial
acceptance. A natural tangent flow experiment must remain separate and
repeat real contact proof. Renderer/main remain untouched.
