# Fixed clear opening anchors: two finite-safe static shoulder lines; whole garment HOLD

Base [03029003](https://github.com/proofgauge/morphstage/commit/03029003710f7532993eec7cfe4ab1aaad4fc9be). Replay the exact archived previous probe, Git blob 1c2041468b60345198054a943fba972fc0fb7452. Same actual official GNM morph/idle .36 s, same lowest sampled neck .5 and both upper-arm .25 openings, same support polygons, same binary32 endpoints chosen by maximum world-up arm panel point and lateral neck point toward it. No endpoint movement, radius tuning, skin offset, parameter scan or new pattern. The three prior static opening loops reproduce exactly: finite candidate pairs 1,568/512/509, no below-8mm or threshold-band pairs, minimum exact distances 8.019961/8.019983/8.019981 mm. The previous straight shoulder connectors still cross the skin, distance 0. Historical source and releasable-shoulder interpretation unchanged (Metropolitan Museum of Art, [Koda 2003](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress), read 2026-12-25 JST). No source assets copied or historic seam measures invented.

## A single predeclared finite route method

The search plane is determined solely by the two fixed stored endpoints (chord direction) and world-up projected perpendicular to that chord. Define a graph with **one 8 mm grid spacing**, including both actual endpoints as their unchanged binary32 positions. The lateral extent is two cells beyond the chord; below-chord extent two cells; above it two cells beyond the highest actual skin face projected into the nearby chord corridor. This floating domain-size calculation only selects the finite search domain. It proves neither obstacle avoidance nor that no route exists outside the domain. All stored edges are tested in actual **3D**, not a 2D raster or endpoint-only clearance. Neighbour vectors: cardinal, diagonals and knight-like steps (16 directions). One graph for each shoulder; no alternate orientation or resolution run. Graph caps: 4,000 nodes, 48,000 edges, 256 lazy iterations, 30,000 exact narrow pairs, 60 seconds per side. If exceeded, unresolved HOLD.

Use exact dyadic binary32 coordinates and integer expanded AABB boxes against all **63,496** actual skin triangles. Outside a box or exact squared Euclidean AABB separation above the fixed 8.01 mm threshold band is a conservative reject; other candidate pairs require exact rational continuous segment-triangle distance (both VF directions, edge/edge, explicit segment/face intersection). Existing 8 mm gate and 0.01 mm unresolved band remain unchanged (equality to 8.01 is HOLD). Degenerate broad-phase candidate pairs also HOLD. If an edge fails, remove it; an endpoint is removed only if its exact point/triangle distance independently fails the gate. All accepted edges are continuously safe over their entire closed spatial line segments. No physical motion over time is implied.

The **lazy optimistic shortest-path** method starts with all graph edges, including unmeasured ones, as lower-bound possibilities. Compute a Dijkstra minimum with exact integer nanometre floors of the real segment lengths. Test each unknown edge on that route with the whole-body predicate; remove only those with a certified failure. Repeat on the same graph. An unmeasured edge is never an accepted edge. When a shortest optimistic route consists wholly of verified safe edges, its integer floor sum is a lower bound for the true minimum feasible length on that graph, and its ceiling sum is a feasible upper bound. Each edge interval differs by at most one nanometre. Unrelated untested edges can remain without invalidating the bound. The final assembled route is independently re-audited against all skin using the prior strict exact finite-distance checker, and exact line/line tests require no prohibited intersection with any opening (only the two designated shared endpoint contacts) or with itself. No graph optimum is asserted for a HOLD outcome.

Separately, obtain an actual **global material-length necessary bound** without assuming this graph is complete. For each noncoplanar exact intersection Q on the previously failing straight chord A–B at parameter t∈(0,1), any continuous path from A to B must meet the perpendicular-to-chord plane through Q. To stay at least 8 mm from this actual skin point, such crossing must be at least 8 mm from Q. Its path-length lower bound is

```
sqrt((t |B−A|)^2 + (8 mm)^2)
+ sqrt(((1−t) |B−A|)^2 + (8 mm)^2).
```

Take the strongest actual witness bound, exact sign/location and rational square-root intervals. Unlike the graph bound it applies to *all* continuous spatial routes obeying the skin-distance criterion between these chosen endpoints. It need not be tight. The verified path gives a global feasible **upper** length bound. No individual graph path proves the shortest unrestricted material length.

## Actual static fixed-anchor result

|Result|Left shoulder|Right shoulder|
|---|---:|---:|
|Grid nodes / edges|312 / 2,083|320 / 2,138|
|Direct chord of actual stored endpoints (mm)|261.338962|265.406896|
|Exact chord/skin crossing witnesses|2|2|
|Global unavoidable material length lower bound (mm)|262.960224|267.122122|
|Shortest graph length bracket (mm)|276.773786–276.773811|280.515128–280.515154|
|Candidate safe segments|25|26|
|All-skin exact final route candidate pairs|249|303|
|Below 8 mm / threshold band / unchecked|0 / 0 / 0|0 / 0 / 0|
|Minimum exact finite distance (mm)|8.396292|8.019016|
|Maximum superior height above chord (mm)|32.000041|32.000043|
|Nonallowed self/opening line crossings|0|0|

The graph shortest feasible length uncertainty is 25/26 nanometres. The unrestricted global optimum is honestly bracketed (necessary lower to feasible upper) by approximately 262.960–276.774 mm and 267.122–280.515 mm, respectively. The old 25 mm assumed join (ours) cannot span these endpoints. The earlier candidate based on a normal-offset body graph used 299.191/301.812 mm and failed finite clearance. This new construction is materially shorter for the fixed anchors while meeting the unchanged line gate. It is not a smooth seam or a material surface.

The lazy search examined 161/157 edges in 8/7 shortest-graph iterations; 49/44 edges and 58/54 incident nodes were rejected by an actual exact skin witness; 112/113 edges certified safe. Exact narrow pairs 526/553, squared AABB-distance rejects 186/177. Unmeasured edges 1,922/1,981 remain lower-bound possibilities or incident to removed nodes, not certified geometry. Final complete route checker examined 249/303 pairs independently, no degenerate pairs. The endpoint representations are exactly preserved; the minute difference from the prior reported binary64 endpoint chord is solely conversion to the binary32 geometry already used for contact.

**Joint simultaneous check:** the same two selected routes were replayed, with all route/opening aggregate measurements identical excluding elapsed times. All 650 cross-route exact segment pairs checked, minimum distance **174.376814 mm**, no intersect. Against the unchanged same-material lower, belt, and two sandals, all eight route/layer pairs have zero expanded candidates using the old 6 mm + 0.01 mm band. Lower seed and walk material rest arrays are byte-exact to the start of route work. Old lower 40 pins, true edge/face/total-area gates and its body/external pair tests still pass. No new upper cloth is used to claim these results.

## Conditional top-edge material information, not a pattern

For the exact previous equal-panel topology only, joining two equal top edges, the unjoined opening arcs sum to N+L+R; each shoulder join contributes one edge per panel. Thus necessary top-edge accounting for the **chosen** two feasible lines is W=(N+L+R)/2 + S_left+S_right. The actual stored line-loop length brackets are N 529.938757–529.938773 mm, L 459.959313–459.959329 mm, R 459.276256–459.276272 mm. Summing with the chosen graph lengths gives **1,281.876077–1,281.876152 mm** per equal top edge. This is material arclength accounting under the chosen topology, not the unrestricted minimum, not proof both panel arc allocations or waist closure fit, not an ancient textile measurement. Any full panel must still obey material area, edge lengths, sewing correspondence and finite surface contacts; those are HOLD.

The three largest remaining faults are (1) the certified line skeleton has no fabric surface area, so faces between these lines may still intersect skin or violate material dimensions; (2) true equal-panel layout, paired front/back arcs, side closure and gathering at the unchanged lower/waist have not been demonstrated; (3) no actual dressing-entry or temporal cloth response, damping/friction, walking knee contact or wind is validated. Keep the static line result separate from physical clothing.

## Verification and reproducibility

Blender 4.3.2 offline, one CPU thread, fixed official GNM weights SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353. Prior opening replay 28.667 s in final run, new route/assembly diagnostic **9.872 s**, exit 0. First identical route-run measured 9.214 s; follow-on run only added simultaneous exact line checks and conditional length accounting, without a different route proposal. 16 named independent mathematical controls passed, including the separately enumerated 16 tiny shortest-graph edge/node cases, exact 8 and 8.01 boundary HOLD, 8.02 clearance, endpoint-clear interior piercing, squared box reject, degenerate/resource HOLD, rational and irrational length brackets, exact crossing witness, permissible own-ring endpoint vs collinear overlap and self-cross negative controls. The prior continuous-section controls also remain as inherited. No added dependency.

```sh
python -B tools/probe_chiton_shoulder_route_controls.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/probe_chiton_shoulder_route.py
```

Run from the exact archived source tree (probe verifies the prior source and all inherited source blobs and weights). Aggregate evidence `docs/qa/chiton-shoulder-route-20261225.json`; no raw skin coordinates or rendered assets are stored. No main/default/runtime modification, no cloth geometry, loft, image, wind or motion trial. **Static boundary-line geometry only passes. Whole garment remains HOLD.**
