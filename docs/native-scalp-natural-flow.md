# Experimental natural soft-part/whorl guide flow — HOLD

Built on the independently tested curvature-adaptive native arc experiment.
The default `flow="legacy"` preserves the existing guide solver and its
material. Two explicit opt-in longer-hair modes, `natural_part_left` and
`natural_part_right`, define a mild continuous tangent field from the actual
posed bilateral eye/crown frame, a small off-centre crown whorl, a smooth
front part, geometry-relative outward lift and broad ear-side back/down
merge. The groom's source neutral roots, full strand count, original
guide target lengths, real strand physical taper and every existing
contact gate remain. This is authored flow selection, not demographic
inference. There is no new shader, gloss, texture, copied native model or
external dependency. The function's opt-in is not yet a public schema/UI
or default renderer change; a short-hair explicit natural flow request is
currently rejected, not silently ignored.

Inspiration from primary research: Ziering & Krenitsky, *The Ziering Whorl
Classification of Scalp Hair* (2003), https://pubmed.ncbi.nlm.nih.gov/12859380/
studied actual scalp whorl diversity; Marschner et al., *Light Scattering
from Human Hair Fibers* (SIGGRAPH 2003),
https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html
measured direction-dependent individual-fibre scattering. These motivate
authored whorl diversity and preserving the existing native physical
hair shading. No source images or code are reproduced and no universal
whorl or appearance claim is made.

Two local arithmetic tests passed (synthetic ellipsoid only): natural
field unit/outward, finite, distinct selectable modes and rigid head yaw
and translation covariance. Actual guide paths, resulting arc distribution,
strict triangle/ray/radius-sample full-strand checks, and matched
source/length/material/camera artistic comparison remain required.
This branch is not an acceptance, physical long-hair dynamics proof,
continuous collision proof or main/renderer/workflow change.

## Initial actual flow attempt — HOLD

Real new coverage pool, calibrated head body.bin SHA
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
nominal .10m, athletic morph in idle t=0, legacy adaptive versus
`natural_part_left` (same guide target lengths/material). Both 120,000
strands, original guide/all-child radius gate clear, root/tip radii exact,
same guide target lengths. Median native path arc 94.04053→94.04089mm,
but 27 paths outside retained arc ratio [.90,1.18], minimum .82462
(maximum 1.17991). Root byte comparison differed (source binding
unchanged; actual error and spread still to be diagnosed). This is not
length/root retention acceptance.

Crown rise metric 6.747→6.512mm; among lateral roots median maximum
outward excursion 4.164→4.665mm, P95 22.458→22.338mm, P99
26.088→26.554mm, maximum 29.957→32.834mm (worse maximum, no claimed
silhouette improvement). These are geometry metrics, not a render
review. The strict new prefix (8192) contact audit had only three
problem strands and all corrected to zero with no old proxy, arc or
kink failure, maximum correction 1.338mm. This is a useful contact
direction result but cannot excuse the new arc/root/side changes. No
full new style acceptance or main/renderer connection. Rework the flow
strength and source-root representation before any full visual gate.
