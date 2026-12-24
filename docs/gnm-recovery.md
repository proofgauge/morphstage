# Recover the real GNM Body runtime pack

**Status at the 2026-12-24 review:** a fresh checkout still lacks the intended
human mesh, but the approved public CI now prepares and tests the genuine GNM
pack using verified official weights. The guide and the checker do not create,
substitute, download, or publish mesh data. The repository is still a
work-in-progress prototype, not a production character renderer.

For the optional two-eye, identity-matched rotation pivots and the private pack
comparison, see [eye pivots](gnm-eye-pivots.md). Ordinary export remains unchanged.

## Current evidence

At the starting revision `3cafbfeeea99224ab1cbeaf635543f79d58617c6`:

- Both `assets/gnm/` and `packages/studio/public/gnm/` contain matching
  `body.json`, `rig.json`, and a short `LICENSE.GNM.txt` attribution. The
  required `body.bin`, `parts.bin`, and `gnm_body.glb` are absent from both.
- The manifest describes 37,105 vertices, 74,000 triangles, 64 control joints,
  70 body chunks, and five part-index chunks. Its declared binary endpoints
  are 20,148,713 bytes for `body.bin` and 888,000 bytes for `parts.bin`.
  These numbers are metadata, not evidence the binary payload exists or is valid.
- [Existing CI run 51450061114](https://github.com/proofgauge/morphstage/actions/runs/51450061114)
  passed Studio typecheck, tests and build. Python reported **15 failed,
  37 passed**: one missing GLB for baking and fourteen missing `body.bin`
  failures in mesh-dependent tests. The subsequent CLI bake was not executed.
  A frontend build alone does not demonstrate that the runtime mesh loads.
- The handoff states the large GNM files were not included and explicitly
  rejects primitive replacement meshes. The old Git history did not identify
  another committed genuine runtime pack and the existing run contained no
  downloadable artifacts. No release assets were listed. This does not rule
  out a separately retained copy.

Do not replace the absent body with a generated dummy, skip existing
geometry/collision tests, edit expectations to match fabricated data, or
claim the failed bake passed. If a genuine complete pack is recovered from an
authorized source, verify it before trusting or redistributing it.

## Official source and immutable download identity

Use the **body** variant of GNM 4.0, not the separate head model.
These are the source identities established from Google's own material:

| Item | Identity |
| --- | --- |
| Google source package | [google/GNM at 69a73d4e70c0daacdb2af9e71cc8e52260868781](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781) |
| Documented mesh and API | [GNM Body guide at the same revision](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md) |
| Official model card and checksum | [google/gnm-v4](https://huggingface.co/google/gnm-v4), Body 4.0 |
| Model file | `v4_0/gnm_body.npz` |
| SHA-256 published by Google | `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353` |
| Official public CDN path | [google/gnm-v4/resolve/main/v4_0/gnm_body.npz](https://huggingface.co/google/gnm-v4/resolve/main/v4_0/gnm_body.npz) |
| License (source and model weights) | Apache License 2.0; [full text at the fixed source revision](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE) |

The CDN path includes a mutable branch name; the required SHA-256 identifies
the exact expected bytes. Do not accept a different digest merely because
an archive advertises version 4.0. The pinned official package metadata
declares Python 3.12+ and package version 3.0.0; this version label is not
the Body model's version.

The official project exposes a NumPy local-file API
(`gnm_numpy.GNM.from_custom_file(path)`) and an HTTPS remote API. It describes
the Body release as a preview with 352 identity and 383 expression components.
Morphstage's exported four-weight runtime rig uses 64 control joints, not the
official model's complete 88-joint procedural deformation rig. The initial
official model has no trained pose correctives; Morphstage's locally authored
morph and corrective fields must not be called trained Google correctives. Jaw, smile and blink use the difference between the raw GNM expression evaluation and the same raw neutral identity, not the proportion-warped Morphstage mesh. This prevents an unrelated neutral proportion change from leaking into expression weights. The offline regression uses independent numeric samples; the separate real-pack test requires head-side activity and bounds leakage below the head in the lower-region vertices. The gate does not establish that these PCA coefficient combinations produce anatomically accurate or natural expressions.

The official package's [dependency manifest](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/pyproject.toml)
also installs TensorFlow, SciPy, OpenCV and notebook-related dependencies.
An explicit CPU preparation environment can use the default package; no
JAX, PyTorch, Mitsuba, paid inference endpoint or external model SDK is
required to run the NumPy exporter. Its base install is not a small
dependency set. As a planning estimate, dense float32 vertex
identity and expression bases alone at the documented dimensions would
occupy approximately 312 MiB (327,266,100 bytes), before other arrays or
compression. Installation and model loading need further disk/RAM
headroom; measure time and peak memory in the authorized environment rather
than promising a cost or speed from this estimate.

## Explicit local recovery workflow

Run this only in an authorized writable, isolated checkout, not during
ordinary tests or Studio startup.

1. Use a clean Python 3.12 environment and install the official package
   from the fixed Google source revision above. Do not install arbitrary
   forks or the optional accelerator frameworks. Record the Python version,
   resolved dependencies, source revision, and platform of the eventual
   export. The current application development requirements alone do not
   install Google GNM.
2. Retrieve only the named public Body 4.0 NPZ from the official path into
   a private preparation directory. No account token or paid API inference
   is necessary. Check SHA-256 against the exact published value **before**
   opening or interpreting the archive. Abort on absence or mismatch. Read
   the actual NPZ using `numpy.load(..., allow_pickle=False)`, validate the
   declared Body/4.0 identity, and do not allow object-array/pickle
   deserialization. Keep the raw weights out of the public runtime pack.
3. Use the pinned package's local-file loader for the verified archive. The
   exporter accepts `--weights` and checks the exact public
   SHA-256 before loading; without a verified local Body 4.0 archive it fails
   explicitly and does not download data. The starting revision used
   `GNM.from_remote(V4, BODY)` with only a cache-key check; that historical
   path is not used here. Set the official source revision on PYTHONPATH or
   install it in the preparation environment before invoking the exporter.
4. From the isolated Morphstage checkout, run
   `python tools/export_gnm.py --weights /path/to/gnm_body.npz --license-file /path/to/GNM/LICENSE --out assets/gnm`. The exporter evaluates the
   real model, constructs local morph and anatomical channels, writes the
   runtime files, and copies the results to `packages/studio/public/gnm/`.
   This modifies both pack directories: do not point this procedure at an
   existing delivery or a read-only environment. Preserve any prior good
   asset pack, and stop if the generated data fail validation.
5. Verify every generated file's digest, binary chunk offsets, sizes, shapes,
   exact mesh counts, joint names and the root/studio copy equality with
   `python tools/check_gnm_pack.py`. A nonzero result means incomplete or
   structurally inconsistent data. Its independent contract is the original
   3cafbfe manifest: 20 named/ordered morphs, ten correctives, 24 anatomy
   channels and all 70 declared body chunks. The five expected part index
   counts are 190,488 (skin), 4,464 (eye), 4,608 (cornea), 16,968 (teeth) and
   5,472 (tongue), totaling 222,000 indices. Removing a control or changing
   part index lengths in both the manifest and binary does not satisfy
   this fixed check. An optional declared sourceWeightsSha256 must match the
   published Body 4.0 digest if present; an absent field is not evidence
   of verified provenance, and a matching label alone does not authenticate
   the actual model bytes. The checker is read-only and will not try to fix
   or fetch anything. Tiny synthetic checker fixtures are only format tests,
   not human models. A structural pass is **not** a claim of the mesh's
   upstream provenance, valid indices, topology, complete skinning,
   artistic quality, or legal compliance.
6. Before distribution, preserve Google's copyright/attribution, a copy
   of the complete Apache 2.0 license, any applicable upstream notices, and
   a clear statement of Morphstage modifications/export. The checkout's
   short `LICENSE.GNM.txt` is an attribution/link, not the
   complete license. Supply the unchanged LICENSE from the pinned official
   checkout (12,823 bytes; Git blob `4a7b3523e1405d867e2fc65e3d58c3346b565236`).
   It includes the third-party MIT notice for Salvador Medina's tongue meshes.
   The exporter verifies and copies those exact bytes; on checkout with
   automatic line-ending conversion, obtain the original Git blob locally.
   The bake copies that companion license and the project NOTICE. Omission
   yields only an attribution reminder in the generated pack, not proof of
   distribution readiness. Include the verified source and NPZ
   digest and the generated file digests in the recovery record. Keep
   Morphstage code's MIT license distinct.

## Acceptance

For a real, complete recovered pack, do not weaken the existing tests:
run `python -m pytest tests -q`, `python tools/bake_assets.py --out <new-directory>`,
and the existing Studio typecheck/test/build. Validate the actual GLB with a
compatible glTF validator/viewer: a valid GLB header and presence of JOINTS_0
or WEIGHTS_0 attributes are not a complete exported skeleton. Check mesh
indices, joint ranges and normalized weights, non-dead morphs, finite
normals/positions, and expected component masks with the data-dependent
suite. Confirm a fresh Studio actually loads and moves the body, and compare
authorized Blender renders for anatomy, hands, garment layers, skin, walking
and drapery from multiple viewpoints.

The original CI at `3cafbfe` had no GNM preparation stage. The later,
explicitly approved preparation in the existing public CI uses the official
pinned source and hash-verified model to export the genuine pack, check the
identical root/Studio copies and their complete license, and run the same
full tests and bake. [Run 51589514112](https://github.com/proofgauge/morphstage/actions/runs/51589514112)
tested the tree at `e58bc9c794653032bb47cbac842879bcd6189a56` with 145 passing Python
and 61 passing Studio tests, a successful bake and a built Studio. The generated
binaries are not committed by that run; a local fresh checkout still requires
explicit preparation. This is not proof of GLB rig interoperability or a
Blender-rendered production character. See the [GLB export contract](glb-export.md).

For fresh CLI exports in the proposed ocular-default follow-up, the verified
ocular bind extension is selected automatically. Explicit `--eye-pivots`
continues to work; `--legacy-eye-pivots` requests the earlier v1 pack.
Existing legacy packs remain loadable and are not silently regenerated.
