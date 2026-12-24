# Local visual comparison of the same 36 measured samples

This is a **rendering entry**, not a visual PASS or new animation. It uses
the exact neutral GNM export, exact authenticated original HOLD Take 004
and the successful conditional numeric solver from
[hold-support-roll](hold-support-roll.md). Most importantly, the corrected
matrices are emitted only after that full 36-tick and one-subtick
diagnostic passes; the rendering entry neither edits nor weakens its tests.

The control is the direct calibrated **source lower-body** world rotation
map with original root and original sample clock, applied to the actual
target bones. It is not a measured human photograph, original video,
complete BVH actor or a ROM-approved pose. The upper skeleton is neutral
and exactly equal between the two modes; original upper body movements,
clothing, head motion and hair are not represented. Each mode uses the
same actual GNM mesh, source root, toe map, pose-corrective function and
full linear blend skinning. The raw direct mode does not clamp joint
rotations or solve ankle goals. Shape corrective saturation follows the
existing driver function, as in the checked pose. The corrected mode
uses the precise source-time joint matrices/correctives from the gated
solver, including the previously validated toe map.

## Prespecified snapshots

- 2919: last ambiguous left bearing tick.
- 2925: worst previous penetration/jerk, marker evidence unknown.
- 2933: right heel marker unanimous; not actual force contact.
- 2946 and 2947: measured ticks on either side of the one modeled
  right support-point exchange.

The full-body camera is 900×760, fixed 2.7 m orthographic width. Foot
camera is 960×600, fixed 1.65 m width, low side angle. Both are anchored
to the **mean original 36-tick source root** and same route heading,
slightly forward of the side axis, with no per-frame or per-mode
recentering. The floor is at the unchanged diagnostic height .012 m.
Matched matte clay, a true matte floor, shared key/fill/rim area lights,
CPU Cycles 32 samples, denoising, no depth-of-field, no baked shadows.
The gray anatomy study deliberately has no additional scene props,
clothing or hair, so no garment/camera change can be mistaken for gait
improvement.

On the real CPU dry-run, the full validated solver passed and emitted all
five frames, all 10 complete skinned surfaces finite, root and upper
skeleton equal, all intended foot/full body geometry inside fixed framing
and all corrected weighted feet nonpenetrating under the original gate.
The numeric comparison on these exact full meshes is:

| Source frame | Direct left min (mm) | Direct right min (mm) | Corrected left min (mm) | Corrected right min (mm) |
| --- | ---: | ---: | ---: | ---: |
| 2919 | −28.8411 | +0.8012 | ≈0 | +25.5034 |
| 2925 | −27.3048 | −13.1028 | ≈0 | +7.1677 |
| 2933 | +1.6926 | −22.5765 | +24.3243 | ≈0 |
| 2946 | +45.5101 | −21.7622 | +67.6997 | ≈0 |
| 2947 | +44.2357 | −21.8066 | +66.4263 | ≈0 |

"≈0" here is at nanometre numerical residual scale, not an inflated
contact-accuracy claim. Frame 2925 remains contact-unknown, even if the
modeled foot touches the nonpenetration bound.
Camera projection margins remain positive for both modes at all stills.
No PNG or artistic score was produced in the read-only comparison
preflight; a reviewer must actually run Blender and inspect the stills.

## Local reproducibility

CPU data-only preflight (no file writes):

```sh
python -B tests/render_hold_support_comparison.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```

Blender 4.3.2 background stills, with explicit empty private output
outside the repository (20 PNGs default; use a short subset such as
`--frames 2925 2947` for 8 images):

```sh
blender -b --factory-startup --python tests/render_hold_support_comparison.py -- /local/Walk_Random_Take_004.bvh /local/verified_gnm --out-dir /local/private-stills --frames 2925 2947
```

Files are named `FRAME_full_source_direct.png`,
`FRAME_full_corrected.png`, `FRAME_feet_source_direct.png` and
`FRAME_feet_corrected.png`. Shot order and floor/camera remain unchanged
across candidates. No pose/mesh data, .blend, motion or video files are
exported. Local outputs only, never publish source measurements/meshes or
accidentally include privately rendered files in GitHub.
