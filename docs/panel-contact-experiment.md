# Isolated simultaneous panel-contact repair

**Experiment, not adopted or a production caller.** The exact wind-only
candidate aa121832 was rejected by [run 51607092426](https://github.com/proofgauge/morphstage/actions/runs/51607092426):
its roman_toga / kneel / 0.36 s case had seven tunica-to-toga covered
samples beyond the unchanged threshold. Four other original cases passed.
The actual deterministic apparent force was
(.5126773715, .0107447719, .6109850407), and the separate same-time wind
test passed. This candidate never modifies that force or any old test.

In a read-only local lab at the later shape-only head bd97aae (not an
exact AA121 checkout), the same force was independently derived from the
exact saved wind module and injected into the unchanged local collider
on the same kneel scene. The final result had eleven covered-poke samples,
all nearest triangle 372; maximum signed layer error was +.001081 m.
A late outer lift had zero pokes but a buried triangle center (-.019157 m).
A following body-center repair gave zero body errors but six layer pokes;
the next lift/clear sequence ended with eleven. One implicated nearest
body normal had dot -0.559 with the horizontal spine-away direction.
These measurements establish a conflicting-contact problem on that lab
configuration, not exact parity of the seven and eleven counts.

The experimental repair keeps the old body nearest-normal and covering
queries. It considers a bounded one-ring patch of the originally offending
panel triangles and vertices. For both body and layer contacts use a
linearized row n dot sum(b_i * delta_i) >= required, where b_i is the
body-vertex weight, centroid one-third, or covering-point barycentric
weight. The body and cover rows act on the SAME unknown displacements.
Gauss-Seidel projections propose steps; all full nonlinear sampled gates
are recomputed after each bounded trial. No source IDs, triangles, or
contact samples are removed to obtain a pass.

A step may move at most 8 mm and the cumulative displacement is at most
35 mm per vertex; original edge lengths may change by at most +/-8%, and
no new flipped or degenerate triangle is accepted. The active patch is
bounded, and total iterations are bounded. If the merit does not improve,
the input is returned byte-identically with failure; no partial solution
is delivered. These are experimental geometry-control bounds, not a
calibrated drape/material parameter or change to any old threshold.

Run explicitly after the standard official asset preparation:
`python -m pytest tests/diagnose_panel_contact.py -q -s`.
Require the original failing case, both actual sampled body and layer
gates, all full scene body/garment and front-raster gates, plus >=95%
retained actual front and side outer-mask coverage. The tiny independent
half-space intersection oracle also checks contradictory contact
requirements are NOT declared feasible. The normal test suite and
production solver are not changed. A successful local diagnostic cannot
justify adoption until all original scenarios and Python/Studio parity
are verified; a failed probe requires further work rather than changed
thresholds.

Route-following relative wind is a later separate integration. It must
derive world velocity from the same deterministic route/time sample
used by animation, combine fixed wind and relative velocity in consistent
coordinates, and feed fabric-specific mass/bend/damping to persistent
time-stepped cloth/contacts. This local static contact experiment neither
implements a route nor claims physical simulated flutter.

## First local simultaneous-repair outcome (not accepted)

The read-only analytical row oracle met the independent intersection
(.006,.0045,0), with approximately 6.14e-9 m linear residual. Contradictory
rows retained .012 m infeasibility; they were not classified as success.

The later-shape lab bd97aae with the exact aa121-derived force repeated
eleven initial pokes, zero body errors. The existing solver took 466.08 s;
the isolated local repair took 55.60 s. It selected a 12-vertex patch. One
half-step of at most 4 mm reduced the positive old-gate residual merit
.0025220 -> .0023854 m and worst positive layer error .00108076 ->
.00105002 m, but left eleven pokes. The bounded solver then found no
improving admissible step and returned the original array byte-identically.
No final raster/coverage pass was attempted, and there is no acceptance.
This was a local diagnostic using the later geometry with the fixed
AA121 force, not execution of the complete branch CI or a production
runtime change.

Retain the exact failed candidate rather than increasing a movement or
strain allowance. A next hypothesis is to project signed edge-length
constraints together with the contact rows rather than only rejecting
strain afterward. Preserve actual already-valid local clearance when
linearizing neighbouring nonoffending rows, while targeting nominal
clearance for offending contacts and rechecking all unchanged full-panel
oracles. The current result does not establish that this correction is
feasible, nor that the deterministic wind can be adopted.

## Cached pair-only edge/contact experiments (both rejected)

An authorized local-only derived cache was prepared by the project
owner's assistant from the same later-shape lab bd97aae and fixed PR9
apparent-force case. Its metadata, official asset identity and all array
hashes were checked before the experiments; no raw asset, cache file,
pose arrays or geometry are published here. The unchanged pair oracles
returned eleven tunica/toga pokes, zero body vertex and triangle-center
errors. Full scene/raster checks are still independent required gates.

The signed edge half-space and valid-clearance helper oracles passed in
read-only Python: a .112 m one-endpoint edge shortened to .108 m, a
.090 m edge extended to .092 m, equal mobile endpoints shared correction,
contradictory length/contact rows retained nonzero residual, and known
valid signed clearance targets were preserved. These are analytical tests,
not an actual garment pass.

The first integration of edge rows and strict original-vs-current nearest
signed comparisons (c103455) did not converge. It took 48.4 s. The 12
vertex patch had 1003 rows. A half-step would reduce eleven pokes to ten,
with body errors still zero, but the strict valid-clearance comparison
rejected it. Some nearest covering signed values changed by 90.5 mm at a
4 mm step and by 39.0 mm even at a 1 mm step; a nearest-triangle change can
make that comparison a different contact. No proposal was delivered.

The subsequent fixed-correspondence experiment (0372ec5) retains the
original material barycentric point and original contact normal for each
existing valid contact row (rather than comparing unrelated nearest
triangles). It also rechecks the unchanged full nearest body and covering
queries, projects original material edge limits, restricts movement and
shape as before, and rejects lost near valid coverage. Current failing
contacts still target the nominal clearances; the previous material rows
and current prospective rows act on the same displacement vector.

That experiment also failed (110.8 s) on the same exact cache. The initial
12-vertex patch had 896 prior material rows. One 4 mm bounded step reduced
11 to 10 pokes, merit .0025220 to .0022289 m and worst positive layer
error .00108076 to .00102256 m; body vertex/center errors were still zero.
Prior material row residual decreased from .00049220 to .00030103 m;
33 originally covered near samples switched nearest triangles, with
no near valid coverage loss. The next full step violated the nonlinear
shape bound, and reduced steps increased the old poke residual (ten or
eleven pokes, max +.003149 to +.003193 m). The solve had 1728 rows and
returned the original cached input byte-identically with an explicit
nonconvergence result.

Neither cached experiment passed the old pair gate. No complete scene,
front raster, final coverage or production wind admission is claimed.
Preserve the original zero-poke acceptance gate and movement/strain bounds.
This data suggests the local patch may need a different feasible
deformation or preconditioner; there is no justification for adopting the
failed wind or iterating the same mutually conflicting projections blindly.
