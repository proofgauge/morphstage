# Actual legacy wardrobe regression evidence (in progress, HOLD)

Independent result log for the authored knee-scope candidate
[72bd26fa](https://github.com/proofgauge/morphstage/commit/72bd26fa4a61439a641b53ce508f441f55f90cb8)
and byte-identical numeric-domain hardening
[cd848e5e](https://github.com/proofgauge/morphstage/commit/cd848e5e62f92924a4613a13973d761a01ee55f8).
The same actual old GNM runtime pack and same official pinned source;
the candidate differs only in the two authored knee corrective arrays.
The hardening re-evaluation established all 10 output corrective arrays
and both geometry support vectors byte-identical with the tested scope
candidate. No raw asset or runtime pack changed on disk.

The exact existing `tests/test_cloth_collision.py` three test functions
are invoked with old then scoped pack via existing character asset
cache in memory, clean initial wind/plant state per pack, unchanged
garment evaluator and every original assertion. Single CPU thread;
concurrent load makes these elapsed timings non-benchmark values.
The legacy tests were not weakened or skipped. Pose/plant original
pytest result 15/15, collision-convergence original pytest 25/25;
scope new tests and regression details at the referenced commits.
Manual test-function runner cannot directly call parametrized plant
tests without arguments; this runner issue was resolved by actual
pytest -s execution of all motion/plant tests (15/15).

Observed execution results so far (2026-12-25 JST):

| Existing test function | Old actual pack | Scoped actual pack |
|---|---:|---:|
| test_garments_stay_outside_the_body_across_poses_wind_and_morphs (11 cases) | PASS, 1145.724s | **PASS, 1070.971s** |
| test_outer_coats_and_drapes_stay_outside_inner_garments (5 cases) | PASS, 1373.461s | executing, no outcome yet |
| test_unclad_figure_has_no_garment_layers (1 case) | PASS, 1.008s | pending |

Old 17/17 cases; scoped candidate first 11/11 cases complete;
remaining 6 pending. Candidate full wardrobe result is **not** complete.
Actual old/new branch context is preserved while the long-running
process executes. Once results finish, separate evidence will state
the exact outcome. No adoption, visual cloth/natural gait or main
merge claim. All original numerical limits and evidence retained.
