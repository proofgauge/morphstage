# One proximal sleeve material freedom before collision — HOLD

2026-12-25 JST. Parent source research `1d9715286ccc6c89738317504c4fd61198ae0312`.
Diagnostic-only candidate on the same **unaccepted** genuine
athletic GNM C/B/D right-arm 135° overhead pose at .36s. It
changes neither body, joint matrices, underlying neutral
wardrobe pattern, source indices, old collision solver,
other clothes, accepted production, nor main. One candidate,
no new physical parameters, cost, package installation or
new pressure/collision thresholds.

Primary physical motivation already inspected in e06ce50:
[Makabe et al. 1988 real marked blouse photo and motion relief](https://www.jstage.jst.go.jp/article/senshoshi1960/29/8/29_8_322/_pdf/-char/en#page=6),
[Shimizu et al. 1992 sleeve cap, width and pressure experiment](https://www.jstage.jst.go.jp/article/fiber1944/48/7/48_7_350/_pdf/-char/en#page=2).
These actual studies motivate localized material allowance
and freedom at armhole/axilla rather than copying skin motion
or uniformly squeezing the sleeve's diameter. No literal
pattern, textile coefficient or photographs copied.

## One geometric freedom distinct from contact-surface following

The sports shirt's existing body-derived shell and skin
weights are not a sewn cloth model. Earlier actual diagnostics
isolated extreme deformation in the shared shoulder-source
LBS and additional nearest vertex projection. In this
candidate retain the full fixed material chart, same indices,
all five existing material-path vertices and cuff, plus
the surrounding seam/other rows. A local sleeve may follow
the actual upper-arm frame with additional material freedom
rather than matching skin-source movements exactly.

Compute the real rigid transform of the entire neutral
material chart by the unchanged **right humerus bone**.
Subtract that rigid component from its old material LBS
positions, leaving a residual (r_i). On the actual selected
1,069 free proximal right sleeve vertices, take 64 Jacobi
steps averaging **residuals** with positive reciprocal
neutral material edge length weights on the immutable graph:

```
r_i <- sum_j (r_j / L_ij) / sum_j (1 / L_ij)
x_i = rigid_i + r_i
```

Every outside row, all five material paths and cuff carry
the old residual as a fixed positional boundary; no nearest
skin position is used as a new target, no body deformation,
weights, source, topology, pattern dimensions or skeleton are
modified. All 6,399 nonfree top rows unchanged exactly, also
after standard unmodified collision. One restricted geometric
freedom, not a calibrated cloth seam/material constitutive law,
new motion, or actual physics. We use only the old material LBS
before collision and fixed neutral topology. All old collision
projections including source, closest real skin and other-layer
handling are applied byte-for-byte as before.

64 Jacobi sweeps are an **ours** geometric diagnostic choice.
Residual smoothness metric (not stress/energy) 506.570 → 482.051;
the residual would still update at most .720mm with another
step, so no full harmonic convergence or physical guarantee.
Maximum pre-collision vertex movement 78.375mm and final
67.951mm are excessive.

## Actual exact comparison

Reconstructed authorized Body4.0 weight checksum
262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353
and the same prior D SHA
3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a.
Body, rest, joints, rotations, all other garments and all
exterior top positions byte-identical; all source IDs,
material indices and original skinning weights unchanged.
Five fixed sleeve paths remain byte-exact in final actual posed
candidate; shortest length 307.412689mm both. Their respective
lower reference lengths also measured. True cuff and mid
section widths remain exact relative to the old raised pose.
The actual root width is NOT maintained.

| Measure | Old raised | Candidate |
|---|---:|---:|
| Before old collision, maximum arm edge ratio | 26.881 | 5.956 |
| Final maximum arm edge ratio | 43.695 | 13.874 |
| Final RMS absolute arm edge length error (mm) | 5.171 | 4.769 |
| Final p95 absolute log arm edge ratio | .617080 | **.730892** |
| Incident face p95 abs(log area ratio) | 1.652789 | **1.809447** |
| Root major section (mm; lower 192.6578) | 196.8495 | **178.8042** |
| Root minor section (mm; lower 158.2866) | 155.5255 | **151.0400** |

Reducing the most over-stretched edge and residual smoothness
does not restore the material as a whole. Many edge compressions
and face area errors increase; 142 affected triangle normals
oppose their previous posed normals (dot<=0, large local
orientation warning, not a universal intrinsic fold criterion).

Legacy vertex source-normal and layer tests PASS/PASS both.
True finite geometry is worse:
| Whole 2264 proximal incident faces, actual body | Old | Candidate | Introduced pair IDs |
|---|---:|---:|---:|
| Body strict face crossing | 280 | **361** | **339** |
| Body 8mm deficit | 3579 | **5703** | **4826** |
| Uncertain 0.01mm band | 39 | **211** | **211** |
| Affected nonadjacent strict self crossing | 412 | **802** | **766** |
| Bottom-layer 6mm crossing / deficit | 0/0 | 0/0 | 0 |

New explicit accelerated research diagnostic
[56b3915](https://github.com/proofgauge/morphstage/commit/56b3915cc022c47caa7444e12b67a330bfa008a6)
is kept in that separate research branch, not integrated here.
Old broadphase pairs 27,738; candidate 42,484. Both contact
identities and counts for the **361 crossings and 5,703
deficits** were independently replayed with the prior
finite VF/EE/strict EF probe from e06ce50 on the same wide
affected source set: symmetric set differences **zero**.
No out-of-domain fast-path issue is needed for this result.
For self we retained prior strict nonadjacent finite face probe,
without claiming coplanar/adjacent or swept self clearance.
The 8/6mm actual distances and source-shell14 legacy checks
are unchanged. Count pairs, not individual vertices or
distinct dynamic events. All new contacts are harmful even
where old contacts disappear.

Old full actual top position SHA
3421a6df5026c992ca5293e11f6ee18bf285c9da33d479bb5f6aefe32d8bb725;
candidate SHA
98b6e04bb0c9cec7405845bff2763b6d4c5e064ea2a5a0e47ead53124e36a826.

## Same actual mesh visual comparison (HOLD, not a production beauty render)

![Actual same-scale CPU geometry diagnostic, old top row; candidate bottom row](evidence/overhead-material-freedom-hold.jpg)

960x680 real evaluated mesh depth-tested geometric diagnostic, old
top row/candidate bottom row, front left / −45° right. Identical
camera aperture, fixed directional lighting, debug material
colors, orientation and crop, same GNM body and actual garment
triangles. Not a photo reference or photorealistic Blender
material render. No generative image substitution. The cuff
silhouette is essentially identical, as required by the fixed
material paths/exterior, but the candidate has stronger sharp
fold/point and local dark shoulder-axilla crease artifacts
and contracts the sleeve root too much. Both still have
uncomfortable rough anatomical/shell appearance. Face/hair,
opposite sleeve and other clothing are identical and outside
this candidate. The diagnostic cannot show all internal
crossings; a small-looking contour difference is not an
improvement in geometry or realistic drape.

Derived render from Google's GNM Body4.0, fixed
[source revision](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781)
and [model card](https://huggingface.co/google/gnm-v4).
Source license Apache 2.0 and official provenance as retained
in the repository/source pack. No raw mesh, weights, photo or
external model geometry stored here. The JPEG is a diagnostic
derivative only. SHA-256
9385a26f40675667ce26000ec23c525eba9ba536a3b4e91248a8d6b271724d6c.

## Decision — strongest remaining faults

**HOLD, reject.** The same body's high elevation geometry remains
unaccepted (119 newly intersecting right arm skin pairs in
the earlier source study). This new cloth-only degree of
freedom does not repair it.

1. Strict skin crossings and 8mm deficit pairs worsen substantially;
   self intersections and large face rotations also increase.
2. A reduction in worst edge ratio trades against p95/area loss and
   root narrowing beyond the lower reference; length paths alone
   would conceal visual/material failure. The matching actual
   image does not show realistic natural free sleeve.
3. The existing garment is a skin-shell, with an unvalidated
   fixed shape near the armscye and no measured sewn construction,
   calibrated material or shoulder girdle deformation field.
   This one static harmonic freedom is not a true contact-material
   solution, cannot establish wind effect, motion, or other bodies.

Do not repeat arbitrary smoothing, contact suppression, sleeve
radius changes or tune to narrower image. The material pattern
must be independently designed to have physically needed motion
allowance, then tested with true finite body/cloth/seam/material
constraints simultaneously. Do not loosen any old point gate.
Neither previous branch nor main changed.

Reproduction from this source-only research branch and separate
trusted 56b3915 diagnostic checkout, official source/weights
already authorized locally:
```sh
PYTHONPATH=/path/to/56b3915/tools:/path/to/pinned/google/GNM python tools/diagnose_overhead_material_freedom.py \
 --weights /private/gnm_body.npz --asset-dir /private/legacy-pack --draw
```
The optional existing Pillow dependency is solely for JPEG encoding.
First numeric run completed all measurements but visual encoding
could not import Pillow in the chosen venv; used already present
system Pillow without installation and ran same candidate again,
added exact final hashes and independent finite pair identity
probe. Final actual script exit 0; no parameter changes,
raw assets or further candidate trial. Elapsed approximately
six minutes including numeric rerun and matched shape rendering.
