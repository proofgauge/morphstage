# Experimental Studio semantic facial groom controls

This isolated Studio-only candidate preserves legacy scene defaults, prior
scalp controls and the existing legacy beard fields (the legacy offline beard
preset is not actually drawn in Studio). It requires the optional
verified semantic selection extension (`tools/export_gnm.py --facial-groom-masks`,
with the official local weights and license as documented in the separate
facial-group-pack candidate). Loader validation establishes structural and
source-label compatibility, not independent authentication of the loaded
pack; the verified local exporter is still necessary. The TypeScript optional loader and shared group
list are the exact extension from `c766d673`; no new source weight or geometry
data is committed. An absent old pack leaves the regular body/legacy scene
available; it does not invent facial hairs from coarse anatomy masks.

New optional Studio character fields, in addition to scalp controls:

- `facial_groom_detail`: `legacy` (default) or `native_strands` (authored offline request; **offline facial wiring not included here**).
- `facial_brows`, `facial_jaw`, `facial_mustache`: each object may specify
  `present` (false by default), `density` (1 default, finite [0,1], zero
  fully absent), `length_m` (brows .006 default, .003–.012; jaw .016 default,
  .0005–.100; moustache .012 default, .0005–.040), and `color` (separate
  sRGB #rrggbb, default #1b1410). Legacy mode retains authored but inactive
  settings. Cast members inherit primary region objects; a member's explicit
  object replaces that whole region and resolves any omitted values to its
  own defaults. Studio edits affect the primary and first shown actor;
  other actors inheriting those fields also update. Counts refer to the
  first shown actor only. Nulls, wrong types, unknown nested keys and out-of-range
  values are rejected rather than silently clamped.
- Native visible requests are accepted only for Cycles PNG sequence/MP4;
  existing body-only GLB is not changed. Python/schema wiring must be
  synchronized before claiming scene portability or actual native facial
  rendering. JSON import/export here preserves authored controls for that
  subsequent integration; it does not imply native output.

The Studio preview constructs stable barycentric guide roots from the actual
verified neutral semantic skin triangles, applying the isolated facial
experiment's head weight, eye/lip/oral, neutral landmark and medial-cheek
exclusions. Preview guides are sampled by triangle area at bounded separate
caps (240 brows, 900 jaw, 180 moustache), with a deterministic nested density
prefix, and posed using the final expression-corrected body surface and local
triangle frame. Each region has independent visibility, color and nominal
length. The geometry is thin visual guide ribbons, **not** native Blender
curves, finite-radius contact or physical hair dynamics, and may have
appearance/contact defects. UI reports actual guide counts separately from
estimated authored native requests (computed from measured neutral selected
triangle area and experimental regional density). No native render or
commercial visual quality is inferred from these counts. Missing semantic
pack or a failed geometric preview clears the guide surfaces, reports the
limitation, and does not show fabricated hair or stale geometry. Existing
anatomical/sculpture looks hide these guides.

New Vitest fixtures check strict field validation, independent controls,
cast object replacement/roundtrip, missing/malformed semantic selections,
real topology-derived barycentric root invariants on a synthetic labelled
geometry fixture, density nesting, nominal length change and explicit
absence. A synthetic fixture is not the verified real source; actual browser
preview on the real optional pack and native offline face motion/render
validation remain required. No added dependency, workflow or main change.
