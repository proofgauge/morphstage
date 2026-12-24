# GLB export contract

Three export routes and a bake-copy step serve different purposes. These are the current
experimental contracts, not promises of production character assets.

| Route | What is written | Not included |
| --- | --- | --- |
| `tools/export_gnm.py` | `assets/gnm/gnm_body.glb` (also copied to the Studio pack): a neutral GNM body with 20 morph deltas and 10 locally authored corrective targets, each initially weighted zero | A connected glTF skin, a self-contained skeleton, automatic corrective activation, animation, clothing |
| `tools/bake_assets.py` (default GNM path) | Identical copies of that GLB as `gnm_body.glb` and `human_base.glb`, together with the source manifest details, license and NOTICE | New deformation, clothing, pose, or animation baking |
| Studio **Export body GLB** | Static selected body proportions, skin mesh and material with recipe metadata | Editable morph target library, posture/clip pose, rig, clothing, scene |
| Blender `render.format=glb` or `fbx` / `--skip-render` | Evaluated scene at time zero, with meshes and scene objects built by the headless renderer | A baked character clip, character armature, or morph controls |

The optional asset-copy paths of `bake_assets.py` are separate from the default
GNM path. Its default copy does not turn a neutral asset into a rig. The Blender
CLI accepts the legacy `--glb` argument, but currently does not use that path
to import a mesh; it loads the normal GNM runtime pack. Use scene JSON for
editing and hand-off, not a GLB as a replacement for the JSON and pack.

## Current interoperation limits

The exported neutral GLB has POSITION, NORMAL, TEXCOORD_0, JOINTS_0, WEIGHTS_0,
indices and named POSITION deltas. However, its single mesh node has no
`skin` reference, no `skins` array, no joint hierarchy, and no inverse bind
matrix accessor. The joint indices and weights are copied data, not a usable
skin in this file. The separate `body.bin` / `body.json` and `rig.json` runtime
pack drives Morphstage's own deformation. An optional complete `jointMorphs`
endpoint table carries official identity-specific bind deltas in that pack,
not a connected GLB skin. Re-export the verified source pack to enable it;
legacy packs retain the fixed neutral bind. This does not change the neutral
GLB or the Studio static body export. The
[Khronos glTF specification, skins](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#skins)
defines the references needed to connect a skin; the
[reference validator's warning](https://github.com/KhronosGroup/glTF-Validator/blob/main/ISSUES.md)
`NODE_SKINNED_MESH_WITHOUT_SKIN` is relevant here. This is a known limitation
from inspecting the writer, not a report from running the validator.

The baked-copy regression is designed to compare both output files with the
source GLB byte for byte and parse its JSON/BIN chunks, checking attribute and
morph payloads against the corresponding runtime-pack bytes. It is a
representation check, not a validator, animation test or render quality gate.
The existing full real-pack tests must still pass. Actual third-party GLB
import and rendered visual review remain separate acceptance work.

## Future rigged GLB (not implemented)

Preserve existing filenames, source pack, scene JSON, neutral geometry, morph
names and default values. Add a separate explicitly named rigged export first,
rather than introducing a new meaning for the existing unconnected GLB:

1. Take the 64 control names, bind positions and parent hierarchy from the
   verified GNM runtime pack, and its four-weight influences. Check the actual
   parent tree, joint indices, finite values, and normalized nonnegative
   weights. Use the project's Y-up coordinates.
2. Build joint nodes in the same control order, use parent-relative bind
   transforms (with a consistently defined joint axis convention), and a
   `skin.joints` array mapping those indices to node indices. Derive each
   float32 MAT4 inverse bind transform from the same global bind transforms;
   encode matrices in glTF column-major order. Connect the mesh node to the
   skin and include both mesh and skeleton in its scene. If needed, normalize
   zero-weight joint indices only in the standalone rigged export.
3. Verify reconstructed global bind transforms, inverse products and neutral
   vertex equality against the source pack. Independently compute and compare
   a nonzero joint pose, including a weighted boundary and child joint, with
   Morphstage's existing linear skinning convention. Compare raw skinning
   without automatically triggered correctives; their composition and the
   behavior of proportion morphs that move bind joints require separate gates.
4. Run the real official-pack regression and an authorized Khronos validator,
   then import and pose the result in a glTF viewer or Blender. Verify actual
   geometry, names, skinning, and the intended base/posed shape. A structural
   parser alone cannot establish successful interoperability.

This would represent Morphstage's existing 64-joint approximation, not the
official full GNM deformation rig, and would not add animation tracks,
automatic ROM/pose-corrective behavior, wardrobe or material fidelity by
itself. Keep any such claims out until the corresponding real tests pass.
