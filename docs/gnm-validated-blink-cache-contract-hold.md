# Exact offline blink cache: narrowly scoped contract, production HOLD

The previously reviewed optical-pivot blink geometry passes in two
numerical fixed fixtures (athletic gaze 0/0 and tall gaze +5/+3).
The athletic open/mid/closed samples additionally have independently
rendered Blender geometry with exact readback and observed closure.
This proposal does not make either a natural timed animation, general
background blink, arbitrary actor/pose/gaze, or Studio-ready feature.
No runtime, asset pack, animation, or current default is changed.

## Current runtime: actual source parity is a concrete blocker

Main `6dbea3ac5936777a7155c223e513bf612f831d08`.
[Previous fixed athletic proof](https://github.com/proofgauge/morphstage/tree/71509212486e8319d1362899855afb8dcd622273)
and
[previous tall proof](https://github.com/proofgauge/morphstage/tree/f1dbd2df12fdd8685134886cf22da4120008228b).
Official current local ocular pivot pack `body.bin` 20,186,304 bytes,
SHA-256 `5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7`.
The diagnostic `tools/diagnose_blink_cache_base_parity.py` verifies
actual local main runtime versions, preset, four pack files and
compares current Python and Studio code paths. Node invokes the real
`gnm/load.ts`, `gnm/lbs.ts`, `motion/engine.ts`, `motion/life.ts`;
the actual Humanoid call site blob is also checked. Node reads only
approved local pack via a restricted local fixture fetch. All raw
arrays travel only through local process stdin/stdout; aggregate
hashes and differences only are logged.

Python recomputes the actual pre-placement open body of both fixtures,
fixed explicit eye axes after life evaluation. Athletic's base exactly
equals the independent renderer's private 37,105 x 3 float32 base
(SHA-256 `23af18dfc4d1536fd2f43637fc98df574e78aebf4305c34652d208ac157345a0`).
Current actual Studio pre-placement arrays differ:

| Fixture | Bind differing f32 scalars | Rest differing scalars | Body differing scalars | Body max absolute axis delta |
|---|---:|---:|---:|---:|
| Athletic 0/0 | 0 | 7,998 | 80,640 / 111,315 | .001299560 m |
| Tall +5/+3 | 0 | 5,843 | 80,759 / 111,315 | .001299575 m |

Both compute the same zero blink and other corrective weights. Local
Euler arrays have one bit sign difference at numeric zero; actual
posed rotations have one signed-zero difference athletic/five
differing float32 entries tall. Python uses balanced root
(-.0001078103, 0, .0012995342) m; actual Studio pre-placement root
is (0,0,0). This is a real code-path difference, not a camera setting.

Controlled isolation of the mismatch, not a proposed runtime fix:

| Fixture | Force Python root in Studio, differing scalars/max abs m | Give exact Python rest/bind/joints/rotations to Studio LBS, differing scalars/max abs m |
|---|---:|---:|
| Athletic | 28,710 / 3.5762787e-7 | 20,678 / 2.3841858e-7 |
| Tall | 28,190 / 3.5762787e-7 | 21,401 / 2.3841858e-7 |

Thus even identical source eye bind, root or LBS input arrays are
insufficient for cross-engine output byte parity in current code.
Float arithmetic ordering differs, and neither a translation trick
nor a permissive equality epsilon establishes the exact proven
skin/cornea contact geometry. Tiny post-root differences have not
been asserted to cause a real collision, but must **not** be stamped
as the already validated base. No attempt to change global LBS,
balance or motion logic in this task.

Current Studio cannot safely accept the same Python-validated cache
as its live Humanoid frame. A future legal separate embodiment could
be a specifically verified canonical fixed-pose viewer, but not
silently overwriting only part of a differing live Studio actor.
Alternatives are separate engine-bound offline caches each with
the full 61 actual-engine geometry gates and actual rendered
inspection, or a much broader deterministic pose/skin arithmetic
parity project with full regression evidence. Neither is accepted here.

## Minimal opt-in contract under research

The geometry is an **offline fixed fixture** sampled at only 61
normalized closure ordinals, 0..60 corresponding to the existing
0..1 phase samples. The ordinal is not time, FPS, physical speed, or
a parameter to interpolate. No interpolation, clamping, nearest-key
selection, gesture synthesis, or timing curve is accepted. Opening
as a reversed index series and natural temporal dynamics require
separate independent gates; simply choosing the reverse order is
not physiological validation.

This contract is intentionally for one exact posed source and one
authorized local issuer. Future explicit cache-enabled render modes
must pin the actual actor/pose/source; ordinary existing runtime is
not changed or implicitly equipped with a valid blink.

### Exact identities and provenance

A trustworthy local issuer must first verify:
- official GNM weight, decoder and license/source revision; numerical
  body.bin, body.json, parts.bin, rig.json hashes; exact mask/part/
  topology/source ordering; official actual eye-only bind endpoints;
- exact geometry solver and diagnostic source version, security limits,
  original 61 strict/sensitive skin/shape/relative cornea/rounded
  and original 9-phase visibility/18-sample peak gates;
- exact actor instance/fixture identifier; *all* normalized morphs
  by official manifest order, their actual binary input numbers;
  exact pose time/clip/fixed gaze of **both eyes** after ROM, actual
  corrective weights (legacy blink zero), rest, actor bind, actual
  FK matrices/joints and posed open base before placement, root and
  orientation convention, exact source support indices.
- Explicitly define what is not supported: another time, body or
  face pose, other expression, random/automatic gaze, different
  clothing/head-contact state, facial groom collision, profile,
  body/manifest version, support, source topology, scale or coordinate
  space. This proposal supports only the tested private portrait
  fixture; root visual comparison hid hair/beard, no groom collision
  scope. Do not infer authorization from an actor display label.

The caller computes hashes from its actual source arrays, not a
user-supplied actor name, morph fingerprint or hash string. In the
prototype, the canonical context is SHA-256 over a fixed
domain-separation prefix and a length-prefixed ordered sequence of
ASCII field names and original canonical little-endian bytes with
explicit dimensions: complete morph vector f64, all actual non-blink
and blink correctives f64, source/order/code hashes, actual
root, orient, bind, local Euler, posed joints, rotations, rest and
base f32, official source support u32. Exact signed zeros and
numeric input are retained, not rounded to tolerance. No alternate
runtime basis or extrapolation. The local proof records which
engine snapshot it covers before applying the cache.

A future real integration must derive its *own* identity from exact
actual runtime geometry independently, then reject on mismatch.
Passing a Python-produced digest as Studio's claimed context without
measuring Studio geometry is not parity. A cached frame is not a
license to reuse a different non-target shape.

### Absolute cache rows, not chained deltas

Prototype format (only fixed GNM Body 4.0 exact fixture, not a public
general-purpose format):
- 120-byte little-endian header: 8-byte magic MSBLC001; four u32
  values vertexCount=37105, supportCount=3652, phaseCount=61,
  components=3; three exact SHA-256 values (context, actual open
  body bytes, support ordered index bytes).
- Exactly 3652 u32 ascending unique official ocular-expression
  supported skin/head source IDs; no eye/cornea/interior/teeth/
  tongue vertices. Verify independently against approved source
  mask and part membership, never trust file-selected regions.
- Exactly 61 rows x 3652 x 3 absolute float32 **posed** source
  coordinates, canonical Y-up metres pre-placement, all finite.
  This stores the exact already rounded validated coordinate bytes;
  no second delta addition, interpolation, integer quantization or
  CPU-specific rounding. Frame ordinal zero must equal actual open
  supported vertices byte-for-byte. Exact payload length 2,687,992
  bytes. Full actual open body remains independent caller data;
  the payload does not include any other vertices or original pack.
- Separate trusted issuer receipt includes exact payload SHA-256
  and proof/gate/source identity. The expected receipt is passed
  independently from a trusted offline generator registry; a
  digest stored alongside attacker-controlled data is **not** trust.
  The local prototype keeps the receipt in memory directly from
  exact issuer, no external downloads, no registry trust bootstrap.
  Production issuance would need atomic authenticated local storage
  and rechecking hashes, capability/permission checks and schema/
  parser hardening. Do not place cache/receipt or derived source
  positions into public GitHub. No executable payload, pickle,
  dynamic imports from metadata, remote URL or file-path fields.

Only after trust and exact identity checks, copy the actual fresh
open base array, overwrite the validated index coordinates from one
chosen exact row and verify other vertices are byte-identical.
Actual recomputed normals must follow that final body (position
non-target equality does not imply adjacent normals stay fixed).
Neither eyes/cornea nor any other source vertices are modified.
The fixture's ordinary known post-placement transforms must be
verified on actual render geometry; generic placement/motion/groom
composition is not admitted merely because pre-placement bytes match.

### Fail-closed behavior and possible insertion point

The current Python character evaluator uses
`actor_eye_asset -> solve_pose -> apply_morphs -> linear_blend_skin
-> recompute_normals -> orient/plant/placement`.
Current Studio Humanoid uses
`actorEyeAsset -> evaluateAnimation/applyLife/applyAnatomy/applyRom ->
correctiveWeights -> applyMorphs -> forwardKinematics -> linearBlendSkin
-> orient/plant/normal` before updating part geometry.
A narrow future optional mode could be admitted only before skin
normals/orient/plant, after computing the *exact independent open
base* in those stages. On explicit validated-cache request:

1. Require trusted local receipt and registered fixture. Reject unknown
   cache mode/source, invalid ordinal, unsupported pose/actor/groom,
   unavailable proof, mismatched file/context/base bytes, invalid
   counts, malformed payload, nonfinite values, or failed verification.
2. Prevent old baked blink from contributing to the open actor. Suppress
   it deliberately in the explicit validated path **before**
   morph application, after any life/clip-generated expression weights,
   and assert zero (including any other uncontrolled blink source).
   Never apply cached movement on already blink-deformed skin.
3. Recompute source context from actual non-blink pose and base arrays,
   match proof/receipt. Check length bounds before any untrusted file
   allocation, no arbitrary URL/path from payload, flat bounded
   format, finite values, immutable locally verified bytes, exact row
   count/order/hash and support. Guard against change after checking
   (copy/verify immutable bytes). Use same actor snapshot throughout
   evaluation.
4. If valid, copy exact sample positions once, recompute appropriate
   normals, verify final render-coordinate arrays and eyes unaffected.
   If invalid or cache missing: explicit preview/render refusal,
   readable reason and no new frame. Do not silently continue with
   current reversed legacy blink, nearest cache row, or fabricated
   neutral face. The caller may deliberately choose an explicitly
   disabled blink/idle outside the requested validated mode, never
   automatic fallback.
5. No ordinary current runtime default change in this research; the
   known legacy baked blink remains a separate defect outside this
   opt-in design. Main adoption remains blocked by parity and broader
   composition tests.

The prototype API takes only already local immutable bytes/known
arrays and a separately trusted receipt. It is not a hardened
public arbitrary-file parser; file import must pre-limit sizes and
bind receipt authorization before loading, and production must avoid
repeated hashing/validation each animation sample by using a private
immutable verified snapshot with exact source identity invalidation.
No speed/FPS, general interpolation, physiological time or claimed
automatic blink quality.

## Actual memory-only prototype result

`tools/blink_cache_contract_prototype.py` invokes exact earlier
athletic adapter after verifying its Git blob
`aa35e889cf85a4a3a00c770306fcd630a235c6da`, recomputes the old
61-phase numerical/visibility gate using unchanged algorithm and
original verified local source. It consumes the original accepted
61 rows before any rendering; **not** invented interpolation samples
or repeated three rendered samples. No raw source cache, temporary
model file, or derived mesh is written, transmitted externally, or
committed. Node canonical comparison uses local subprocess pipe and
logs only aggregate test counts.

Actual issuer gate True/True; 61 original rounded geometry samples
and 9-phase six-series visibility monotone. Payload exact 2,687,992 B,
3652 supported source IDs, 61 ordered absolute f32 positions per ID.
Local context SHA-256
`eb93c9585c5fe5aed85e0e154740d5e410c663dd32f30aa5cc00f04e78ee30ee`,
payload receipt SHA-256
`92a51a96939088f4ffd925ec727730b6b493a95209cfbb7a756e00d2d33db1e4`.
These are reproducibility checksums, not a distributed authorization
or embedded trust anchor.

All 61 full actual body arrays reconstructed **from cache rows**
independently passed the original strict/sensitivity pair checks,
shape edges .25–2 and areas .15–3, relative radial <=1e-7 m and
bit-exact non-target coordinates. Worst edge .29653645–1.85025396;
area .18413259–1.75286301; relative radial 1.37922711e-8 m.
All three ordinals 0/30/60 exactly equal the actual private independent
Blender-rendered arrays. The initial row exactly equals the actual
open base. This proves this format preserved previously verified
source vertices under the one fixed fixture; no live scene runtime
has accepted it.

Python and independent Node byte-application implementations,
**given the same canonical Python source base and actual context**,
reconstructed identical complete body SHA-256 for every one of
the 61 accepted rows. Both independently reject 19 malformed inputs:

- Negative, beyond 60, fractional, NaN, Infinity, string, bool,
  null phase ordinals.
- Different trusted context, one-bit altered base, different trusted
  source index list, incorrect independent receipt, flipped payload
  bit, truncated payload, nonzero legacy blink.
- Malformed frame count, out-of-bounds source index, nonfinite cache
  coordinate, changed open sample zero, also tested with a *simulated
  trusted-but-buggy* issuer hash to exercise structural defenses.
  A random external receipt remains unauthorized regardless.

Identical canonical application is a local format/validation parity
test only. It is not the independent Studio base parity test above:
actual current runtime base hash differs, so this cache must be
rejected by that runtime. No epsilon, translation, interpolation,
raw model transfer or old blink fallback used. Both scripts are
standalone local research diagnostics, not modifications to Studio,
Python scene API or package configuration.

## Reproduce (local approved inputs only)

Using exact historical/current checkouts, a verified local copy of
the prior adapter and independently rendered private 3-sample NPZ
from the fixed athlete fixture. Do not use an old different pose
cache. The NPZ is independently generated locally by the preceding
proof/render process and is never uploaded.

```sh
PYTHONPATH=/approved/local/GNM OPENBLAS_NUM_THREADS=1 \
OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
python tools/diagnose_blink_cache_base_parity.py \
  --runtime /path/to/main-6dbea-checkout \
  --asset-dir /approved/local/verified-eye-pivot-pack \
  --render-base /approved/local/independent-athletic-3-sample.npz

PYTHONPATH=/approved/local/GNM OPENBLAS_NUM_THREADS=1 \
OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
python tools/blink_cache_contract_prototype.py \
  --adapter /path/to/verified/diagnose_current_pivot_blink_margin.py \
  --runtime /path/to/main-6dbea-checkout \
  --research /path/to/research-9ec47b3-checkout \
  --weights /approved/local/gnm_body.npz \
  --decoder /approved/local/GNM/gnm/shape/data/semantic_sampler/expression_decoder_model.npz \
  --asset-dir /approved/local/verified-eye-pivot-pack \
  --render-base /approved/local/independent-athletic-3-sample.npz
```

If the local historical margin file is stale in a read-only checkout,
the exact pinned older file bytes may be supplied to prototype's
`main(argv, verified_margin_bytes=...)` just as to its existing
adapter; its pinned hash is checked there. No general external scripts
are authorized by that input. Use Python 3.12.16 and Node 24.24.0
local tools as tested. Costs zero, no new package. The memory-only
execution was a proof/validation run, not an interactive playback
performance measurement.

**Production HOLD.** The fixed Python source cache can be issued and
validated, its exact row application can be parity-tested on a
canonical input, and invalid requests are rejected. Actual current
Studio source parity fails. There is still no general natural timing,
continuous swept collision, arbitrary shape/gaze, facial groom/
clothing interaction or actual full runtime acceptance. The sampled
proven geometry must not be confused with a general-purpose blinking
feature.
