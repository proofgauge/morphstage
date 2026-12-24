# Residual cases locked before further native correction

Parent `4a1f6e0e3ccafdd46e779604f7f9709015f88d32`; same exact 163 fixed stable-migration roots and actual 8-control, 85-evaluated-point native Catmull geometry. Reconstructed the previous one-pass 149-row tangent correction and its native readback exactly, then checked only the 14 previously unchanged rows plus the previously measured later-shaft residual row 610. Blender 4.3.2 single CPU thread, December 25 2026 JST, actual diagnostic exit 0. **No new candidate is run by this branch.** All 10 definite radius collision rows and 1 uncertain-only row are accounted for, plus 4 unchanged radius-clear rows. The full cohort was not rerun in this classification-only step. Source, legacy contact gate, root rounding, exact 2r exception and radius threshold stay unchanged.

## Classification (IDs and measured actual lengths, not another chosen sample)

| pool ID | class | 2r (µm) | first / second native link (µm) | note |
| --- | --- | ---: | ---: | --- |
| 131 | second | 59.686 | 54.787 / 55.681 | boundary −7.924µm finite clearance |
| 243 | second | 95.445 | 79.273 / 90.977 | boundary −8.674µm |
| 1537 | second | 56.211 | 47.564 / 21.904 | second link minimum at end (−18.369µm), 5 later proximal failures |
| 5265 | second | 96.302 | 83.540 / 96.520 | boundary −11.060µm |
| 6528 | second | 91.751 | 81.834 / 95.058 | boundary −8.930µm |
| 88320 | second | 74.716 | 48.927 / 47.045 | boundary −10.232µm, later link −2.358µm |
| 533 | **third**, not second | 78.096 | 45.921 / 21.156 | first two total 67.077µm; six proximal spans |
| 2013,4708 | source triangle edge | — | — | prior target plane projection crossed finite face |
| 610 | middle | — | — | four preserved actual interval-4 collisions at ~34.79–35.52mm |
| 115255 | uncertainty | 96.018 | 145.679 / 144.829 | first-link boundary −0.096474µm, within unchanged HOLD band |

All remaining radius clear unchanged IDs: 127, 1884, 4864, 73677.

Only **six** IDs have the 2r exposure strictly inside the second evaluated stored link with the same ±1µm applicability guard established for earlier independent second-link research. The originally reported seven “not first link” rows do not authorize a second-link rule on pool 533. Five second-link rows have a minimizing collision witness at the exact 2r boundary; 1537 needs separate verification of the boundary plane deficit because its span minimum occurs later. One subsequent second-link geometric test may apply only to these six IDs (and must separately refuse ineligible source plane geometry), not to source edge, third link, midpoint or uncertain-only rows. Preserve all HOLD evidence and all legacy/shape gates; no full-groom or visual acceptance.

Reference: exact per-row scalar results are `docs/native-ear-second-link-residual.json`; script `tests/diagnose_native_ear_second_link_residual.py`. No coordinates or source assets are stored.
