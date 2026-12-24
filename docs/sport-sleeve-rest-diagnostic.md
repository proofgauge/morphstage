# Sport sleeve deformation and axillary source shell — diagnostic / NO-GO

Physical baseline is `dda02779e4da09800a5eca0f39a246d8a58ee55a`.
Branch parent `b9fd5523134a9f6773811be8af349868669e27f7` adds an
opt-in collar display prototype only, with no physical geometry or solver
changes. No new sleeve geometry is approved here. Original sport source
top SHA-256 `ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b`.
Actual GNM Body 4.0 fresh joint-aware pack, official source revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
No raw mesh, official weights or artwork included.

Reference observed: NMSU Cooperative Extension [Sewing Sleeves C-211,
p.2](https://pubs.nmsu.edu/_c/C211.pdf#page=2), actual short-cap shirt-style
sleeve diagram and appropriate underarm ease, and Washington State
University Extension [Measuring Up, p.4](https://wpcdn.web.wsu.edu/extension/uploads/sites/74/2021/07/pnw197.Measuring-Up.pdf#page=4),
smooth sleeve-cap alignment, arm room, balance and length. A sleeve is a
connected material pattern with its own cap and underarm ease, not two
uniform-thickness skin offsets on adjacent facing anatomy.

## Direct observed stage results

Same sport source, athlete preset scene template, t=.36s, wind/rain0;
actual physical mesh, not a synthetic circle. Neutral fixed original
cuff loops (38 each) and waist hem (80), 16-mm material distance cuff face
scope and 22-mm hem scope. Strict nonadjacent face-pair oracle in both
intersection directions; coplanar/tangency not certified.

| Shape/pose | Source skin | Rest offset/fold shell | LBS | Final |
|---|---:|---:|---:|---:|
| Neutral walk | 0 | 69 (L35 R34) | 70 (L35 R35) | 70 |
| Athletic raised pray_orans | 0 | 46 (L20 R26) | 0 | 0 |
| Tall feminine raised pray_orans | 0 | 39 (L19 R20) | 0 | 0 |

For neutral walk, rest cuff scope body triangle pairs4 (right), LBS and
pre-collision10 (right), before the later source/nearest repair. The 70
garment self pairs persist through all original collision stages. No
garment self pair in the measured waist hem scope at any stage. Existing
legacy body/layer tests passed all three cases.

Cuff material is predominantly rigid upper-arm skin weight at this short
sleeve setting. Neutral cuff L/R source skin circumferences312.39/316.21 mm,
rest garment439.99/443.51 mm (+about41%). LBS/final remain 439.99/443.51,
axial cuff centers107.435/108.584 mm, principal transverse spans
141.832×114.585 /143.924×114.103 mm, material edge ratio p95 within
about 0.00001 of 1. Raised athletic rest/final cuff circumferences
561.21/556.82 mm (source433.91/430.40), tall feminine566.18/563.95
(source439.03/436.39); unchanged after LBS. This explains why a short
sleeve can preserve edge length but still look wrong. It does not solve
long-sleeve cap/root strain or the full arm pose.

The opposite primary surface of neutral's 69 rest strict pairs was
**all upper arm vs trunk/shoulder**, not an arbitrary same-arm fold.
Actual source triangle vertex-to-opposite-face gap upper witnesses
26.597–34.905 mm, median32.355; each selected pair has both actual outward
face normals facing opposite across the gap (cos>0.5). Those are upper
witness distances, not proof of exact triangle-triangle separation.
Old outward loft is roughly18–22 mm on each facing surface, exceeding the
available gap in many such pairs. Example R source face ids 2052×3930,
vertices [10332,10334,10331] / [13518,13281,13278], witness gap26.597 mm.
This is already a rest construction problem, not an effect to hide with
post-skin shrinkage or visual piping.

Waist hem: neutral LBS perimeter1513.43 mm→1605.77 mm after same-source
outer-layer gap enforced, material edge ratio p95 1.067→1.130. Athletic
orans1781.41→1873.99, p95 final1.087; tall orans1931.81→2024.10,
p95 final1.091. A separate waist ease study is appropriate; this sleeve
branch does not change it.

## Rejected experiment: local allocation of opposing gap

The experimental module caps original rest normal loft in the axillary
region by half of exact closest opposing skin distance minus 2 mm
inter-garment engineering margin, with facing-normal criterion and
continuous material graph relief taper. The 8-mm body threshold is never
reduced; experimental target includes another 2 mm margin. Directly
evaluated on exact neutral rest before any candidate posed frame:

- 183 seed rows, 490 moved, 1092 affected physical faces; max movement
  12.773 mm; min source and geometric directional gap both about10 mm.
- True nearest facing witness minimum18.349 mm; **26 floor conflicts**.
- Full affected/rest comparison self271→418, **395 new strict pairs**;
  body358→291 but **202 new strict pairs**. The wider affected region also
  includes pre-existing self and skin crossings outside the narrow cuff
  scope above; these counts must not be conflated.
- **33 reversed normal tests**, min area ratio .052. Original collar and
  hem rest positions byte exact. Cuff perimeters440.028/441.019 mm and
  axial centers107.437/108.606 mm close to baseline, yet continuous surface
  safety failed catastrophically. No candidate posed gate or visual A/B.

**Decision: reject; no production use.** The local source-shell offset
strategy cannot reliably represent two opposing surfaces in the axilla.
An independent shirt sleeve cap / actual armhole seam with underarm
material bridge/ease, or a genuine self-contact-aware cloth layer, is a
structural alternative to investigate. Do not preserve point gap by
weakening triangle/coverage thresholds, adjusting user shape/pose
automatically, or adding a cosmetic edge to the overlapping shell.

## Structural patch feasibility map (not a new garment)

The actual 69 conflicting rest pairs were mapped back to the fixed neutral
material graph. Minimum material-geodesic between the two triangle vertex
sets (mm) L64.05–88.02, median81.05; R61.78–84.28, median78.01.
This is a deep connected concavity: direct space gap is about26–35 mm
where the path along the body-derived cloth is much longer.

The crossing faces alone were 3 disconnected components on either side.
Joining them by actual shortest neutral material graph paths and taking the
incident triangles yields a connected local patch:

| Side | Joined faces / vertices | Joined interface edges / actual cuff opening edges | One-ring expansion | Neutral cuff rows in expanded patch |
|---|---|---|---|---|
| Left | 254 / 153 | 43 / 7 | 343 faces / 200 vertices, 43 interface / 12 opening | 13/38 |
| Right | 241 / 147 | 44 / 7 | 333 faces / 196 vertices, 45 interface / 12 opening | 13/38 |

Each joined and expanded patch was one connected face component with
degree-two boundary vertices, not arbitrary disconnected scraps. That
defines a reproducible small region for a future independent armhole
cap/underarm gusset material pattern. Actual cuff opening belongs to the
boundary, so it must remain open and correctly sized instead of being
closed by a cosmetic cap. The retained garment interface needs continuity,
body and adjacent garment clearance, and material shape/strain tests.
The original solver's source-anchor push cannot simply be reused on
material that intentionally spans the axillary concavity. A new source
correspondence/physical seam or true contact-aware independently assembled
patch is required. No new patch, topology or production source was
implemented or verified here.

```sh
python tools/diagnose_sport_axilla_patch.py
```

The direct graph experiment was executed with the same actual official
neutral rest source; the packaged script is a read-only reproduction of
that experiment. This is a topology map, not measured human tailoring
dimensions.

## Independent sleeve annulus and fixed-boundary reference (also NO-GO)

A neutral source face dominance split (mean same-side arm+elbow weight
≥0.5) creates a retained bodice with 6084 original faces and four oriented
closed boundaries: the exact original neck (110), waist (80), and two
51-edge armholes. The removed sleeve regions each have two boundaries:
same 51-edge cap seam and the exact 38-edge original cuff, 949 left/947
right faces. With 0.95 dominance the seam loops are 53 instead; that is
a diagnostic, not an automatically chosen fit threshold. Expanding the
0.5 arm regions by the connected material patch described above preserves
the annulus property with retained bodice5856 faces, sleeves1062 faces
each, left/right expanded cap seam60/62 edges and original cuffs38.
Thus a real independently assembled shirt sleeve is topologically possible.

A fixed-boundary reference using those expanded seams and original cuffs
was evaluated once in neutral rest. All anchors remained byte-identical.
A positive inverse-neutral-edge-length graph Laplacian solved the minimum
tension / harmonic interior with 482 left and 481 right material vertices.
This is deliberately a reference rather than a textile model.

- Fixed old cap/cuff boundary 198 vertices: **6 actual nearest-skin
  distance deficits**, min2.403 mm (existing requirement8 mm);
  171 oriented witness ambiguities, zero uniquely signed-inside witnesses.
  The old boundary cannot be assumed valid.
- Harmonic interior 963 vertices: **616 distance deficits**, 425 uniquely
  signed inside, minimum distance0.006659 mm; 88 ambiguous.
  Straight minimum-tension bridging cuts through the human body.

**Rejected and stopped before further body projection.** Fixing the
interior alone would not repair invalid fixed seam/cuff anchors. Real cap
construction requires independently fitting the armhole/cuff and bodice
boundary positions to actual anatomy, then constructing a sewn membrane
with self/body contact and material shape; no cosmetic replacement or
simple harmonic smoothing qualifies. No candidate new motion or visual
test was attempted, no source/solver/control change made.

```sh
python tools/diagnose_sport_armhole_reference.py --mode topology
python tools/diagnose_sport_armhole_reference.py --mode harmonic-reference
```

The latter reproduces the failed observation and deliberately exits nonzero
before further projection. It uses the verified already prepared official
pack; no new assets or runtime integration.

## Reproduction

With the existing verified local official pack and dependencies:

```sh
python tools/diagnose_sport_sleeve.py --mode stages
python tools/diagnose_sport_sleeve.py --mode pair-cause
python tools/diagnose_sport_sleeve.py --mode axilla-no-go
```

The direct local experiments were executed. This packaged diagnostic
re-expresses their source and imports, with the same loop classification and
exact witness functions; the branch wrapper itself still requires execution.
The no-go experiment deliberately exits nonzero at the first failed rest
nonregression. No production renderer imports the experimental code; no runtime source or workflow is modified.
