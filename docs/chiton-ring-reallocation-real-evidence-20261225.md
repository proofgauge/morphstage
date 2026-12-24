# Actual cached-pose ring reallocation: bounded search NO-GO

Source `77d349805b19df9abc585c07841182444f113446`; read-only local CPython/NumPy with prepared environment (no new dependency or download). Pure-math pytest **3 passed**. The previously independently confirmed full/pre identical .55 s input/80 waist pins was loaded from local-only derived cache SHA-256 `480d2ddab3103ba9650ce1981594a323fb676d0118bd8e85206877db435c2005`, not uploaded. This report contains scalar metrics only.

One cached-pose search at **0.55s**, **14.310s** wall time. No candidate position file was emitted. Existing material reference, .92 structural minimum, 1.08 all-edge maximum stretch and 8 mm planar clearance were unchanged.

| Row | Tested | Edge pass | Clearance pass | Joint local candidates | Required perimeter m | Material circumference m | Least local violation |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1 | 1 | 1 | 1 | 1.258163 | 1.581930 | 0.00000 |
| 1 | 1 | 1 | 1 | 1 | 1.248516 | 1.650362 | 0.00000 |
| 2 | 641 | 612 | 641 | 612 | 1.260608 | 1.697117 | 0.00000 |
| 3 | 641 | 598 | 641 | 598 | 1.225727 | 1.756382 | 0.00000 |
| 4 | 641 | 565 | 641 | 565 | 1.201123 | 1.803628 | 0.00000 |
| 5 | 641 | 552 | 641 | 552 | 1.174689 | 1.825774 | 0.00000 |
| 6 | 641 | 543 | 641 | 543 | 1.159130 | 1.847123 | 0.00000 |
| 7 | 641 | 554 | 317 | 317 | 1.276862 | 1.868607 | 0.00000 |
| 8 | 641 | 532 | 178 | 178 | 1.395089 | 1.890235 | 0.00000 |
| 9 | 641 | 441 | 95 | 47 | 1.458717 | 1.914390 | 0.00000 |
| 10 | 641 | 348 | 21 | 0 | 1.502998 | 1.936419 | 0.000725769 |
| 11 | 641 | 250 | 0 | 0 | 1.619356 | 1.956369 | 0.00222690 |
| 12 | 481 | 196 | 0 | 0 | 1.926388 | 1.979124 | 0.00469322 |

Rows 10–12 had no simultaneous planar edge/clearance candidates. The inter-row DP (original longitudinal/shear/material links) was not reached. **Not adopted.** The required circumscribed perimeter is below original circumference for these rows, so this search does not establish an infeasible material envelope. In particular, fixed arc fraction samples can span polygon corners with chords whose signed support violates clearance while edge lengths meet limits; satisfying total perimeter alone is insufficient.

A possible next isolated diagnostic is a monotone boundary-station DP per ring: choose stations for the same material IDs with original edge chord lengths, signed body-section clearance and closure tested on every transition, keeping waist and Y unchanged. Only then try original inter-row link constraints, then actual sampled body/triangle clearance with waist, layers, coverage, hem and original material gates. No new topology, artificial rest-length expansion, or acceptance threshold reduction. The current conditional section result is not a true body-contact, cloth dynamics, rendering or production feasibility result. No human-cloth timing/lag improvement was measured.
