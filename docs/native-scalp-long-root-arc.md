# Long-groom nonuniform root arc sampling — HOLD experiment

The .10m exact native contact experiment has three unresolved first-link
routes (11–16.5 mm first straight chords) even after the actual restored
head and float32 storage precision fix. The internal guide paths have
more samples than the eight native controls. This experiment tries
denser near-root samples (nominal first knots at 3.5, 9, 18 mm), blending
continuously from the original short uniform samples. Remaining knots
reach the same normalized tip, root and retained strand count unchanged.
Physical radius taper is evaluated at the new arc sampling parameter;
the radius at the root and tip remains unchanged. No collision threshold,
density, native point count or renderer behavior is weakened.

The original .035m (and lengths at/below .055m) use the byte-identical
uniform parameter array. Two arithmetic regressions passed locally:
short exact parameter equality and long monotonic denser root samples
with the same count/endpoints. Actual full comb, arc length distribution,
new contacts and old failed rows remain to be independently tested.
More distant long links may themselves shortcut curved geometry; this is
not presumed safe for any length. No artistic/style or continuous
finite-radius collision acceptance is claimed. Isolated branch, no
main/default/CI/asset change.

## Actual new-pool short/long comparison

Real official head/face-calibrated GNM body.bin
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
new coverage binding blob `1252b498e9137e3ad2f519e4aff73f4fd60bc5d6`.
At athletic t=0 nominal .035m, all native points, radii and guide paths
were byte-identical to the previous comb. At idle t=0 nominal .10m,
120,000 roots, all guide paths and root/tip radii remained exact; old/new
median control-path arc 93.437/93.257mm. All new/old per-strand arc ratios
between .91167 and 1.07421, none outside [.90,1.18]. Original guide and
all-child control-radius gate passed, guide arc .9999971–1.0000017.

The three previously failed full-long rows now have shorter first
links and all pass their exact ray/radius/control gate after at most a
very small local correction:

| row | old first link mm | new first link mm | new outcome |
|---|---:|---:|---|
| 14092 | 16.536 | 4.196 | .797mm maximum correction, no remaining contact |
| 44884 | 11.485 | 3.636 | raw clear |
| 110986 | 11.323 | 3.587 | raw clear |

However the independent exact test of the first 8,192 new strands had
initial root departure 1/rays 2, other rays 30, radius samples 42; after
29 repaired rows, two routes failed with three other-ray and eight
radius-sample failures remaining. Original changed-point proxy, arc and
kink guards passed; maximum displacement 7.210mm. This is a **HOLD**,
not evidence that all long hair is safer. Denser root knots fixed the
specific first-link issue but longer later chords introduced other
contact; full-count gate is not warranted until this prefix fails no
contact. A future curvature-aware knot distribution or a carefully
bounded additional-control LOD must preserve the real strand count,
length/taper, roots and every gate. No quality or continuous collision
acceptance.
