# Fixed identity chiton material reference (HOLD after exact tests)

2026-12-25 JST. Separate implementation candidate based on the
[actual 600-section pattern study](https://github.com/proofgauge/morphstage/commit/08bf940100872acc4e07b89a1f9b09e1ba3e651d).
No main, no sport-hem integration/change, no new cloth memory, wind,
material properties, replacement body or external dependency.

## What is isolated

The existing independent Greek chiton lower uses a new posed-corrective
rest-surface envelope to cut the same garment each evaluation. The
previous real 25-pose study measured a largest individual ring/meridian
reference-edge drift of 8.026179 mm. That is a material-reference
bug, not measured textile extension. In this candidate, only the
independent chiton lower receives the identity-morphed source surface
(`apply_morphs(asset, morphs)` without corrective extras) when the
verified joint-aware pack is present. The original pose-corrected
body rest, morph-aware bind, actual FK, wind and existing collision
pipeline are unchanged. The upper chiton, chiton fold, other
garments, legacy packs and other presets retain their original
source paths. Studio applies the same *concept* before the original
display/pose pipeline. It does not claim cross-engine byte equality
or change the existing motion/wind differences.

The optional lower-material source is not a cache that freezes
settings or a new costume. New body identity or hem settings still
produce their designed material. The lower mesh is regenerated
deterministically from the same identity reference if the identity
and settings have not changed. No shape is scaled, no correction
geometry is copied into a replacement body and no final other-layer
positions are overwritten to disguise collision coupling.

## Material-reference result: verified

- Direct old/new neutral source build: **every material layer exactly
  byte-identical**, including the 520-row lower; indices, skin indices
  and weights preserved. Actual canonical `none` and `stand`
  source poses at t=0 also equal the existing neutral reference
  exactly (0 mm), even with unrelated elbow correctives in stand.
  The existing walking frame 0 is not neutral: it cut a lower
  pattern up to 4.488787 mm away from the canonical source.
- Candidate lower material positions/indices/weights match this same
  neutral material every sampled frame; all 21 ordered prelude
  evaluations through frame20 also assert exact fixed positions.
  Fresh seeks at 2/24 and 20/24 match the same reference. This is
  a fixed material identity, not a claim about pose state or airflow
  determinism across seeks.
- Actual source regression uses athletic and tall-feminine identities,
  an irregular seek order, real correctives, the existing alternate
  hem length and unaffected sport_set, roman_tunica, business_suit
  build paths. Passed. Explicit different identity and hem settings
  alter the pattern, not fixed time invariance.
- In Studio, actual validated pack, real pose correctives, FK,
  skinning, original wind and full actual garment resolver were
  exercised at frame0/2/13/20, including the existing strong .8
  wind setting at frame2. Existing neutral all-layer reference is
  exact and the same fixed lower hash holds in all five conditions;
  other source/posed-before-collision garment arrays are exact.
  Identity and hem controls still change the pattern. TypeScript
  full overlay compile: 48 roots, zero diagnostics. The complete
  same-engine Studio result is not a cross-engine floating-point
  parity guarantee; this standalone geometry diagnostic does
  not claim Studio triangle collision/artistic certification.

## Physical regression: **FAIL**

Four ordered sampled frames in the real existing athletic scene
(0, 2, 13 and 20 at 24 fps), both old and new full collision
evaluators. The first three consecutive frames are evaluated in
full; for the other *non-measured* preceding frames we advance
only the same actual pose/body/wardrobe and existing velocity/
stance state before collision. The original code updates that
state before the collision solve and holds no cloth history.
Selected snapshots use the complete unchanged solver. There
are also two actual fresh-seek snapshots and an existing strong
external airflow (.8 strength/.35 gust/.25 turbulence) fresh-seek
at frame 2. No force or solver is adjusted for the candidate.

The actual body, corrected rest, normals, joints, bind and
rotations, hair/beard and wind-force arrays stay exactly equal.
The new lower material mesh/indices/weights remain fixed.
No new rest-configuration body/other-layer crossings or
clearance deficits at the tested states. BUT after the original
collision pipeline, the belt's resolved position is no longer
byte-identical in **every** Python ordered/seek/strong case and
all five Studio cases. The candidate must not overwrite it to
hide this interaction.

Exact full body/cloth affected geometry retains the original
8-mm body, 6-mm other-layer threshold and 1e-5-m numerical
comparison tolerance. Actual distances between disjoint triangles
use both vertex-to-triangle directions and all nine edge pairs;
strict interior edge-to-face hits are identified separately.
New pair identities, not just count differences, are decisive.
These are endpoint comparisons, not a CCD certification.

| Python pose | Body <8mm old→new | Introduced | Strict crossings old→new | Introduced | New self pairs |
|---|---:|---:|---:|---:|---:|
| ordered 0 | 296→304 | 22 | 90→90 | 6 | 0 |
| ordered 2 | 207→212 | 12 | 80→80 | 5 | 2 |
| ordered 13 | 317→279 | 23 | 90→92 | 19 | 4 |
| ordered 20 | 303→337 | 161 | 86→85 | 66 | 0 |
| fresh seek 2 | 219→213 | 8 | 81→79 | 8 | 2 |
| fresh seek 20 | 286→299 | 22 | 91→91 | 7 | 0 |
| strong-air fresh seek 2 | 226→244 | 47 | 80→79 | 12 | 5 |

Other actual layer contacts also regress. At ordered frame20,
left sandals introduce 48 new <6-mm triangle pairs and five
strict crossings; at ordered frame13 upper chiton introduces
six deficits and one crossing. Strong seek 2 introduces one
upper-chiton deficit and one crossing. The sampled signed
point/edge/midface gate misses many of these finite-pair outcomes
(e.g. ordered0 has no reported new sampled deficits; exact
triangles disagree). Do not use that weaker pass to override
the actual finite contact failures. Existing broader legacy
body/vertex-center assertions are true for both in these
samples; existing layer/waist-overlap assertions already fail in
the old actual paths. No checks weakened, no assertion of a
clean original body/clothing suite.

The reference-isolated source is genuinely repeatable, but
current worst physical strain may increase. For ordered frame20
absolute log edge strain p95 .019848→.021048; max .891374→1.420606.
The earlier 1e-5 no-regression tolerance is unchanged. Other
cases sometimes reduce aggregate strain or total crossing count,
but that never authorizes new finite contacts or changing other
garments. Exact old/new material lengths, posed hem perimeters,
signed samples, old-common-reference strain, area and other
surface comparisons are in the numeric record.

**HOLD.** The material-identity part is validated, but this
direct production connection fails the user's clothing safety
and byte-preservation requirements. This experimentally
implicates the existing pose/contact solve; it is not evidence
that changing material lengths in the original path is physically
correct. Fixing a reference representation and recovering stable
contact must be verified together before integration. No dynamic
memory, alternative pattern size, additional clamps, hidden belt
reset, render or main merge. The four ordered and three supplemental
actual samples visibly fail strict gates; a 25-frame run cannot
rescue them and was not claimed.

## Reproduce on the existing authorized local source/pack

```sh
python -m pytest tests/test_fixed_chiton_material.py
python tools/diagnose_fixed_chiton_material.py --mode ordered
python tools/diagnose_fixed_chiton_material.py --mode seek
python tools/diagnose_fixed_chiton_material.py --mode strong --seek-frame 2
node tools/diagnose_fixed_chiton_material_studio.cjs
cd packages/studio && npm run typecheck
```

Python actual runs used the already-installed optional diagnostic
nearest-vertex acceleration from ea376 (append
`--accelerated-nearest` to the above diagnostic invocations),
not a project dependency change or new geometry. Studio uses
the existing local validated loader and a strict four-file
offline fetch whitelist; no real network access. The saved
[aggregate numerical evidence](qa/chiton-fixed-material-reference.json)
contains the exact pair-set count comparisons, fixed material
hashes and outcome flags, not any raw official model arrays or
private assets. No fee.
