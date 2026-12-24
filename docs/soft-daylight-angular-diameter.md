# Optional Blender-only soft-daylight angular diameter

**Candidate, not a new default.** The exact fixed-portrait experiment
[2367fa6eb2515c70d780a2f4592104434ba1bef2](https://github.com/proofgauge/morphstage/blob/2367fa6eb2515c70d780a2f4592104434ba1bef2/docs/portrait-regional-tone-extended-key-20261225.md)
isolated the directional key's finite angular diameter, not a skin or
eye geometry change. Current candidate based on main
`6413c02fa7c0965f87d2a03e722037fe7ba79347` (knee corrective scope
change); every relevant original source/test file blob was verified
identical to previously measured main 6dbea. No geometry, morphology,
motion, camera, shading, source weights or assets are changed here.

## Authored opt-in

Add this optional member to an ordinary photoreal **Blender Cycles**
soft_daylight scene intended for actual image/MP4 rendering:

```json
"lighting": {
  "preset": "soft_daylight",
  "hdri_strength": 0.6,
  "sun": {
    "angular_diameter_deg": 12
  }
}
```

The remaining scene and `render.engine: "cycles"`,
`render.format: "png_seq"` or `"mp4"` must be valid existing
morphstage v1. Every explicitly declared look must be `photoreal`;
normal stage presentation only (omitted means normal). This is an
effective extended *directional key*, not the apparent physical size
of the astronomical Sun. The degree unit is angular **diameter**
(not radius). An explicit zero is permitted; omission alone retains
historical 0.009 radians (~0.516°).

[Blender SunLight API](https://docs.blender.org/api/4.3/bpy.types.SunLight.html)
defines `SunLight.angle` in radians as angular diameter. Actual local
Blender 4.3.2 RNA endpoints verified 0 and 3.141592741… radians.
Therefore the scene input admits only finite JSON numbers in [0,180]
degrees; the implementation assigns `math.radians(value)` only to
`MS_Sun.data.angle` in the soft_daylight branch. It does not change
the sun direction, energy, color, world/background, exposure, fill,
shadow lift, materials, areas, or camera. No special default in
preset data, no automatic normalization or clamping of an invalid
option. The artistic 12° comparison is the tested example, not a
claim that every angle yields useful imagery.

Scope restrictions are deliberate because other looks and presets use
different lights, silhouette/shadow-only presentation clears the
lighting rig, and untested Eevee/GLB/FBX/skip-render could otherwise
ignore or misrepresent this authored setting. Only explicit use of the
new field activates the restrictions; omission leaves ordinary
existing scenes untouched. Invalid null, booleans, strings, NaN,
infinite, negative or >180 values and unsupported preset/look/render/
presentation combinations fail explicitly. The schema conditional,
Python scene validator and post-CLI-override guard agree; the low-level
Blender lighting function checks preset/look/value before changing
any world or lights. Stage/plate matching existing behavior retained.

### Studio limitation, no misleading preview

Studio uses a Three.js `directionalLight` for soft_daylight, not
Blender's finite sun angular diameter. There is no demonstrated
renderer-equivalent option, and a shadow-map blur radius is not the
same physical parameter. The shared type records the optional
Blender-only property, but Studio `resolveLighting` rejects its
explicit presence. The existing import UI reports the specific message:
`lighting.sun.angular_diameter_deg is Blender Cycles-only; Studio
preview does not support it (Blender専用・Studio非対応).`
It does not load a scene that falsely claims to honor the parameter,
discard it silently, expose an ineffectual slider, or overwrite the
previous loaded scene. For Studio editing use a scene without the
Blender-only property and add it back explicitly in the Blender scene
JSON if required. Compatible existing Studio scene imports/exports
are unchanged.

## Evidence

Original portrait experiment (independent root QA, same private actor,
geometry/material/eyes/cornea/camera/world/exposure/seed=47, 800²24
samples, field tested by direct Blender angle assignment): 0.009 rad
vs 12° = 0.2094395161 rad, energy3.68 and rotation unchanged. Root and
independent reviewer viewed the pair, and the old hard cast boundaries
over nose/mouth are visibly softer; I also examined the same local
matched pair. Four fixed nasal edge max-slope reductions 37–55% with
lit cheek/forehead close to baseline and unchanged background.
These primary visual and numerical facts are documented in the linked
experiment; the candidate integration below only exposes exactly
that existing single property. No root portrait files, photos,
source arrays, textures or raw assets uploaded.

Candidate source checks:
- In-memory exact patched Python modules and test functions:
  **45 new angular-diameter tests, 4 existing lighting tests, 21
  existing schema tests (all existing presets), 70/70 passed.**
  Checks legal values 0/.5/12/180, invalid numeric/string/null/bool/
  finite cases, unsupported scope, schema/runtime agreement, old
  scene restored when optional field removed, CLI-override guard,
  optional property absent for every default, and no lighting
  mutation on invalid setup. This was direct test-function
  execution in the read-only child environment against patched
  source; not claimed as full pytest suite/CI.
- Actual bundled Studio `parseScene` with candidate lighting module:
  7/7 explicit field values rejected with the clear unsupported
  Studio message, ordinary soft-daylight without field remains
  accepted and property absent; original input unchanged. The
  dedicated regression is also added to the existing Studio
  scene_contract Vitest file. Full repository Studio test/typecheck
  and CI on exact branch still required independently.
- Actual **Blender 4.3.2** default regression matrix: 10 presets ×
  19 looks = 190 combinations. Baseline (pinned main lighting blob)
  versus candidate without field matched resolved dict, actual light
  object name/type/location/rotation/energy/color/size/angle and
  background color/strength exactly in all 190. This compares real
  created Blender light data, not source text alone.
- Explicit 12° case: actual `MS_Sun.data.angle` .008999999612569809
  -> .20943951606750488 radians. Only this single angle field in
  the real light snapshot differs. World, sky light, direction,
  color and energy exact. Actual 0 and 180° RNA endpoints accepted
  within float32 precision. Four direct invalid scene scope/value
  examples leave existing world and lights unchanged.
- Actual candidate source small 96×96 Cycles CPU, 8 samples,
  reference sphere and plane, fixed camera/seed: default and 12°
  both finished, actual angle readback verified. Headless read-only
  Blender exposes zero Render Result pixels; no new image-difference
  or portrait-quality claim from that probe. The matched private
  root portrait experiment is the visual basis. Exact branch
  portrait rerender is a proposed independent final review, not
  represented as completed by this child.

Optional actual test command with an unmodified main lighting.py
(`1e72e0a36ac7905b57722a5bc4c7c0505cc2def2` blob):

```sh
blender -b -t 2 -P tools/check_soft_daylight_angular_diameter.py -- \
  --baseline /path/to/pinned-main/blender/lib/lighting.py --tiny-render
```

Baseline main source is checked by Git blob hash, not downloaded by
the tool. The diagnostic creates only a local scene, and does not
write an image or require extra packages. CI should run
`tests/test_sun_angular_diameter.py`, existing schema/lighting
tests, Studio tests and typecheck using the normal repo workflow;
no workflow, package, rate or dependency changes proposed.

## Limitations / review decision

1. Actual existing face remains waxy and uniform; softening a key
   does not fix skin scattering detail, facial expression, eye
   anatomy, hair/eyebrows or general human realism.
2. A broad 12° directional key is a specific artistic soft-source
   proxy, not physical sunlight; no lighting recipe is universally
   better. Other angles/poses/cameras, shadow staging, Eevee and
   nonphotoreal looks are not visually calibrated.
3. Studio cannot preview the authored angle; unsupported import
   explicitly refuses instead of misrepresenting it. Actual exact
   branch render and full tests/CI remain independent acceptance
   steps; 7/10 independent visual scores not asserted.

No default angle change, main merge, new assets or paid compute.
Candidate acceptance and any promotion remain root review decisions.
