# Independent Studio optical shader / lifecycle audit — HOLD

26 December not assumed; reviewed 25 December 2026 JST. Exact source
[`aefa999`](https://github.com/proofgauge/morphstage/commit/aefa999b73b5e55db1fac19558203a3a5ab02999),
pinned installed Three **0.172.0 / REVISION 172**. No WebGL context,
shader compiler, local real browser, frame rendering, GPU memory
measurement, or full CI was run by this audit. The producing root
independently created the formal optical pack and observed that the
actual Blender GnmScene runtime render exactly matched the earlier
continuous-boundary prototype in all RGB pixels. That is separate
Blender evidence; it is not a Studio visual result.

## Pinned standard shader assembly

The actual `ShaderLib.standard` vertex and fragment includes each had
the intended unique anchor. Expanded all nested stock Three ShaderChunk
includes; each optical attribute/varying/function declaration occurred
once, with vertex assignment inside main and fragment weights in scope
before the roughness override. Three's own WebGLProgram r172 GLSL3
prefix defines attribute=in and vertex varying=out, fragment varying=in,
so there is no syntactic mismatch from the custom attribute/varying
spelling used in standard shaders. The default WebGLCapabilities precision
is highp; no actual GPU precision was measured.

In fragment main, `diffuseColor=vec4(diffuse,opacity)` precedes map/color
chunks; custom local-direction color is immediately after color_fragment.
`roughnessFactor = roughness` is declared in roughnessmap_fragment and
the override then precedes `material.roughness = max(roughnessFactor,
0.0525)` in physical lighting. Original roughness endpoints .18/.22/.28
all exceed that lower clamp. Only actual eye indices read the optional
attribute; original local direction interpolation remains source-local,
and pairwise hemispheric validation prevents a zero interpolated vector.
No custom attribute or material is assigned to cornea geometry.

The fixed optical program cache key is valid for this **unchanging**
shader source; authored per-actor iris color and optical edges are
uniforms. In Three r172 WebGLRenderer getProgram, each material gets its
own programs map/properties/uniforms and calls onBeforeCompile when a
new program key is needed for that material. The underlying global
compiled program may be shared. Different eye colors must not share
mutable uniform objects, and the numerical check confirms that they do
not. Current React code includes props.eyeColor in the full parts
useMemo dependency list, so editing the iris does construct a new
material with the new authored uniform. An unchanged cached material
would not pick up a change to the ordinary .color field as an iris
color, nor does version bump necessarily rerun onBeforeCompile for a
cached program. No stale-color claim is made for the present rebuild
path. A future reuse design should explicitly keep a stable iris Color
uniform reference and update only that authored value. Do not call
a per-frame needsUpdate a guaranteed GPU compile: r172 may reuse its
cached program even though the version forces repeated program lookup.

## Dark presentation regression

The existing Humanoid `applyPresentation` (lines 46–67) multiplies
colored.material.color by 0.22 in silhouette mode. In the optical
extension the standard material starts white, but its fragment code
overwrites `diffuseColor.rgb = mix(...)` with iris/pupil/sclera uniform
colors. This discards the current standard diffuse tint, so a
photoreal optical eye ignores the existing silhouette color darkening
while its original cornea and ordinary nonoptical materials still
receive that tint. Shadow-only has colorWrite=false and is unchanged.
The old effect itself repeatedly multiplies ordinary materials each
frame and does not consistently restore them on exit from silhouette;
that baseline issue was not introduced by optical data. Do not silently
change legacy behavior in a new optical candidate.

A minimal optional-only correction is to multiply the existing diffuse
RGB by the boundary palette instead of replacing it, keeping ordinary
white base behavior identically the same, and reset **only the new
optical material's presentation tint to white** before each existing
presentation invocation. This applies the existing 0.22 once per
silhouette frame and restores neutral tint on normal/shadow transitions,
without touching authored iris uniforms or any old material group.
The conditional shader-only program key should be changed for the new
shader code to prevent mixed-cache reuse.

## Lifecycle and scope limitations

The useMemo currently depends on asset, anatomy, look, skinHex, eyeColor
and hairColor, so each user color change regenerates the entire static
parts object, not just the iris uniform. The optical attribute alone is
445,260 bytes per actor, in addition to the old full position and normal
arrays repeated over each mesh. The effect's setup/cleanup calls
root.clear() and manually adds parts, but never disposes the replaced
static geometry/materials. A direct Three r172 object test verifies
clear() removed the child but produced zero geometry/material dispose
events; explicit dispose produced both events. Three's WebGLGeometries
and WebGLRenderer release those buffers/program references at dispose
events. R3F's removeChild recursively disposes reconciler instance
children; these manually added meshes are not such children. Thus the
existing ownership scheme does not explicitly release old optical
buffers/material references on edit/unmount, though no rendered GPU
memory measurement was available. Separate similarly preexisting
garments.clear() each frame drops prior garment meshes without disposal;
do not bundle broad unrelated changes into the boundary candidate.

Propose a separate, independently tested owned-resource disposal and
stable uniform update patch. Dispose only the replaced owned geometry
and material sets (avoid duplicate disposal/shared assets), keep
React development cleanup/setup re-entry safe, and verify actual
identity and disposal on swatch edits and look switches when a browser
exists. It is not part of the optional dark presentation fix.

The archived GLB export path is a separately constructed static skin-only
mesh, not this live shader; no new GLB material serialization concern.
For others looks the optical path is not selected. Legacy no-pupil or
ordinary pupil pack still takes the original eyeMaterialGroups or iris
material path, with unchanged explicit cutoffs. Cornea settings
(white/transmission/roughness/IOR/thickness in photoreal; old alternate
transparent material for other looks) and geometry are unmodified in
aefa999. No external light, map or radial texture is added.

## Small independent execution

The separate research script `packages/studio/tests/eye-optical-lifecycle-audit.ts`
contains four assembly/ownership/adverse-witness checks. It is not a
normal *.test.ts and does not introduce a green CI gate for the defect.
Copy to a temporary *.test.ts in an isolated checkout and run with the
existing pinned Vitest if needed. The four diagnostic checks plus the
two preexisting optical shader/weight tests passed (6/6). The first
assembly attempt had an inaccurate expectation of the stock
roughness-consumer string; the harness was corrected to verify r172's
actual max(roughnessFactor,0.0525) consumer, without changing
product shader. It also verifies unknown-anchor rejection rather than
pretending an unsupported shader was assembled.
The tests establish code assembly, isolated color data, and the two
adverse witnesses, not WebGL compile/link, visual approval, or memory
measurements.

**HOLD.** Optical source and authored numeric behavior remains promising.
The dark presentation defect and generic resource ownership limits must
be separately addressed; actual Studio shader compilation and visual
comparisons still unavailable. Neither the formally identical Blender
render nor these source-level controls establish Studio artistic parity.
Do not merge or alter PR23/24/main.
