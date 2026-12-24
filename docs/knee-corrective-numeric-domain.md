# Numeric-domain hardening of authored knee scope (research HOLD)

Independent follow-up to
[72bd26fa](https://github.com/proofgauge/morphstage/commit/72bd26fa4a61439a641b53ce508f441f55f90cb8)
after independent QA identified a malformed finite-float32 input problem.

## Failure and limited repair

Original `axis=(b[f]-b[k]).astype(np.float64)` first subtracted in the
declared float32 dtype. Opposite finite float32 extreme endpoints could
overflow there, leading to NaN in the support taper. A subsequent
`s < 1` comparison would be false and silently leave the old proxy
undeformed. This is not observed in the verified genuine official pack,
but it is invalid behavior of the helper.

The repair computes all source coordinates, weights and subtraction in
float64 first; rejects nonnumeric, empty, unnormalized, nonfinite,
overflowing or unrepresentable intermediates; checks axis, squared
length, offset, projection, normalized taper coordinate, relevant weight,
support bounds, and final proxy output. Overflow and invalid floating
operations are explicitly trapped; an invalid source is never clipped to
a plausible support. This is not anatomical bound fitting.

Direct float64 subtraction without preservation of source precision was
first evaluated. It changed 117 left / 126 right actual proxy rows by
maximum 2.91e−10 / 5.24e−10 m respectively (scope float differences
1.19e−7 / 1.79e−7). That variant is **not adopted**. To preserve the prior
exact source semantics, after computing and checking the difference in
float64, safely round finite axes of narrower declared float source dtype
back to that existing dtype then promote to float64 for the rest of the
calculation. A difference outside the representable source dtype is
rejected, not overflowed. This gives precisely the old checked finite axis
rounding with no unsafe float32 subtraction.

## Actual verification (2026-12-25 JST)

- All six asset-independent tests pass, including previous three and
  three new tests for finite float32 endpoint overflow, finite float64
  subtraction/squared-length/projection overflow, and NaN, empty, and
  unsupported numeric data. These are invented numerical samples, not
  a body/model substitute.
- Loaded the same exact checked official Body 4.0 archive and actual old
  GNM runtime. Directly compared old scoped helper and hardened helper:
  both 37,105-element support vectors are **byte-identical**, zero
  changed rows, max absolute change 0.
- Recomputed all ten scoped result corrective arrays for the same
  verified pack: all ten **byte-identical**, zero changed rows,
  max change 0. No new array bytes, weights, geometry, cloth, IK, timing,
  world anchors or route changes. This exact identity means the earlier
  deterministic 241-point and 50-mesh solver inputs are unchanged; the
  independent full authored-step run is not repeated just to count a test.
- Existing unchanged motion/plant tests passed 15/15 and independent
  existing collision-convergence tests passed 25/25 in the surrounding
  scope research. Full real garment comparisons remain in progress:
  original first 11-case test already passed (1145.72 s), subsequent
  original and candidate full garment tests not yet all complete.
  There is no new full-wardrobe-pass claim.

Independent actual 50-frame visual review of the previous byte-identical
scope result found the step remains visually unnatural (deep knees, static
upper body, flat feet, unresolved physical weight transfer). The numerical
floor improvement does not approve natural locomotion or production use.

No official asset/weights files, network access, new package, paid service,
main merge or existing test/threshold changes.
