# Weighted IK full-body visual comparison (explicit preview, not adoption)

This is a standalone comparison entry point. The existing shipped
`blender/morphstage_render.py`, browser Studio and ordinary walk remain
unchanged. Importing the preview modules does not patch production.
The underlying weighted contact prototype passed its actual local foot
contact/floor residual checks but did not pass all prior gait gates
(heel-rise, post-toe-off clearance and the legacy per-cycle stride
comparison). See [the retained evidence and limitations](walk-deterministic-ik.md).
Do not distribute this as a finished animation feature.

## Repeat the same side-view scene

Use the same verified official GNM runtime pack, the same tested Blender/bpy
runtime, the same scene JSON, render engine, frame rate, camera, morphs,
wardrobe, lighting and a **different output directory**. For an existing
PNG-sequence scene, for example:

```bash
# Baseline (existing renderer; keep its existing output)
blender -b -P blender/morphstage_render.py -- /path/to/scene.json --out /path/to/baseline

# Comparison-only adapter
MORPHSTAGE_PREVIEW_TOE_ROLL=48 blender -b -P blender/preview_weighted_walk.py -- /path/to/scene.json --out /path/to/ik-preview
```

With an already available standalone real bpy Python interpreter, the same
scripts may be invoked using that interpreter instead of the Blender CLI:

```bash
MORPHSTAGE_PREVIEW_TOE_ROLL=48 /path/to/python blender/preview_weighted_walk.py -- /path/to/scene.json --out /path/to/ik-preview
```

No additional model, dataset, audio, paid API, render dependency or download
is required by this hook. Do not overwrite the baseline. Use the exact same
existing scene for an initial comparison (including a low-frame-rate animatic
if that is the baseline). A subsequent full-cycle review should create a
matched scene for **both** variants with a fixed world camera, 2.16 s duration
or more, and 24/30/60 FPS as needed. Keep source PNGs and review at their
actual presentation rate; no speed change, frame smoothing, camera following
or trim designed to conceal motion defects.

Only one direct ordinary walk or walk_cycle with no authored pose/posture,
limp, sequence or external motion, and no nonzero placement is supported.
The toe roll environment setting affects this comparison only; the isolated
solver's default remains 20 degrees. The 48 degree comparison is motivated
by measured MTP dorsiflexion during human push-off in
[Scientific Reports (2016), Table 1](https://www.nature.com/articles/srep30532),
not a measured subject's fitted gait and not a universal anatomical target.
The GNM approximation uses one toe axis and the existing pack has no toe ROM
definition. A visually unnatural or failing 48-degree result is not an
acceptance decision. Do not increase roll merely to pass a legacy numerical
threshold.

## Shared body, garments and real contact

For each frame the hook uses the same GNM asset and the scene's true body
morphs. Calibrate the whole foot source correspondence against the scene's static
morphed shape; use actual weighted skinning in the bounded contact solve with full
pose corrective weights. Build the existing upper-body pose around neutral
hips, align its hips position to the same deterministic pelvis translation,
and replace the left/right thigh, knee, ankle and toe transforms with the
solved global leg transforms. The original full-body skinning, rest mesh
morphs, wardrobe, hair and garment collision path are otherwise reused.
Keep the undelivered upper-body arm adduction/swing, pelvis rotation and
material deficiencies visible; no artificial sleeve/hand or silhouette
correction has been added. The existing plant step is suppressed **only**
for this explicit preview because the actual feet are already positioned
by the contact solver. This avoids moving both whole body and garments a
second time.

The returned frame is rejected if the full body's source foot vertices differ
from those used in the solver, if the sole penetrates beyond the agreed
round-off allowance, if a scheduled anchor or primary contact floats beyond
its existing strict tolerance, or if local ankle flex exceeds the current
rig ROM. The frame log `MORPHSTAGE_WEIGHTED_PREVIEW_FRAME` includes these
measurements, the exact root, actual per-foot heel-rise proxy and contact
state. These are frame-level checks, **not** proof of a good full motion.
The unresolved upper-body, reciprocal arm swing, leg-to-garment deformation,
natural heel roll, trajectory amplitude, clearance and legacy comparison
gates still require independent real motion review. Footwear support is not
modeled separately.

Targeted read-only full-body smoke on the genuine official pack and the
existing muscular sport-set side-view scene, using this source logic and
48-degree comparison, evaluated 3 actual times (0, 0.6696, 0.8208 s).
All returned 37,105 body vertices and real top/bottom garment layers;
source-foot/full-body skin difference was exactly 0 m, the contact solver
converged in two iterations, and measured scheduled-contact floor/target
residuals were below 1.2e-7 leg lengths. This is not a rendered sequence,
a test of every frame, an official full CI pass or a visual quality claim.
