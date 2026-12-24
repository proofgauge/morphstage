# Cache-only material correspondence search for an actual pose

**Preparation only; not a real body/contact or cloth-dynamics pass.**
The prior [actual envelope scalar findings](chiton-pose-envelope-results-20261225.md)
showed that the cleared convex horizontal sections in all 104 samples
fit within the original ring circumferences, but pre-pattern directional
support deficits were substantial. That does not prove feasibility of
a complete 3D fabric surface, especially its longitudinal/shear links,
waist and open hem. The previous actual contact/strain/coverage/full
layer failure evidence remains authoritative.

This isolated tool uses the local verified derived cache, not a new GNM
model evaluation or downloaded binary. Check the existing NPZ SHA,
exact numeric array descriptors and allow_pickle=False. Do not upload
derived sections, raw model geometry, candidate arrays, or cache.
Only aggregate scalar reports leave the local machine. The original
fabric references (material link lengths, correspondence and topology)
are immutable; this attempts a one-pose **initial position guess**.

## Bounded conditional geometry family

At a cached pose, a row's actual section hull plus radial body clearance
gives required support along the recorded directions. The actual pre
ring supplies another support function. The maximum is the convex hull
of their union. Start with the required support, blend toward the union
within a candidate perimeter budget; if the budget exceeds that union,
use the corresponding uniform outward support offset. A circumscribed
equal-normal polygon has perimeter budget
`2 tan(pi/72) sum(h_j)`; construct the actual intersection of all its
support halfplanes so no adjacent-intersection shortcut invents a
nonconvex target. This uses true projected section geometry, not an
arbitrary radius increase to the rest mesh.

The material **budget** is the original row circumference times one of
the fixed candidate scales (.94,.96,.98,1,1.02,1.04,1.06,1.079).
The original ordered 40 vertices are placed along the resulting convex
contour using their individual original material arc-length fractions.
Try 80 deterministic cyclic start phases; keep each vertex ID and its
actual pre Y. Complete supported waist rows cannot move at all.
Retain original pre as a candidate where it passes. Verify each candidate
ring's every original circumferential structural link stays in .92–1.08,
and that all actual section-hull vertices are at least 8mm inward of
every sampled ring edge under a conservative convex-kernel condition.
A resampled contour can cut off its circumscribed corners, so the latter
gate is necessary and cannot be asserted from the support construction
alone. Nonconvex rings failing this sufficient kernel condition are
not proven physically impossible.

Finally test all original longitudinal and cross-row shear material
links for each adjacent-row candidate pair, preserving the 1.08 upper
limit and .92 structural lower limit. A deterministic dynamic program
keeps only mutually compatible transitions, with pre-shape displacement
as the objective. No global row phase jump is silently selected at an
incompatible transition. If no complete path exists, report local
candidate counts, first unreachable row and nearest transition strain
violation (or rows with no local candidates) and stop. This is a bounded
discretized search, not proof that every material configuration is
infeasible. Circumferential/axial refs may not be replaced by the output.
All original actual pre Y values and true supported waist correspondence
are checked exactly for any selected candidate.

## Local read-only evaluation first

From a separate exact source checkout, using the existing NumPy/pytest
environment (no new GNM pack needed for this cache-only calculation):

`PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -p no:cacheprovider tests/diagnose_chiton_ring_reallocation_math.py -q`

`PYTHONDONTWRITEBYTECODE=1 python -B tools/diagnose_chiton_ring_reallocation.py --local-only --cache /authorized/local-only/chiton-pose-envelope-v1.npz --time .55`

No output path is needed; this is read-only and emits aggregate scalar
diagnostics only. Both cache files must stay in the approved local
directory. A new optional `--out` outside the git checkout is
**authorized separately** only if a conditional compatible path is
found at the same-state verified anchor pose. It saves numeric candidate
initial lower positions locally (not actual rendered body or raw model),
reopens with allow_pickle=False and prints its SHA. No overwrite.

Actual body clearance is not equivalent to clearance from a horizontal
convex section. This search also does not measure true 3D coverage,
actual upper/belt pokes, arbitrary cloth folds, triangulated collision,
continuous feasibility, gravity or temporal lag. If a candidate passes
the bounded conditional search, one actual anchor verification must
preserve the original full body/waist/layer/95%-coverage/material gates
and inspect the real garment view. Existing baseline belt failure
remains separate. No per-frame shape replacement or full dynamic
sequence is authorized by these conditional results.

The script and numeric oracles have not yet run. No production source,
material rest, schema, standard workflow or dependency changed.
