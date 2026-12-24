# Swept skin-pair index (diagnostic only)

Based on `8ed0878534025710f4eb0feb53829bd4fb3e769c`. The
self-contact continuation and all shape, contact, closure and motion gates
are unchanged. The optional `--index` replaces repeated broadphase
construction only; `--verify-index` compares the pair lists and same-frame
CPU times with the complete search. There is one shared strict segment /
triangle predicate, not an approximate second collision algorithm.

For the exact fixed actor and pose, the 17 raw and corrected phase keys
define per-vertex min/max envelopes with 0.25mm padding. Candidate pairs
are all nonadjacent source skin pairs with at least one eye-expression
movable face whose closed swept AABBs overlap. The same 4mm cell coverage,
oversized-box exact scan and canonical deduplication are used. The memory
allocation limit rejects the index and uses the original complete
broadphase; it does not silently truncate candidates.

For every query the actual coordinates of all source vertices must lie
inside the envelope. Otherwise the full original search is run. Inside
the envelope the current exact AABBs and unchanged strict segment /
triangle tests are applied to the candidate superset. This follows from
every actual vertex lying in its stored interval; every actual intersecting
pair must have overlapping swept AABBs. It does not prove continuous
swept collision between time samples. It is not an actor-independent
cache and does not establish quality for new pose, gaze or facial motion.

Initial real athletic prototype (semantic 138, scale 1, calibrated
official pack, fixed idle pose; read-only local executed exact measured
algorithm before common-predicate refactor):
- 248,821 index candidate pairs; index storage including bounds
  5,762,176 bytes; construction 5.806s under that CPU load.
- Original raw nine phase strict pair lists exactly equal (including
  337 at peak). All 61 final strict pair lists exactly equal. Explicit
  translated outside-envelope input used complete fallback and agreed.
- 203 actual indexed query calls, no unintended fallback. All original
  61 final shape/radial/self-contact/non-eye gates and motion metrics
  unchanged. Final projected cornea remained zero both eyes across the
  three tested angles.
- All 61 final coordinates rounded to float32, then tested, passed
  strict pair and separate determinant-sensitivity 1e-15 checks, shape,
  radial, and non-eye exact. Maximum radial deficit 2.3619e-8m
  (original tolerance 1e-7m). This is an actual numeric round-trip, not
  yet a check of every Blender-rendered mesh.
- Indexed query median/p95 .0871/.2913s; complete search on final frames
  median/p95 1.2077/3.2533s. These different query collections are not
  a strictly paired benchmark; no precise speedup multiplier claimed.
- Dense diagnostic phase processing median/p95 .2919/.7842s in this
  prototype. The earlier full broadphase run gave 2.077/3.278s under
  different CPU load; no realtime claim.

The new branch refactors the two entry points to use one exact predicate,
adds explicitly paired same-frame timing and a nonempty translated raw
fallback check in `--verify-index`. It remains a fixed-pose diagnostic.
The prior self-contact branch and its HOLD decision remain unchanged.

## Higher-resolution visibility sensitivity

The ordinary closure gate uses a 768px projection, not an all-resolution
guarantee. On the same athletic corrected peak the identical camera and
depth test were rerun with all projected pixel coordinates scaled by 2
and 4 (and the crop recomputed): 1536px at +15 degrees exposed one right
cornea pixel; 3072px at -15 degrees four left and +15 degrees six right
pixels (front both zero). These correspond to about .01890% and .02834%
of the projected cornea samples at 3072px, respectively. The original
resolution still returned zero in all three views. This demonstrates an
extremely small residual aperture, not an absolute closure proof.
The self-contact improvement stays, and the higher-resolution residual is
not hidden with opacity or renewed penetration.

## Exact refactored source verification

The common-predicate implementation in this branch was then executed from
the exact source read-back in memory, with the same local verified actual
pack and `--verify-index`; exit 0. The separate raw 9-phase comparisons
again gave identical lists (0, 0, 0, 0, 0, 7, 28, 75, 337). Translating
the raw closed geometry by 0.1m forced the envelope fallback and returned
the same nonempty list of 337 pairs, i.e. a positive fallback test.

The exact same 61 final phase coordinates were separately timed with each
query path in the same process. Every canonical list was equal.

| actual measured query | full search | envelope index | ratio |
| --- | ---: | ---: | ---: |
| median | 1.072060 s | .070072 s | 15.30x |
| p95 | 2.006885 s | .170273 s | 11.79x |

Build was 2.3855s under this run's CPU load; same 248,821 candidates and
5,762,176 bytes. 203 inside queries, zero unintended fallbacks. The
original 17-key/61-phase shape, radial, pair, visible-closure sample and
non-eye results, maximum adjustment and motion metrics were reproduced.
Per-phase full local diagnostic including initial/final indexed tests
was .211190s median, .752047s p95 (excluding the intentionally paired
reference verification). No realtime rendering throughput is claimed.

All 61 rounded float32 final coordinates passed strict pair, separate
1e-15 determinant-sensitivity, shape, radial and non-eye gates; maximum
radial deficit 2.36189e-8m. In addition, preview API requests at normalized
phases 0, .61, .83, .99 and 1 were independently rounded and checked via
`check_render_coordinates`: zero strict and sensitivity pairs, zero
shape violations, zero non-eye change, max radial deficit 2.36189e-8m.
This is the fixed actor's actual numeric preview, not generic face
animation/continuous contact or independently certified Blender mesh.
The high-resolution residual above remains and the production HOLD is
unchanged. This read-only execution evaluated the exact connector-read
source with local imports; no formal CI or main change occurred.
