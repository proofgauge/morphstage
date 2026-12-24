# Experimental independent facial-hair regions

This separate local-only assistant to the native scalp groom provides true
native strands for eyebrows, jaw/cheek/chin beard, and moustache. The existing
scene/asset manifest and legacy Blender/Studio rendering paths are unchanged.
It does not add a new external asset, dependency, texture, or download. The
official Body 4.0 archive is read only from an explicitly supplied local path,
checked byte-for-byte by its pinned SHA-256 before pickle-free NumPy reading.
Only the 21 named vertex group masks are retained; source weights and portraits
are not included or re-published.

The original exported "brow" anatomy channel combines outer and middle brows
with the forehead, and the current Studio beard props do not produce geometry.
The diagnostic uses the actual official semantic groups plus neutral skin,
head and head-joint weight restrictions. It excludes brow orbital/middle
groups and actual lip/mouth/eye regions. It is not a user identity or medical
model. The hair density and shaft profile are artistic values informed by
regional variation in [beard density study](https://pmc.ncbi.nlm.nih.gov/articles/PMC6484564/),
[beard and moustache reconstruction](https://pmc.ncbi.nlm.nih.gov/articles/PMC8719972/)
and [eyebrow phototrichography reference](https://pmc.ncbi.nlm.nih.gov/articles/PMC10567046/),
not guarantees of a real person's density or appearance.

| Region | Neutral area | Full independent strands | Nominal length range |
|---|---:|---:|---:|
| Separate left/right brows | 7.608 cm² | 761 | 3–12 mm |
| Jaw, lateral cheek and chin | 96.267 cm² | 6,315 | 0.5–100 mm |
| Moustache | 6.665 cm² | 567 | 0.5–40 mm |

Each region has a separate nested density pool, independent length, its own
presence switch, and a separate native object and user-selected sRGB color.
Density zero or presence false yields an absent bundle. A density or region
change requires explicit object removal/rebuild rather than leaving a prior
native shape visible. There is no production UI or schema switch yet.

## Geometric checks and scope

The native roots are sampled by neutral triangle area and remain at exactly
the same barycentric point of the **current** posed body for every frame.
Direction transfers from rest to posed tangent frame, including expression
and pose. Jaw fibers bend with approximate gravity as length increases.
Brows follow the two lateral arches and moustache fibers sweep laterally.
All region roots are valid head-supported skin with no lip/mouth or eye root.
The previous trial on the lower lip ("soul patch") and upper medial cheek near
the oral commissure intersected oral surfaces under extreme face-depth shape;
we intentionally exclude these subregions for this specific jaw groom instead
of masking or relaxing the intersection test. A truly complete goatee/soul
patch or oral-corner design remains a separate contact-tested task.

The enclosing eyeball sphere check was negative for the three real checked
neutral/expression/morph cases (-0.27, -4.26 and -6.50 mm); that conservative
sphere extends beyond the true eye surface. The actual closed GNM cornea
shell (768 triangles per eye, every edge degree 2) is checked separately with
two point-in-surface ray directions and two-sided segment/triangle tests.
At maximal 12 mm nominal eyebrow length the roots-inside and intersecting
centerline segments are both zero for the three checked real cases. Selected
actual mouth-sock and upper/lower lip triangles have zero centerline
intersections for the final jaw and moustache tested default and maximum
lengths in those same three morph/expression states and head rotation.
These are **specific centerline geometric checks**, not continuous finite-radius
hair/skin, eye/eyelash, oral or cloth collision guarantees. Motion/contact,
curve-smoothing, all facial expressions and actual appearance need further
validation; no production or commercial acceptance.

## Isolated use

```python
from lib.facial_groom import read_verified_facial_groups, prepare_facial_binding, build_facial_strands
from lib.hair_strands import make_native_hair_object, update_native_hair_object
groups = read_verified_facial_groups(path_to_official_local_npz, evaluated["asset"])
brow = prepare_facial_binding(evaluated["asset"], groups, "brows", density=1)
v = build_facial_strands(evaluated["asset"], evaluated["rest"], evaluated["body"], brow, length_m=.006)
obj = make_native_hair_object("ExperimentalBrows", v, "#1b1410")
# For next same-time body evaluation, rebuild v using the same binding and
# update_native_hair_object(obj, v). Do not leave an absent previous object.
```

The proof tests use `GNM_FACIAL_WEIGHTS` to point to the exact verified local
archive. If not set, genuine region tests explicitly skip (unverified);
hash-rejection and intersection primitive tests still run. No test downloads
weights. Future asset-exporter semantic-mask additions require separate
manifest/backward-compatible loader tests and actual pinned official CI;
future Studio preview and independent grow/remove/color controls need exact
contract and actual visual parity rather than a fake same-count claim.
