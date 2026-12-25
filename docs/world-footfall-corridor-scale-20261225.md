# World footfall corridor witness: 100/1,000-step CPU-scale evidence (2026-12-25)

**Pure-planner candidate; not a natural-gait, actual foot contact, skin, clothing, route-following animation, or production integration pass.** No real source motion, anatomy, timing, physical simulation, route settings or thresholds are changed. This is an independent branch from fixed `b33712c8facedd6fec6c865a086f899a95612d4a`; keep all previous real-human HOLD evidence. CPU-only measurement, no added package, no GPU claim.

## Fixed source and fixture

Before timing, the four local sources and existing fixture were verified by Git SHA against that exact base:

| Path | Blob |
|---|---|
| blender/lib/world_footfalls_prototype.py | 02684e1c59bed05cab9acfa89db61f6b7b331d08 |
| packages/studio/src/motion/worldFootfallsPrototype.ts | 43893d498a16c48285f769fa8b62a6085271b2ec |
| blender/lib/route_trajectory_prototype.py | adc3642beb476615c921bbec8e200dc4424acb3f |
| packages/studio/src/motion/routeTrajectoryPrototype.ts | 912ab6fee7a0348ade78704757ff89e0e6310529 |
| tests/fixtures/world_footfalls_v1.json | 4d5d2f0daa0667a098b2fe58d7f64cac2804a8d3 |

The two route sources and original tests are untouched. The known test fixture `rounded` supplies the same route and foot settings. For this authored benchmark only ("ours", not surveyed geography), each 4 m stop-to-stop block consists of two orthogonal line segments and one .65 m rounded 90° turn; adjacent blocks continue the same heading at the stopped waypoint, alternating directions and using the stated .125/.25 s holds. The enlarged workload has 10 or 100 such blocks (30/300 primitives), 100/1,000 movement events (10 per block), and 10/100 holds. Distances 40/400 m to roundoff and full route durations 59.75/596.75 s are identical between runtimes and variants. A preliminary .5 m version gave 90 events instead of 100; it was not timed as the selected fixture. The final .65 m route was selected before baseline/optimized comparison. No constraint tuning between measurements.

There is no obstacle graph/global search/A* in the existing ordered route prototype: this benchmark measures construction of its exact route, construction/validation of its bounded footfall event plan and random-access absolute-time sampling. It does **not** measure map search or actual actor/skinning/rendering. The marker is only a world-space planned sole reference, not a finite sole contact.

## Narrow change and exact arithmetic

Old landing checks computed every source-polyline segment distance, selected the minimum, then compared `minimum + margin > limit`. Old swing chord checks computed the maximum of those minima across every existing chord sample and added the exact existing half-spacing clearance. Both results are boolean. In a finite domain the inequality `min(d_i) + m <= L` is true iff at least one `d_i + m <= L` is true; the addition is monotone for finite IEEE floats and the comparison is unchanged. Likewise `max_j(min_i(d_ij)) + m <= L` requires that every sample has at least one passing witness. Use the exact existing projection/hypot/addition, not a squared-distance, rounded threshold, approximate index, or nearest-point output.

The private query helper tries the last *successful* segment first and then the rest in cyclic order. A failed query still tests every segment. The cache can never substitute for the predicate, and has no role in event scheduling, route time, returned anchor, yaw, phase, support, or seeks. No sample is removed and no early pass across samples occurs. Fallback to the original full-distance computation outside the conservative finite coordinate fast domain (or subclass); the extended-domain landing comparison keeps its original logical form, and the entire unsafe swing uses the original minimax. The finite guard is an optimization-domain condition only, not a new admissibility or collision tolerance. The normal `RouteTrajectory` constructor copies valid points and the existing planner builds synchronously; externally mutating that trajectory or monkeypatching it during a plan is outside its existing ordered-route contract.

An untimed, separate instrumented Python run counted projection-loop visits (not a timing run; only counter injection). The old counts are computed from the selected first-preference 10-event block schedules, two initial references, every landing, and every original chord sample; no failed candidate schedule precedes the chosen count.

| Events | Old complete projection checks | Candidate actual visits | Reduction factor |
|---|---:|---:|---:|
| 100 | 83,500 | 4,394 | 19.0× |
| 1,000 | 8,374,200 | 62,070 | 134.9× |

This is not an asymptotic worst-case improvement: adversarial/failed corridor queries can still require a full scan, and other parts of the planner still scan blocks or events. No new search structure, route mutation, tolerance or count cap.

## Measured CPU and wall-clock

Cloud Linux Python 3.12.16 and Node 24.24.0 with existing TypeScript dependency. Three fresh processes per variant and workload, alternating baseline/candidate within each repetition; shared machine had other work, so timing variation and JIT/CPU frequency are visible. Candidate code was loaded in memory from its exact proposed source (read-only filesystem); baseline loads the unchanged exact source. Measure route constructor, footfall constructor including original stance validation, and 1,002 absolute-time seeks separately. CPU time is Python process_time / Node whole-process user+system; wall time perf_counter / performance.now. No render or asset acquisition. All 24 measurements logged in the accompanying JSON. CPU in seconds, median [min,max].

| Runtime, move events | Footfall plan baseline | Footfall plan candidate | Median factor | Wall median old → new |
|---|---:|---:|---:|---:|
| Py 100 | .086875 [.083735,.155356] | .047260 [.024324,.063394] | 1.84× | .086869 → .047255 |
| Py 1,000 | 11.256478 [8.121977,11.560148] | .612186 [.363843,.697925] | 18.39× | 11.286997 → .612460 |
| TS 100 | .126373 [.068886,.175533] | .073365 [.065447,.127604] | 1.72× | .057155 → .046178 |
| TS 1,000 | .596909 [.525594,.845297] | .500676 [.471980,1.172033] | 1.19× | .461719 → .249324 |

The TS large-workload first candidate CPU was 1.172033 s versus .845297 s baseline, a real regression in that repetition despite the median improvement. The exact loop-count reduction is stronger evidence than noisy timings. Do not represent this as constant 135× total speedup. CPU remains the only measured path. Route generation and random seek method are unchanged; their recorded CPU medians (large case Py route .005113→.008443 s, seeks .078681→.061255; TS route .019448→.018404, seeks .119161→.108337) reflect measurement variability and are **not** claims of improvements to either.

Memory is process high-water RSS (KiB), including interpreter/compiler/JIT setup, not isolated allocations. Large-case baseline and candidate median plan peak Py 13,568→14,080 KiB, TS 131,220→128,352 KiB; start peaks Py 12,416→12,672, TS 123,284→116,832 KiB. Median within-process increase from pre-construction peak Py 1,152→1,408 KiB; TS 7,936→11,520 KiB. Thus there is no established memory reduction; the only retained candidate state is a route reference, finite-domain flag and prior successful segment index. On a shared computer these high-water figures should not be interpreted as precise allocations. No GPU timing.

## Exact event and lookup contract

Each repetition verifies all 100/1,000 event boundaries, absolute source station/landing/lift timing, alternating feet and exact references during stance and swing, unchanged double-support and swing intervals, all hold begin/middle/end world anchors and phase, clamping and reverse/repeat seek. Seed `0x5eed` chooses 1,000 deterministic absolute-millisecond instants plus both end points. Same-runtime raw canonical hashes compare full records and sample values without quantization. Cross-runtime canonical parity uses prior 1e−7 quantization, not raw float identity:

| Move events | Py & TS, old & candidate digest |
|---|---|
| 100 | 161a3b6b0cc36e8a0ca991f05aff5f230dedc10cae0dd94bbf6535799643305f |
| 1,000 | 3065443385d359042c7265294f03b0ca5dad58024f72f8ba69cecd98e142aa8e |

Within each runtime, all old/optimized unquantized hashes match exactly in all repetitions (JSON evidence). All six earlier shared parity fixture hashes are unchanged. Existing Pytest 13/13 actually ran on the candidate with in-memory source overlay; its original test file is unchanged. Three new Python direct differential checks passed (24,000 point/landing comparisons including adjacent representable float limits; 3,600 old/new complete swing checks; extreme-domain/subclass fallback). Independent actual TypeScript numerical oracle passed 24,000 point/landing, 3,600 swing, 54 fallback, all six fixed prior hashes and five prior fixture refusions. Full Studio TypeScript compiler API no-emit check used exactly the replaced in-memory source, one injection, zero diagnostics.

**Formal Studio Vitest remains blocked in this environment**, not passed: standard Vite config startup attempted to create a module temp file on the managed read-only filesystem; a second config-free in-memory loader attempt reached Vitest but could not create its required /tmp SSR cache, ran zero tests and loaded zero candidate modules. No filesystem workaround was used. Independent approved checkout/free CI must run real existing Vitest before selecting this for main. Existing thresholds, rejection messages, transaction budgets, raw reference shapes, route clock and public plan API are retained; no weaker validation is substituted.

## Reproduction (local checkout, no raw assets)

Run from repository root with the existing Python/Studio dev setup:
- `python -B tests/benchmark_world_footfalls_scale.py 10` or `100` (argument is blocks, not steps).
- `WORLD_BENCH_BLOCKS=10 node packages/studio/scripts/benchmark-world-footfalls-scale.cjs` or 100.
- `python -m pytest -q tests/test_world_footfalls_prototype.py tests/test_world_footfalls_corridor_witness.py`
- `node packages/studio/scripts/test-world-footfalls-corridor.cjs` (standalone numerical oracle, not Vitest).
- Existing Studio Vitest and typecheck on the approved checkout/CI.

The manual Node scripts transpile only the local tracked TypeScript modules using the already declared TypeScript dev dependency; the private predicate exports are appended only in test memory. No external code, user input script, network or new decoder/package. For a baseline comparison use the same two benchmark scripts against the fixed base planner source. Repeat separately per workload to make process RSS meaningful.

Worst remaining faults in order: (1) the route consists only of authored planar sole-reference events, not a validated heel/forefoot contact, anatomical step, body/cloth or a rendered natural gait; (2) no global path search, terrain, swept body, run-flight, GPU or live browser rendering evidence; (3) variable TS CPU and memory, worst-case projection scan and linear seeks remain. This candidate is strictly a pure planner improvement, separate from source 004 and from natural-gait research HOLD. No main change, paid services or formal merge. Approx. 10 minutes including fixture setup, three separate-process repetitions, verification, and this record.
