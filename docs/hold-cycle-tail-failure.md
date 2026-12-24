# Fixed synthetic DS-tail source-pitch fit: bounded failure

Original whole-cycle exact NO-GO
`2f61a486345ee4c39e57bb345fbb1599b6d5bbf0` is unchanged and retained.
Its sole 2941 ROM infeasible frame is the tail of a **hypothetical**
left support extension, not measured source contact. This branch
attempted one explicitly authorized source-relative pitch fit under
unchanged fixed source pelvis XYZ/time/stride, simulated DS schedule,
initial source-derived support anchor, no-slip actual convex hull,
knee axis and existing hip/knee/ankle ROM. No source data change,
new source, main, toe ROM, render or body path.

Predeclared source pitch departure search from 0 to 10 degrees
reduction, inclusively at .25° increments. Same angle/time source
values before actual source estimated late toe interval endpoint
2919; if terminal feasible, a C2 quintic taper over 2919–2941 would
fit departure without a phase change. Require source observed
angle extent, exact rolling geometry and all source ticks. The
terminal rigid end position from same initial anchor is computed
by the analytic angle path, not an ankle adjustment or after-skin
translation. The first exact existing 1° twist grid candidate
would trigger one full-cycle reevaluation, no DS timing search.

Actual official 004 / verified neutral GNM terminal2941 measured:
**41/41 reach, 0/41 angle-grid ROM candidates.** Independently inspect
continuous analytic hip/ankle twist inequalities at all 41 already
evaluated terminal pitch options: **0/41 continuous feasible intervals,
0/41 exact ROM decoder candidates**. At zero pitch departure unique
knee25.728838°, at 10° reduction knee0.210583°. No terminal fit was
selected, no taper applied, no omitted bad frame, no full cycle
skinning or wrapped motion. Event rejected, simulated cycle still
unknown in that interval. Exact result kept without further
fixed DS search. Finite sampled pitch values with continuous twist
audits are not a proof for all continuous pitch or support placements.

This failure is **not** justification for broadening the ROM or
inventing a source touch time. Source prototype still has unknown
true support intervals, absent target toe ROM and a rigid toe
hypothesis. Move to explicit uncertainty contact contract and native
toe mapping; distinguish kinematic marker estimates from forces.

Local actual diagnostic reproduction:
```sh
python -B tests/diagnose_hold_cycle_geometry.py --fit-ds-tail /private/local/Walk_Random_Take_004.bvh /private/local/verified_gnm_pack
```

Original no-flag whole-cycle NO-GO remains independently reproducible.
No raw data or target arrays uploaded. Local-only scalar actual
results; no adoption. No further search of this fixed DS setup.
