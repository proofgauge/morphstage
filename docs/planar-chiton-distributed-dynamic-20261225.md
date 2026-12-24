# Distributed folds with the unchanged physical solver: dynamic NO-GO (2026-12-25)

The [same-width distributed fold initialization](planar-chiton-distributed-folds-20261225.md) passed all ten actual static gates. This separate controlled comparison replays the same static PASS exactly, then runs the **unchanged** original metric-bend solver with the new topology. Same official GNM pose, shape, material panel dimensions, mass, 40 reference cut points, true flat material, K500 N/m, D.00011968549 J, 1/120s and eight iterations, air drag/gravity and 2 m/s 40° pulse through .50 s. No global tangent projection (too costly) or local modified bend solver used in this branch's dynamic result. No coefficient tuning.

| Gate | .25 s shared prefix | .50 s zero | .50 s pulse |
|---|---:|---:|---:|
| Old proxy pokes | 0 | 0 | 0 |
| Old proxy source retention | 99.112% | 99.028% | 99.107% |
| True prior normal coverage | 8,348/8,388 (99.523%) | 8,336/8,388 (99.380%) | 8,140/8,388 (97.043%) |
| New visible old-covered view pixels | 0 | 5 | 0 |
| Actual body minimum signed sampled gap | 53.756 mm | 53.777 mm | 46.316 mm |
| Actual body/self/other triangle overlaps, all V/E/F, 8/6mm sampled margin, support error | all 0 | all 0 | all 0 |
| True edge ratio | **.864043–1.070077** | **.866382–1.039702** | **.859769–1.075716** |
| True compressed/extended edges | 22/0 | 20/0 | 50/0 |
| True face area ratio | **.875927–1.079769** | **.876375–1.054403** | **.860148–1.089416** |
| Total actual/reference area | 1.003538 | .999610 | 1.002032 |

Both 61 internal, 13 authored states: first material/extra-area failure step1, zero min/max .862400–1.072162, pulse .859749–1.075716; total compression events 1,513 zero/1,717 pulse, **no extension event**, versus previous sharp gather 2,346/2,487 compression and 86/116 extension events. But compression still violates .92 limit. Actual body/other projected contacts zero throughout. Prefix through .25 s state and velocity exact zero/pulse equality; hem mean wind-direction delta +23.781mm, hem RMS26.148mm after ramp. None of the acceptance limits was relaxed, no gait or full garment claim. New fold geometry significantly improves prior stretch/compression but does not solve material dynamics.

The complete .5s results are retained as a control for the independent local pair tangent solver. [Scalar evidence](planar-chiton-distributed-dynamic-results-20261225.json) contains all 26 authored frames, ten early internal records, three complete source/visual/contact checkpoints and two arm summaries. Actual coverage-raster in-memory hash `7f92077cf3dc8f07a368893a10628a35339f981fb174a6e37c2d88536a0a0a3e`. No raw mesh or image persisted externally. Actual CPU wall zero 140s, pulse170s under concurrent environment, not an intrinsic speed claim.

Reproduction: in exact fixed source fixture, `tools/diagnose_planar_chiton_distributed_dynamic.py` with `tools/diagnose_planar_chiton_distributed_folds.py` in the same directory. Original fixture and initial diagnostic blob verified; physical dynamic body executed in memory with identical checked initialization code in the read-only machine. Blender4.3.2 CPU/offline, no new deps, main/assets/workflow unchanged. Full test fails, static geometry remains independently useful, no dynamic production adoption.
