# Sport shirt-over-shorts resting waist ease

**Independent morph-aware candidate; visual/dynamic acceptance HOLD.**
Parent b9fd5523134a9f6773811be8af349868669e27f7 contains the unconnected
collar experiment (visual HOLD) and physical sport baseline
dda02779e4da09800a5eca0f39a246d8a58ee55a. This patch is independent of the
rejected sleeve prototypes (see [axilla diagnosis](https://github.com/proofgauge/morphstage/tree/04326bc83bcf26c6794a5e86067b6e03f21219ea)).
No sleeve/collar geometry, body rest geometry, skin rig, layer solver,
motion, wind, source cut, UI slider, asset pack, workflow or dependency
is changed.

## Actual problem and limited design

Existing sport top/shorts overlap at 236 material source vertices with
identical physical rest positions. Post-pose outer layer separation
then applies 14 mm to the overlying shirt at those rows, stretching its
already-posed material. A shirt worn on top of shorts should have that
ease in its material rest geometry rather than acquire it as a sudden
pose-time layer correction. The [Washington State University Extension
Measuring Up, fitting and hems pp.4–5](https://wpcdn.web.wsu.edu/extension/uploads/sites/74/2021/07/pnw197.Measuring-Up.pdf#page=4)
describes appropriate ease, balance, smooth uniform hem finish and absence
of excess pulling. It does not prescribe our dimensions.

Use the **existing** SHELL_LAYER_CLEARANCE (14 mm) and compute actual
rest source gap of each overlapping source. Allocate the needed difference
along the corresponding authored source normal, with a 42-mm neutral
material graph falloff outside the overlap (three times the existing layer
gap; our engineering fade, not a fabric modulus). Keep source-specific
values in the overlapped region; no change to underlying measured source
correspondence. The existing source/layer/collision solver retains all
its prior constraints and repair behavior. Python and Studio use the same
distance graph and formula, caching only the last neutral source topology
profile for an immutable loaded official asset. Pose/morph-specific rest
positions and needed separation are recomputed each frame. The new
operation is guarded by the optional **morph-aware joint pack**, so the
legacy fixed-bind pack keeps the exact prior shell.

## Actual geometry/contact/strain gate

Official locally verified GNM Body 4.0 source
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, published weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Six limited-shape-preflight profiles at walk .36 and athlete and tall
feminine at pray_orans .36, fixed same sport scene template, wind/rain0.
Direct actual baseline and candidate comparison with identical original
body/pose/cloth solver, before production-style connection. **All 8
discrete pose cases passed the stated local gates.**

- All 236 shared original rest rows coincide before the correction.
  426 original rows/838 faces are affected by the localized allocation.
  Shared rest source gap min ~13.99997 mm (float32 precision). 100% original
  body, bottom geometry and physical source/index arrays preserved; collar
  and both cuff regions are byte-exact in rest and final poses.
- No introduced nonadjacent strict face-pair crossings (same material
  surface, skin, or shorts), no reversed face-normal tests, front poke
  count0→0, previous body/layer gates all pass. Source material geometry is
  not identical inside the intentional waist pattern modification; new rest
  minimum area ratio observed about .476–.696 across checked cases.
  Existing **unrelated sleeve self-crossings remain**.
- Per case 2660 paired vertex/edge midpoint/face centroid observations:
  rest body 8 mm, final body 8 mm, final lower garment 6 mm general layer
  clearance, plus existing source 14-mm solver gate. Total 63,840 pair
  checks across these three groups and eight poses. Exact triangle radius
  search uses radius at least both the unchanged threshold and complete
  old→new displacement; if no candidate in that radius both endpoint
  distance and absence of a new entry along the short segment are proven.
  If a hit is found, both exact nearest faces are queried. **Zero introduced
  distance deficits or unique negative entries, zero missing near
  witnesses**, no crossing introduced. Clear-pair signed inside state is
  not separately classified; these are discrete samples, not global minima.
  Neutral lower-layer exact subset min7.380→13.300 mm; default11.196→16.102;
  heavy weight only10.463→14.518; low-weight high-belly10.259→16.077.
  The other compared layer points were certified beyond the conservative
  radius, not assigned guessed distances.

Measured absolute log strain is symmetric for compression and stretching.
Maximum absolute edge change is in millimetres. These values use the
corresponding old/new *rest material design*, not a claim of measured
textile stress:

| Shape, pose | p95 abs log old→new | max abs log old→new | max abs edge mm old→new | max post-pose layer push mm old→new |
|---|---:|---:|---:|---:|
| Neutral walk | .12246→.07155 | .16091→.10237 | 4.178→2.207 | 14→.0278 |
| Default walk | .12602→.08857 | .15473→.11937 | 4.942→3.034 | 14→.0278 |
| Athletic walk | .12102→.08404 | .15136→.11895 | 4.705→2.830 | 14→.0278 |
| Tall feminine walk | .12045→.09018 | .17387→.12437 | 4.941→3.073 | 14→3.539 |
| Heavy weight only walk | .12777→.09133 | .15465→.11959 | 5.370→3.442 | 14→.0278 |
| Low weight high belly walk | .12990→.08849 | .15730→.11463 | 5.079→3.141 | 14→.0277 |
| Athletic raised | .08388→.00004 | .10136→.00085 | 2.849→.015 | 14→.0266 |
| Tall feminine raised | .08755→.02207 | .11969→.07912 | 3.157→1.902 | 14→3.544 |

Final hem perimeter differences all below .011 mm; neutral final circumference
1605.771→1605.771 mm. Compression distribution is not perfectly unchanged:
neutral p05 length ratio .9741→.9471 (minimum .90191→.90269), default p05
.9695→.9373, heavy-only minimum .88973→.88728. This is an altered rest
pattern, not point-for-point identical strain. The symmetric p95/max log
strain and absolute maximum edge displacement improved in every observed
case. No cloth lag or natural gait guarantee.

## Runtime parity and tests

The cached Python integration produced **byte-identical rest output** to
the actually evaluated direct prototype in all 8 cases, plus two other
sleeve lengths (.5 and 1), return to .22, a different neutral asset object
(cache invalidates), and legacy byte-exact fallback. Official actual arrays
passed direct TS/Python function parity in all 11 measured cases, maximum
difference0 mm, all byte-identical, no source/bottom array mutation. This
is numerical parity of this helper with identical source arrays, not a
new claim that the whole Studio reconstruction, motion solver, GLB or
rendered picture is identical.

Python synthetic/source-cache/official legacy tests passed 3/3 by direct
source execution in a read-only exact overlay. Full Studio TypeScript
5.9.3 noEmit with 45 roots and actual installed dependencies passed0
diagnostics in a virtual exact source overlay. New Vitest cases are
included but formal branch checkout/Vitest/full CI remain separate gates.

```sh
pytest tests/test_sport_waist_ease.py
# optional actual comparison (slow, requires official prepared pack):
python tools/diagnose_sport_waist_ease.py
python tools/diagnose_sport_waist_ease.py --shape neutral --clip walk
# Studio:
cd packages/studio
npm test -- tests/sport-waist-ease.test.ts
```

The diagnostic script packages the actual tested comparison and exact
sample proof; the packaged checkout itself still needs execution.
No runtime asset download or output write is added.

## Acceptance HOLD and residual problems

1. The original sleeves still overlap around axilla in posed low-arm
   positions; independent sleeve/armhole fitting is unresolved. No
   change to shoulder/arm shape, hem wind lag or whole-cloth self-contact.
2. Actual matched visual A/B of this waist-only correction is pending;
   a reduction in material strain and nearly identical perimeter does
   not by itself prove natural commercial fabric appearance. It preserves
   the same source seam and intended layered fit; actual shading and
   material optics are separate.
3. These are discrete sampled shape/pose conditions with wind0. Sustained
   wind, repeated/seeking motion, all slider combinations, other outfits,
   entire runtime/GLB visual parity and the invalid short-heavy/broad
   body cases need separate validation. In particular no claim about
   unresolved short-heavy strict garment deficits (14 distance/4 inside),
   no automatic reshaping or threshold relaxation.
