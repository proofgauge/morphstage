# Single source-triangle elevation candidate — physical improvement, still HOLD

This research candidate follows the hardened, independently tested continuous
Euclidean shaft-radius audit. The fixed 71-row actual sample had 34
continuous finite-radius failures from the prior dense prototype; 17 are
the old proximal failure rows that also have a proven mathematically
impossible fixed-arclength nearest-vertex proxy condition. This step targets
only those 17 actual first-exposed-radius contacts. The other 14 proximal
physical failures from previously discrete-pass paths and the three
middle-shaft failures stay unmodified.

Asset: actual local restored/calibrated official head pack SHA256
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
verified official Body4.0 weights pin; athletic morph idle t=0; Blender
4.3.2 actual 85-point explicit native dense POLY, 24,820 posed head/skin
triangles. No raw asset or cache distributed. The actual barycentric
root position must agree with the canonical source face/weights within
the existing **0.5µm** coordinate bound before and after this operation;
this is a mandatory external contract for the standalone continuous
audit as well. Source normals are derived from the actual posed
triangles, finite unit normals checked to numerical tolerance.
A root-plane sign error is still HOLD under the hardened true audit.

## Single geometry construction

For these 17 rows the previous Euclidean worst exposed-radius contact
occurred within the first stored segment, at the original 2r₀ boundary.
Because the proposed boundary projection lies strictly inside the actual
source triangle, its source-normal height is a meaningful physical
constraint (not the old nearest-vertex signed proxy). For source root
height g₀ and actual interpolated radius r(2r₀), require

    sin(theta) = (r(2r₀) + physical_guard + 1µm - g₀) / (2r₀).

The extra 1µm is a stricter geometric design margin; all old and
new contact test thresholds remain unchanged. The exact source root
stored coordinate and radius data never move or shrink. If the required
angle is not possible under the previous departure limit, or if the
projection is at the source triangle edge, the local hypothesis is HOLD.
A source-triangle plane is not assumed sufficient for adjacent facets;
the continuous finite-triangle proof is always repeated.

Keep the first stored link length and azimuth, turning the link in its
actual source-normal plane to the calculated elevation. Let the arc
coordinate be s. The offset vector is (new unit tangent − old unit tangent)
times B(s), where B(s)=s through the first stored link. After that link,
a single cubic Hermite function takes B and B' smoothly to zero at the
already-authored first interior source knot. Every original one of the
eight knots as well as all later dense vertices remains untouched.
No parameter scan, fallback or other repair method is used.

Hold if the old departure cap, 0.98–1.02 arc ratio, ≤12° extra dense
turn, aggregate turn, maximum displacement or non-collapsed segment
conditions fail. Additionally the minimum proximal three-point
curvature radius must exceed both ten shaft radii and half the old
proximal minimum curvature radius capped at 1mm. This is an authored
smoothness safeguard, not a universal biological hair property.
The original test root coordinate bound and fixed radius are retained;
a source storage rounding crossing is not silently rounded into PASS.

## Actual native readback and shape conditions

All 17 proposed changes passed the existing geometry bounds and the
extra curvature bound. Full native geometry and measured radius
readback of all 71 rows was byte-identical to the input to the exact
dense-poly object. Every root, every original knot, all 85 sampled
radii, and all dense vertices from original knot one onward are
unchanged. Maximum canonical root coordinate discrepancy 0.14403µm,
unchanged. The new angles and shape changes on the 17 are:

| Metric | measured |
|---|---|
| Existing actual source elevation | 10.479–27.968° |
| Calculated required elevation | 30.738–31.385° |
| Stored actual elevation after transition | 30.742–31.384° |
| First-link length change, max | 0.0375µm (float storage) |
| Final arc / original native arc | 1.0000164–1.0004663 |
| Max displacement over original shape | 0.1661mm |
| Maximum added local turn | 5.8273° |
| Original minimum proximal circle curvature radii across rows | 1.411–22.080mm |
| New minimum proximal circle curvature radii across rows | 1.545–13.674mm |
| Required conservative curvature minima | 0.706–1.000mm |

## Actual contact: measure exposed radius and complete disposition separately

Used the hardened exact-feature continuous Euclidean audit and explicit
native readback, not eight-knot ray tests or the proxy alone.

| Condition | 17 targeted before | 17 targeted after | 71 all before | 71 all after |
|---|---:|---:|---:|---:|
| Curves clear on exposed finite-radius criterion | 0 | **17** | 37 | **54** |
| Definite exposed finite-radius collision curves | 17 | **0** | 34 | **17** |
| Clear / uncertain / actual collided spans | 1408/0/20 | **1428/0/0** | 5914/1/42 | 5934/1/22 |
| Hardened continuous HOLD (radius, signed centre, source crossing, or uncertainty) | 17 | **8** | 57 | **48** |
| Source-root crossing or uncertain source status HOLD | 8 | 8 | 40 | 40 |
| Following-shaft centreline crossing rows | 0 | 0 | 3 | 3 |

Thus all 17 targeted finite-radius collisions actually cleared at the
original 2r boundary while the source root remains fixed. There is no
radius-only uncertainty on any targeted continuous span. However,
eight of those source-root coordinate representations still produce
a tiny actual outbound source-plane crossing and remain HOLD. Nine
targeted rows pass the independent hardened continuous centre-plus-
radius check. Neither fact grants permission to discard the old
proxy or change the canonical root representation without another
explicit engineering step.

Existing engineering gate totals reproduced separately:

| Original gate | before | after |
|---|---:|---:|
| Negative centre samples | 13 | 13 |
| Straight-segment crossing rays | 6 | 6 |
| Projected triangle radius events | 70 | 52 |
| Old nearest-normal proxy events | 61 | 53 |
| Bad original departure events | 0 | 0 |
| Failing rows (entire 71) | 20 | 20 |
| Targeted old-gate failing rows | 17 | 17 |

A fresh generalized nearest-plane Voronoi support certificate independently
checked all 17 post-change roots. The exact same old proxy incompatibility
at arclength 2r₀+1µm persists, deficit 49.564–281.194µm. This original
proxy veto is not waived just because a better physical radius result
has been demonstrated.

**Decision HOLD; no production adoption.** The single geometric
candidate demonstrably addresses the true exposed radius root departure
of these 17 specific rows. It is not a root-rounding repair, not an old
proxy fix, not a midshaft fix, not a full-groom proof, and not a visual or
motion acceptance. No full 120k further audit, main or PR18 changes,
paid dependencies or raw asset distribution.

Reproduce with `tests/diagnose_source_emergence.py` using the verified
private pack and Blender 4.3.2. The old gate and independent continuous
reason for HOLD remain in the actual entry point. Two synthetic geometry
groups also passed (single calculated angle, first link length/all knots/
midsegment unchanged, root/NaN/face-edge rejection). The actual result
above was measured once for this one family, not tuned after failures.
