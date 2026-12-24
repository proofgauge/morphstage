> Standalone rest-comb measurement record; the explicit experimental scene mode and its real first animated-frame rejection are documented in [native scalp controls](native-scalp-controls.md).

# Experimental gravity rest comb for true native scalp strands

This candidate leaves the original true-strand builder and all current
production paths unchanged. It targets the excessive static-electric crown
rise of the original fixed-root tangent guide (especially 10 cm hair), not a
new hair style, new assets, or a dynamic collision solver.

Actual guide paths use the existing 2,463 verified head-supported source
vertices, styles, nominal lengths, and stable native root bindings. The
initial brushed direction follows successive **current posed** head-skin
surface normals using local tangent transport rather than extending an
unchanging tangent into space. Near the scalp we maintain a small approximate
lift; longer guides increasingly follow gravity projected tangentially at the
scalp, then free gravity after release from the scalp. A bounded 21–63
internal equal-arc steps per guide are used, depending on hair length; output
native strands still have only eight control points. Adjacent guide paths that
diverge markedly do not interpolate straight shortcuts through the head:
the dominant neighbouring guide with a fading root offset is used instead.
Individual length variation samples along the actual combed path, not by
scaling the entire curve off/on the scalp.

All 120,000 native roots still sit on their own invariant barycentric points
of the current genuine posed skin. All 840,000 non-root control points receive
bounded spatial-neighbour queries in batches; only rare points with low local
normal gaps are corrected outward. The actual strand radius contributes to
the local gap criterion. This uses NumPy and existing GNM data only. The
nearest-vertex hash performs an exact nearest-vertex query within a 24 mm
radius; the signed local normal gap is **only a proxy** for mesh contact.
Points beyond the search radius are reported as unqueried/far. It does not
certify triangles between vertices, smoothed curve segments, finite-radius
mesh contact, self collisions, all face expressions, or body/neck/clothing
contact outside the selected genuine head-skin region. No fixed-clock
dynamic hair simulation or production UI is implemented.

## Actual in-memory GNM shape comparison

Fixed genuine athletic morph (same neutral ancestry, no synthetic head);
zero wind for the static comparison. Old→new median strand arc length,
highest hair point above the current scalp crown, and new tip median vertical
travel, in millimetres:

| Nominal | Arc old→new | Rise old→new | Tip travel | Nearby child controls | Local inside | Corrected |
|---|---:|---:|---:|---:|---:|---:|
| .035 m | 33.40→32.67 | 16.00→2.87 | −11.48 | 839,894 | 0 | 99 |
| .10 m | 95.12→93.33 | 51.29→5.20 | −73.91 | 833,024 | 0 | 52 |
| .30 m | 286.08→276.18 | 62.00→4.82 | −241.85 | 683,199 | 0 | 44 |

Guide nearest-normal inside counts were also zero for these three measured
cases. Min nearby child local signed margins were +0.0976, +0.0990,
+0.0845 mm, exceeding actual shaft radii at sampled control positions.
The native root-vs-actual-pose error stayed below 0.239 µm. The longer
case uses 63 guide substeps, not more native curves or points. Measured total
guide/interpolation/child-projection times 12.54/18.03/51.96 seconds under
parallel CPU load, excluding evaluator and rendering. Full near-child query
at .10 m alone took ~8.91 seconds. This is explicitly offline close-detail
quality, not a real-time Studio preview. No same-wall-load CPU benchmark
or production adoption.

## Isolated actual render

```python
from lib.hair_strands import prepare_scalp_binding, make_native_hair_object
from lib.hair_rest_comb import build_scalp_rest_comb
binding = prepare_scalp_binding(e["asset"], 1)
result = build_scalp_rest_comb(e["asset"],e["rest"],e["body"],
                              length_m=.10,binding=binding,wind=e["wind_force"])
hair = make_native_hair_object("RestCombScalp",result.bundle,e["colors"]["hair"])
```

Use matched camera/color/sample settings and no extra clump mesh. Inspect
front, side, rear, hairline and lower hair contact at short and longer lengths.
Natural appearance is a separate gate; the numerical reduction of crown rise
does not prove that the result looks natural. The user-directed long-hair
contact, fixed-step guide dynamics and actual same-frame render tests need
further independent work. Preserve the previous actual candidate as a
comparison; no main changes, assets, or workflow additions here.
