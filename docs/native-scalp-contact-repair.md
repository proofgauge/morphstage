# Guide contact repair and actual native control update

This candidate depends on the opt-in native scalp controls; it does not
change the default legacy renderer, other actors, facial groom or asset
format. The first real moving-body candidate correctly refused to render:
at athletic walk t=0, the .035 m guide path had eleven negative local-gap
intermediate points from five frontal medial hairline roots. Seven of those
eleven were also negative when independently checked against the nearest
actual posed head-skin triangles, not just the vertex-normal proxy. Wind was
zero at that frame. All original root IDs and native strand count are
preserved.

The repair applies bounded same-target-clearance offsets only to negatively
signed guide points, smoothly distributes corrections to adjacent guide
nodes, then resamples along their repaired arc. Rare residuals are corrected
directly, not by masking failure; a short distal tail is restored along
its own tangent if contact resampling has excessively shortened it. This is
a local rest-groom geometric repair, not physics. The strict existing guide
and native radius-gap check remains. An additional per-guide arc ratio
guard rejects lengths outside 0.90–1.18 of the intended guide arc. The first
attempted preserved-radius .125 frame reached zero contact failures but
had one ratio 0.899; it was rejected and the affected tail was corrected,
not the threshold. The initially failed actual triangle rows in the t=0
frame were independently rechecked after the local repair: all fourteen
initially negative proxy rows had positive nearest actual triangle sign
(min +0.607 mm). No claim is made about all triangle/curve intersections.

## Actual Blender 4.3.2, genuine athletic walk renderer control proof

Using exact accepted sport wardrobe/sport-pattern code and verified GNM:

| Frame time | Requested nominal length | Actual native curves / points | root readback error | local radius-gap failures | arc ratio range |
|---|---:|---:|---:|---:|---:|
| t=0 | .035 m | 120,000 / 960,000 | 2.33e-10 m | 0 | .960–1.152 |
| t=.125 | .040 m | 120,000 / 960,000 | 1.16e-10 m | 0 | .949–1.061 |
| t=.25 | .040 m | 60,000 / 480,000 | 1.16e-10 m | 0 | .949–1.061 |
| t=.375 | present=false | no scalp object | absent | absent | absent |

The first two evaluations use the same native Blender object pointer.
At t=.125 the authored color was changed to #443322 and actual Principled
Hair color was read back in linear light as (0.0578054, 0.0331048,
0.0159963, 1). At t=.25 density .5 creates a different native object,
explicitly replacing the full-density one. On t=.375 the owned scalp
was removed: no MS_NativeHair object remained in actual Blender. The
existing native position/radius update uses current evaluated body and
the same immutable strand root IDs where density was unchanged. Guide and
child local contact gates passed for these actual frames; no stale object,
automatic fallback or test threshold reduction.

This is a **limited actual geometry and renderer update demonstration**
including live length/color/density/presence changes. It is not a
full rendered-sequence acceptance, all hair styles/lengths, anatomical
eye/face quality, dynamic guide simulation, exact finite-radius
triangle/segment collision or full cloth/body contact guarantee. The
ear-side wisps seen in the .10 m static comparison remain style work.
Actual 3–5+ frame matched renders at unchanged density/length and broader
motion/pose evidence are required before claiming natural motion or
production acceptance. No new dependencies or workflow changes.
