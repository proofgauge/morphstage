# Necessary-region union: single follow-up remains HOLD

2026-12-25 JST. Same real ordered Greek chiton frame and same 18
skin-witnessed supporting half-spaces, same local edge and area
no-worsened reference strain constraints, same 8/6-mm physical
checks, same old body and every other garment. Based on the
[whole graph lower bound](knee-material-graph-region.md), not a
new force or an enlarged garment pattern. There was no waist
contradiction in the graph test, so exactly one trial was
permitted: free the connected union of the original 19-row chart
with the 28 necessary rows (16 additional rows, 35 total).
The original upper 40 waist rows, lower 40 hem rows and all
other outside rows remain fixed exactly (485 protected rows).

No second region, no iterative widening and no optimization of
fabric behavior. The graph measurement and original one-ring
rejection remain separate artifacts.

## Graph bound is necessary but not sufficient

On the actual 35-row domain, all individually necessary rows are
free. The strongest old fixed-boundary reach shortage no longer
applies, because row 311 has been freed. Recomputing each supporting
half-space's forced reach from every remaining fixed row gives
zero contradictions. The tightest observed path bound is face 614,
source row 308 to fixed row 316:

- Normal reach requested from the fixed endpoint: 478.993246 mm.
- Sum of permitted maximum material edge lengths: 481.980965 mm.
- Raw shortage: **−2.987719 mm** (therefore *no* contradiction
  in this separate necessary inequality).

This does not satisfy the material constraints simultaneously. In
the unchanged phase-I optimization, the 19-row vs the 35-row
candidate's unmet contact-support slack is
104.122602→103.997634 mm, an improvement of only **0.124967 mm**.
The optimizer finishes its own objective at 43 iterations and
cannot certify a zero-slack point. It does not supply a global
proof of infeasibility. The 35-row region has 131 incident edges
and 97 potentially affected triangular faces. Maximum displacement
is 49.133744 mm.

## Exact independent finite-geometry audit

| Gate | Actual old | Failed expanded iterate | Introduced |
|---|---:|---:|---:|
| Target right-knee <8-mm triangle pairs | 169 | 140 | 65 |
| Target right-knee strict crossing pairs | 63 | 47 | 30 |
| All affected cloth vs full body <8-mm pairs | 207 | 215 | 109 |
| All affected cloth vs full skin strict crossing pairs | 80 | 82 | 61 |
| Affected cloth strict self-crossing pairs | 13 | 13 | 1 |
| Other garment layer <6-mm or strict-cross pairs on affected region | 0 | 0 | 0 |
| Reversed triangles | — | 0 | 0 |

Actual minimum target gap remains zero. The existing signed
material sample test checks 321 positions, introduces two new
deficits and one inward witness. Exact final hem perimeter is
identical (1957.234753 mm); original rest pattern unmodified.
Nevertheless a posed material meridian changes by 42.397466 mm.
The local previously-extreme edge ratio remains 3.922247 after
reducing from 4.332066; this is not realistic cloth stretch.
Global aggregate p95 log strain stays near .00965235 and
the maximum decreases; this cannot excuse new intersections.
The post-float32 edge and face area log-strain increases also
exceed the stricter individual 1e-5 tolerance
(1.04643e-5, 1.03283e-5). No rounding gate is loosened.

**HOLD.** The mandatory release test removed one demonstrable
fixed-boundary contradiction, but the same finite contact problem
has not become feasible. This specific single solve fails the
existing physical gates decisively. It is not reasonable to
claim global impossibility for the whole tunic/chiton, based on
one conservative half-space construction and nonlinear trial.
The material graph lower bound applies to this model, not to
all real cloth. A validated finite contact formulation (VF/EE
and eventually continuous paths), authentic rest chart and
material-dependent strain/bending/friction constraints remain
prerequisites. No delay, compensating wind or enlarged pattern
was added, and no render is produced for the failed candidate.

## Reproduce same single candidate

```sh
python tools/measure_knee_material_graph.py
python tools/probe_knee_graph_union.py  # explicit HOLD
```

Use the existing local verified pack and the already-installed
diagnostic numerical environment. The second tool runs the
same original ebdc solver and independent pair gates by changing
only the allowed vertex domain. If the lower-bound union had
been disconnected or demanded a fixed waist/hem row, it would
stop without proposing another region. See
[actual evidence](qa/knee-material-union-rejection.json).
