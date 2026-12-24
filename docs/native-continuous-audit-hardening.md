# Hardening the continuous native audit after independent review — HOLD

Parent fixed evidence: `486cfd2e47676bbffa5568e0d1f8694c1ad53bf6`
(71 native rows; 34 definite finite-radius collisions, 37 radius-interval
clear; 20 previous discrete failures). The independent reviewer found
small counterexamples to the *audit's strict centreline verdict*, not a
reason to erase the actual collision witnesses. This branch changes only
the research audit and synthetic tests. No renderer, hair geometry, root
coordinates, original shaft radii, 2r exception, old proxy, production gate
or fault counts were modified. No 71-row or 120k actual rerun.

## 1. Coplanar/near-parallel and short first-span coverage

The previous research root intersection routine skipped zero denominator
and skipped the ordinary first-segment ray test if its length was below
10µm. It also omitted the source triangle from the generic near-contact
scan. The reviewer's actual single-plane counterexample uses a 5µm
coplanar first segment from (1µm, 200µm, 0) to (−4µm, 200µm, 0), then
the next segment rises to 120µm. Exposed radius intervals are clear but a
tangent root is not a true clearance pass.

Source-plane orientation is now adjudicated explicitly by an exact
rational 3×3 determinant on the stored binary coordinates of the
declared source triangle and first two shaft points. A true zero
source-plane root followed by a robustly outward departure is still
permitted; that single attachment is distinct from crossing after
positive arc distance. A source root inside the plane, coincident/tangent/
inward/near-parallel emergence, invalid source projection or ambiguous
source triangle is HOLD. Tiny outbound crossings from a negative
source-root offset are retained as their own category and also HOLD.
No root offset has been adjusted. The actual canonical root tolerance
check remains in the diagnostic entry point.

The entire first span, including a first span shorter than 10µm, is
checked against every nearby triangle **other than its uniquely identified
source triangle**, using the continuous finite feature distance (radius
zero for the centreline). This includes coplanar non-source triangles,
adjacent face contacts and numerically uncertain contacts. Exact source
orientation and intersections are handled above, not ignored. Later
spans continue to use the independent zero-radius bound and intersection
witnesses; the near-parallel ray routine alone cannot grant a pass.

## 2. Finite input and conservative numerical boundary

Reject NaN, infinity, radius below zero, malformed pose/masks/indices,
missing or ambiguous source triangle, collapsed path and excessively
large coordinates before bounds queries (1e5 m magnitude cap already used
in the native scalp input). An invalid input cannot produce an empty
candidate set and appear SAFE. For numerically near-degenerate/sliver
faces, a verified finite-edge/vertex collision may still be reported;
otherwise the result is uncertain instead of a face-distance proof.

The original ±0.1µm band is retained and enlarged only on its uncertainty
side by a separate conservative numeric guard, minimum 0.001µm. A proposed
SAFE requires clearance greater than both margins; definite collision
requires an independently verified Euclidean deficit greater than both
margins. Values within the band remain uncertainty/HOLD. The same guard
expands the broadphase so a near-boundary triangle cannot be silently
excluded. This is conservative numerical engineering for the stored
coordinate scale, not a formal arbitrary-precision distance theorem.
The exact determinant is only a source-plane sign theorem, not full
arbitrary-precision contact computation.

A single `continuous_hold` predicate now aggregates radius uncertainty/
collision, source status, microcrossings, other first-span hits, centreline
signs, intersection/uncertainty and wrong departure. Existing discrete
counts remain separate vetoes. Neither an unresolved rounding event nor
a near-parallel contact can be considered an accepted curve merely because
the exposed-radius test is clear.

## 3. Measured small controls

All seven predecessor synthetic geometric groups still pass. Ten new
synthetic regression groups passed on the existing NumPy/Python environment:

- exact independent-review 5µm source-coplanar counterexample now HOLD
  although its exposed-radius intervals remain clear;
- 0.3µm source inside-to-out rounding crossing now explicit HOLD;
- positive control: exact source attachment with outward 5µm first span,
  clear exposed radii and no adjacent triangle contact, accepted by the
  research centreline and radius predicate;
- near-parallel source departure and a second face crossed by a short
  first span both HOLD;
- NaN/±infinity in points, radii, pose and ray inputs, negative radii and
  invalid triangle batch: explicit refusal, never SAFE;
- exact ±0.1µm distance-band boundaries and an additional fraction of
  numeric margin: uncertainty; controls beyond both margins still
  distinguish safe/collision;
- ill-conditioned nearby triangle: no unverified face-clear proof;
- near-parallel non-root segment contact: uncertainty;
- overflow-class finite coordinates/radii: explicit refusal;
- exact source-plane attachment along an adjacent face: adjacent contact
  cannot be treated as the allowed source attachment.

These are tests of the contact audit. They are not actual native groom/art
passes. No previous real 71-row labels have been recomputed with this new
source-root predicate; the 34 actual collision witnesses remain a reason
to reject the prior groom, and old root-storage events are additionally
recognized as HOLD by the new logic.

## Before any next physical emergence design

For a straight source-face departure, while orthogonal projection lies
strictly within that face, an attached root's normal displacement at
the existing arclength s=2r₀ is s sin(theta), allowing for the actual
signed root offset. The necessary local face condition is approximately
sin(theta) ≥ r(s)/s, near 30° with root radius nearly constant. This is a
local necessary witness, not a global sufficiency condition when the
trajectory curves, projects beyond the finite face, encounters adjacent
triangles, or has a different radius distribution. A later candidate
must keep every root and radius, meet the real Euclidean clearance at
2r without changing the exception, preserve the existing departure/arc/
added-turn/shape bounds, and solve the mid-shaft crossings separately.
Both old engineering proxy and corrected continuous research gate remain
reported and veto adoption. No further actual grooming candidate in this
commit.
