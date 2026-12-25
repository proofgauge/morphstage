# Explicit Cycles GPU capability selection (2026-12-25)

Research candidate, based on main `b33712c8facedd6fec6c865a086f899a95612d4a`. **Hardware acceptance HOLD.** This changes renderer configuration only. Scene JSON schema, characters, materials, camera, animation, default CPU render, and dependency/workflow files are unchanged.

## Contract

- CPU stays the default. A valid Cycles CPU request does not discover GPU devices or touch Cycles preferences. The public JSON schema still requires an explicit `render.device` (CPU or GPU); the existing direct Python helper fallback when the field is omitted remains CPU. Eevee continues to ignore this Cycles-only device selector.
- Only explicit `render.engine: cycles, render.device: GPU` on an actual `png_seq` or `mp4` frame-render job enters a device scope. GLB/FBX export and `--skip-render` do not need GPU hardware.
- In a headless Blender process, use the current Cycles backend's live enumeration rather than old saved device entries. Preference order is OptiX, CUDA, HIP, oneAPI, Metal; require at least one live enabled GPU of that backend, disable CPU and other/stale device entries for this job. This is GPU-only selection, not hybrid rendering or a claim of acceleration. Unsupported enum, unavailable device and setup failures allow another GPU backend to be tried. If no GPU exists, fail before creating the requested output folder or constructing the scene; CPU must be requested explicitly.
- Before every explicit-GPU beauty/shadow frame, verify current scene setting and active GPU-only selection. Do not retry a cancelled/failed frame on CPU (or another backend). A successful Python render result alone is not independent proof of kernel hardware execution; real OptiX/CUDA hardware logging is still required.
- The context restores the process-local backend and prior device enable flags, removes newly discovered entries, and never saves preferences or changes the preference-save setting. Interactive GPU setup is deliberately rejected; user preferences outside an isolated headless job are not edited.
- Existing automatic grade/composite/export passes remain as before. This is not a port of CPU-side mesh, cloth, hair, image grading or encoding computations to GPU.

### Required launcher for explicit GPU jobs

Set `render.engine` to `cycles` and `render.device` to `GPU` in a valid scene JSON, then use this headless command:

```sh
blender -b --python-exit-code 1 -P blender/morphstage_render.py -- scene-gpu.json --out out/gpu
```

The `--python-exit-code 1` must precede `-P`: Blender defaults to zero for an uncaught Python-script exception if this option is not supplied. **Automation must use a nonzero Python exception exit code and verify the expected complete frame outputs in a fresh output directory (do not accept stale frames).** Actual installed 4.3.2 returned shell status zero for an intentionally raised exception with the default launcher and status 9 when called with `--python-exit-code 9`. There is no successful image from a no-GPU preflight failure. This launcher requirement does not change existing CPU defaults or promise proof of internal kernel/device execution.

Primary source for the exit-code option (read 2026-12-25): https://docs.blender.org/manual/id/4.3/advanced/command_line/arguments.html .

Primary source (read 2026-12-25): Blender 4.3 manual, GPU Rendering, https://docs.blender.org/manual/en/4.3/render/cycles/gpu_rendering.html . The guide describes selecting a compute-device backend in system preferences and selecting GPU for Cycles render, with backend-specific hardware/driver requirements. The installed Blender 4.3.2 Cycles add-on implementation of `get_devices_for_type`, `has_active_device`, `get_device_list`, and device preference collection removal was directly inspected. The manual is not evidence that this host has a GPU or that rendering accelerated.

## Evidence

- 13 independent unittest groups, actual exact candidate source loaded in-memory, PASS (0.034 s test-run reported). Mock cases cover CPU/default/Eevee/export-only bypass, OptiX priority, unavailable OptiX and CUDA fallback, HIP/oneAPI/Metal capability, stale entries, CPU-mixed rejection, interactive rejection, missing add-on/invalid device, no-device failure, rollback of previous device preferences on success/error; actual frame-call preflight, cancellation rejection, CPU single-call parity, and CLI preflight before mkdir/job.
- Installed Blender 4.3.2, headless isolated factory startup, actual API check using original and candidate source: 8 CPU/Eevee configuration cases identical; initial/final Cycles preferences snapshot identical. The host had no usable GPU: OptiX/oneAPI/Metal enum raised TypeError; CUDA and HIP enumeration found no GPU. Explicit CLI GPU render rejected before job/output creation; per-frame explicit GPU guard rejected before invoking rendering. Export-only scope did not probe. Exit 0. Managed read-only host emitted Blender's own temporary-directory warning.
- Independent additional in-memory CLI comparison of exact old/new source: 48 CPU/Eevee call traces with valid runtime fields (explicit/omitted CPU helper input, Eevee CPU/GPU, png_seq/mp4/glb/fbx, skip, passes on/off), 552 trace calls, equal scene render configuration, render calls, frame/path sequence and export/encoding calls. File writes/render/geometry building were mocked; this is not a pixel comparison. Invalid scripts no longer create the requested output folder before validation.
- Older local checkout's existing schema/lighting/render-mesh-update tests: 29 PASS (3.55 s). This is supplemental compatibility evidence, **not** a run of the exact final branch's full suite. Run the exact public CI after branch review. Full actual GPU image output and CPU-vs-GPU visual equivalence were not tested here.

## Worst remaining faults and acceptance

1. No actual NVIDIA/AMD/Intel/Apple GPU on this host: driver/kernel support, actual backend usage and successful rendering are unverified.
2. No real-device memory/performance comparison, image/denoise parity, OOM behaviour or multi-GPU validation. No speedup is asserted.
3. Main CLI frame path is protected, not arbitrary external Python callers or every Cycles internal fallback. The standalone library animation helper was not changed.

Before hardware acceptance use a supported local GPU and fixed scene, verify actual Cycles hardware logs/device usage, compare an identical CPU scene's geometry and frame appearance, and record warm/cold wall time and memory. Test no-device and OOM error paths without CPU substitution. Keep default CPU and spending policy unchanged. This branch is a narrow opt-in capability candidate, not a declaration of hardware or visual quality acceptance. No third-party assets, new packages, or paid resources were used.
