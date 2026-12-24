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
