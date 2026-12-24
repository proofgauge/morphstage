# Blink fixed-fixture base parity: separate root balance from arithmetic order

**Diagnostic feasibility, production HOLD.** Main runtime
`6dbea3ac5936777a7155c223e513bf612f831d08` untouched. This is a
follow-up to the private exact 61-row cache contract
[`e74448e7c3293fde41121344e0cd16bb09b0d38b`](https://github.com/proofgauge/morphstage/tree/e74448e7c3293fde41121344e0cd16bb09b0d38b).
Actual Studio's default open-body array differed from the already
validated Python fixed-fixture open source, so its receipt was correctly
not accepted.

Use only the two already tested fixed source fixtures: athletic at
idle t=0 and both real eye axes 0/0, tall with height/limb_length=1
and both real +5/+3 eye axes at the same idle t=0. Zero actual baked
blink/other corrective weights; matched actor-specific ocular bind;
no geometry/cache application, time curve or render changes. The audit
includes one additional scalar-only neck comparison at t=.2 as a
negative control for extrapolating the fixed-time result. It does not
test a new moving-body or blink fixture.

Actual local source: main Python solver/LBS, preset and actual Studio
`load.ts`, `lbs.ts`, `engine.ts`, `life.ts`, Humanoid call site
Git blob hashes checked. Four local pack SHA-256 pinned, body 20,186,304
B SHA-256
`5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7`.
The Python athlete open result matches the independently rendered
root private source base byte-for-byte. Python 3.12.16, Node v24.24.0,
one BLAS thread. No new package or asset. Actual main functions are
used unmodified as controls; numerical alternatives exist only inside
the standalone diagnostic. Full arrays are compared through a local
child process pipe, only comparison counts/differences are printed.
No source arrays or cache payload uploaded.

## Root balance isolated using actual Python functions

Holding actor bind, local rotations and rest source exact, actual
Python pre-placement stand support root:
- Initial (0,0,0) m, same as Studio's actual initial root.
- Actual Python `balance_root` computes
  (-.0001078102941392, 0, .0012995342258364) m in *both* tested
  fixtures. Re-running the actual Python balance on unbalanced actual
  FK gives exactly the same float32 root. Main Studio's current
  pre-placement chain performs FK at initial root, then applies
  orientation/plant after LBS; there is no matching pre-FK balance
  operation in that chain.

Actual Python-only control (same actual rest and local pose, compare
actual FK/LBS before versus after balance):

| Fixture | Root-only changed float32 scalars / 111315 | Max absolute axis delta | Add shift afterwards: differing scalars/max delta |
|---|---:|---:|---:|
| Athletic | 74,210 | .0012995601 m | 20,515 / 1.1920929e-7 m |
| Tall | 74,210 | .0012995601 m | 21,023 / 1.1920929e-7 m |

So the principal translation-sized difference is genuinely the
balance step; a single post-hoc translation still does **not**
reconstruct the exact float32 body because FK and LBS round
intermediate values along the joint chain. The table compares within
Python to isolate balance from any engine arithmetic difference.

With the same root in both current engines there are still actual
native/rest/skin differences (from preceding audit, reproduced here):

| Main Studio actual vs Python reference | Athletic differing scalars | Tall differing scalars |
|---|---:|---:|
| actor bind | 0 | 0 |
| rest source, max delta 2.3841858e-7 m | 7,998 | 5,843 |
| unbalanced body vs actual Python unbalanced body | 23,366 | 22,472 |
| force actual Python root through native Studio FK/LBS | 28,710 | 28,190 |
| native Studio LBS with **identical actual Python** rest/bind/joints/rotations | 20,678 | 21,401 |

Native balanced-root FK joints differ in 21 scalars, max
5.9604645e-8 m in both fixtures; native unbalanced FK in 11 scalars.
Native rotations differ by one signed-zero bit athletic and five
scalars tall (max 5.9604645e-8). Forcing Python local Euler values
into native FK does not remove its arithmetic differences. The
actual whole current Studio pre-placement body still differs from
balanced Python by 80,640/80,759 scalars (max 1.29956/1.29957 mm)
as recorded in the previous audit.

## Arithmetic order tested against actual intermediate arrays

Actual Python geom sources are f32 NumPy arrays. The current Studio
expression `out[i] += delta[i] * w` computes product/add via double
precision JS Number, rounded on typed-array storage. Current native
Studio LBS similarly computes relative vector, dot products, weighting
and sum as Number; Python shapes intermediate arrays explicitly in f32.

Diagnostic rest accumulation in Node computes the actual expression
weights as f32, each product as f32, and each cumulative addition
as f32, in exact manifest order. No changes to the morph values or
source deltas. Actual rest mismatch 7998/5843 becomes **0/0**.

Actual Python `np.einsum("nij,nj->ni", M, rel)` intermediate
rotated vectors were inspected for every one of the four stored
skin-weight slots, using the real 37,105-vertex arrays, not a
synthetic multiplication test. Compare explicit float32 rounded
three products and two sums, versus alternate summation:

| Fixture/slot | Left-associated f32 differences | Right-associated f32 differences | Double product/sum differences |
|---|---:|---:|---:|
| Athletic 0 | 0 | 0 | 5698 |
| Athletic 1 | 0 | 0 | 2610 |
| Athletic 2 | 0 | 0 | 650 |
| Athletic 3 | 0 | 0 | 231 |
| Tall 0 | 0 | 805 | 6824 |
| Tall 1 | 0 | 0 | 2700 |
| Tall 2 | 0 | 0 | 655 |
| Tall 3 | 0 | 0 | 232 |

For example tall slot0 right-associated f32 max differs 1.8626451e-9 m,
double has differences up to 2.9802322e-8 m. The exact observed
ordinary triple product accumulation on these NumPy fixture arrays
is left-associated, not simply any f32 summation routine. The
diagnostic Node LBS replays actual f32 relative subtraction,
three f32 products and left-associated f32 sums, f32 translation,
weighting and accumulation in original stored four-slot order
(including zero-weight lanes). On identical actual Python
bind/rest/joint/rotation arrays both input fixtures give complete
body byte equality; native JS double gives the 20678/21401
differences above. This is A/B isolation against real inputs,
not a proposed global performance or portable math-kernel claim.

Diagnostic FK separately forms the three f32 Euler matrices then
performs Rz @ Ry @ Rx with f32 product/left sum, as Python's actual
Euler method; parent-child multiplication, difference of offset,
matrix-vector multiply and position addition explicitly preserve
this order. On the exact actual Python local Euler input the Node
diagnostic variant has zero joint and rotation byte differences
before and after root balance. On independently produced actual
Studio local input it also matches geometry in both fixtures;
no need to excuse a rotation mismatch by epsilon.

A limited diagnostic stand-balance routine mirrors the actual Python
mass order, float32 COM/support arithmetic and shift accumulation with
the original 0.35 factor. It receives actual unbalanced joints;
on native Studio FK inputs it still differs by one float32 root
component, max 1.9790605e-9 m. On actual Python or diagnostic
float32 FK inputs it computes bit-identical balanced root. This
specific fixture routine is **not** a generic implementation of
walking/kneeling/support dynamics.

## End-to-end fixed-time feasibility without borrowing Python pose arrays

One more isolated computation uses only each actual Studio pose,
its originally unbalanced root and actual source asset/morphs:
diagnostic rest32 -> diagnostic FK32 -> diagnostic stand balance32
-> diagnostic FK32 -> diagnostic LBS32. Python arrays are used
**only for comparisons and the separate identical-input control**,
never for this end-to-end output.

| Stage of independent diagnostic chain | Athletic bit differences | Tall bit differences |
|---|---:|---:|
| actor bind | 0 | 0 |
| rest | 0 | 0 |
| unbalanced diagnostic joints/rotations | 0/0 | 0/0 |
| calculated balanced root | 0 | 0 |
| balanced diagnostic joints/rotations | 0/0 | 0/0 |
| final 111,315 float32 posed body scalars | **0** | **0** |

No copied canonical body/transform, no epsilon, no delta application,
no changed actor eye/face geometry. Fixed-time byte parity is therefore
feasible using a separate explicitly ordered diagnostic computation in
this local toolchain. The *existing Studio runtime continues to produce
its different native arrays*. This discovery is neither a global
replacement of math/pose code nor proof of general browser/CPU math
parity; practical adoption would require a separate scoped contract and
regressions on all actual runtime scenes.

## Remaining exact identity and semantic difference

Both current engines' raw local Euler arrays differ by one scalar
bit, joint index 4 (neck) X: Python negative zero `0x80000000`,
Studio positive zero `0x00000000`. That bit does not cause numeric
geometry differences in the staged calculation, but the previously
issued receipt fingerprints **raw** exact local bytes along with
other pose data. It is not legitimate to mark that context equal,
erase the bit or accept a different source receipt by rounding.

Actual source reason is more important than zero representation:
Python `pose_idle` includes neck flex -0.6 * breath and
`apply_spine_coupling` adds a spine-driven neck flex term, whereas
the present Studio `poseIdle` and `applyAnatomy` omit them.
At idle t=0 these are zero in magnitude; in an independent same-actor,
same-clip scalar-only t=.2 diagnostic the actual post-coupling Python
neck flex is -0.4766541194 degrees and present Studio 0 degrees.
Thus even perfect arithmetic and balance are not semantic pose parity
away from this fixed snapshot.

A future opt-in canonical fixed-portrait evaluator could codify
all pose inputs and signed-zero handling **as a new validated context
version**, without changing normal live scenes. It would need to
produce the complete actual context key independently, not merely
borrow Python arrays or hash, verify exact source actor/pose and
output, reissue/revalidate new cache receipts under that context,
actual rendered geometry, and source-scope safety. Existing
receipt cannot be repurposed as an arithmetic proof. Arbitrary
time, dynamic actor/gaze, all Studio motion, continuous contact,
groom/garment coupling and real time scheduling remain unverified.
Do not silently select diagnostic arithmetic on ordinary scenes.

## Reproduce

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
python tools/diagnose_blink_cache_arithmetic_order.py \
  --runtime /path/to/main-6dbea-checkout \
  --asset-dir /approved/local/verified-eye-pivot-pack \
  --render-base /approved/local/independent-athletic-3-sample.npz
```

Uses only approved exact local files, no network, seeded simulation,
new policy, runtime modification, or raw file output. The independent
private render NPZ is a comparison witness only, not supplied as a
body input to diagnostic end-to-end calculation. The current cache
contract remains fail-closed on differing live runtime/context.

**Production HOLD.** The principal source mismatch is now separated
into root balance and numeric staging, with fixed-case diagnostic
geometry-byte feasibility proved. However live engine outputs and raw
context differ, and actual semantic pose divergence appears immediately
beyond fixed t=0. No existing default pose, artist output, cache file,
main or official asset/PR changed.
