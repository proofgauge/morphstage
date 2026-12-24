# Exact authored posture / twist visual comparison entry (HOLD)

Private actual GNM diagnostic, not captured human movement or accepted
natural gait. Two explicit comparisons use the same old verified runtime
asset filtered through the same hardened authored knee proxy scope.
No new pose/solver modification beyond earlier independent research.

- `--comparison height` (default): constant authored -50 mm pelvis
  height (prior scoped, original grid) vs reachable analytic pelvis
  height + verified fixed zero twist. This shows the real stand/posture
  difference, not solely a twist comparison.
- `--comparison twist`: identical reachable height grid selection vs
  fixed zero twist. Shows only the grid change and geometry consequences
  at equal height. Difference is small; inspect quantitative evidence
  in [authored-twist-grid-cause.md](authored-twist-grid-cause.md).
- Both use exact original 241 source **authored** times at 120 Hz,
  selecting 0,10,…,240 for 12 Hz, 25 paired instants including t=2 endpoint.
  Original route XZ, sole/world anchors, ankle goal path and floor intact.
  No local pose interpolation, post-skin planting, camera motion or
  timing change. Upper body neutral and feet flat; balance unknown.

## Actual dry-run 2026-12-25 JST

Verified official GNM 37,105-vertex topology and exact prior source
weights. All three versions × 25 instants yielded 75 actual full
weighted GNM meshes in memory (both comparisons reuse relevant meshes).
Both numerical benchmarks pass each; the gait still HOLD.
Time 90.11s CPU; no render in this run.

| Comparison | Root XZ difference max | Root Y difference | World ankle delta max | Max actual paired mesh point displacement |
|---|---:|---:|---:|---:|
| height | 0 | 18.517–55.012 mm | 2.263e−16 m | 129.493 mm |
| twist | 0 | 0 | 2.289e−16 m | 3.695 mm |

Matched fixed camera validation for all 25 pairs in both views:
- lower: eye (2.8,1.25,2.5), aim (0,.48,.125), orthographic width
  1.30 m at 840×960. Max absolute lower-region projection coordinates
  ~.53213 m and .52503 m; inside common frame.
- full: eye (2.8,1.55,2.5), aim (0,.88,.125), width 1.82 m at 840×960.
  Max full-body absolute projection ~.53930 m and .90602 m; inside
  common frame. Same camera, real floor .012, clay and real lighting
  within each pair. No hand-drawn shadows, raw data exports or scene edits.

## Local execution

With existing authorized upstream GNM source on PYTHONPATH and already
available bpy CPU environment:
```
python -B tests/render_authored_gait_comparison.py OLD_RUNTIME GNM_BODY_NPZ --comparison height --view lower
python -B tests/render_authored_gait_comparison.py OLD_RUNTIME GNM_BODY_NPZ --comparison height --view full --out-dir EMPTY_PRIVATE_PATH --threads 2
```
Choose `--comparison twist` for the equal-height isolated comparison;
`--ticks 0 120 140 240` for a small still set instead of all ticks.
Default dry run only computes actual meshes privately in memory and
prints aggregate metadata. With explicit empty output path outside the
repository, actual Cycles CPU PNGs named `000_old.png` / `000_new.png`
etc.; 16 samples, denoise off so CPU portable, no audio.
For a 2.0 s video use exactly 24 images 000–023 at 12 fps, and
leave prefix 024 as the separate exact t=2 endpoint diagnostic.
Do not turn this into a 25-frame 2 s claim or add music.

No raw pose/mesh, source capture, intermediate binary data or actual
render PNGs are published by this change. Independent render review still
required. Even though the initial static knee geometry and grid-spike
metrics improved, residual angular jerk, unchanged single-support proxy
failure, asymmetric terminal knee, neutral arms and flat feet mean the
physical/visual full-gait result remains **HOLD**.
