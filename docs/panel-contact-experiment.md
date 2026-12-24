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
