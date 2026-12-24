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
