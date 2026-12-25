from __future__ import annotations

import shutil
import subprocess
from contextlib import contextmanager
from pathlib import Path


# Blender's Cycles device enum depends on build, driver and hardware. A compiled
# backend does not imply a renderable GPU. Prefer NVIDIA RTX/OptiX, then CUDA;
# retain the documented AMD, Intel and Apple backends as capability fallbacks.
_GPU_BACKENDS = ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL")


def _cycles_preferences(bpy):
    addon = bpy.context.preferences.addons.get("cycles")
    if addon is None:
        raise RuntimeError("Cycles GPU requested, but the Cycles add-on is unavailable.")
    return addon.preferences


def _device_key(device):
    return device.type, device.id


def _assert_cycles_gpu(prefs):
    # has_active_device() consults the current live device list in Blender 4.3,
    # rather than merely trusting the entries saved in the preferences.
    backend = prefs.compute_device_type
    if backend not in _GPU_BACKENDS or not prefs.has_active_device():
        raise RuntimeError("Cycles GPU requested, but no compatible enabled GPU is available. "
                           "Select CPU explicitly or install a supported device/driver.")
    if any(device.use and device.type != backend for device in prefs.devices):
        raise RuntimeError("Cycles GPU requires a GPU-only device selection (no CPU or other backend).")


@contextmanager
def cycles_device_scope(scene_doc: dict, *, will_render: bool = True):
    """Select live Cycles GPU devices for one isolated headless render job.

    No probe for CPU, Eevee or export-only requests. Restore the process-local
    preferences even if scene construction or rendering fails; never save or
    change Blender's preference-saving setting.
    """
    render = scene_doc["render"]
    if not will_render or render["engine"] != "cycles" or render.get("device", "CPU") != "GPU":
        yield
        return

    import bpy

    if not bpy.app.background:
        raise RuntimeError("Cycles GPU selection requires Morphstage's headless Blender process.")
    prefs = _cycles_preferences(bpy)
    old_backend = prefs.compute_device_type
    old_devices = {_device_key(device): bool(device.use) for device in prefs.devices}
    try:
        attempts = []
        selected = None
        for backend in _GPU_BACKENDS:
            try:
                prefs.compute_device_type = backend
                # This API updates the entries from the real device enumeration,
                # and may include CPU. Keep only IDs, not RNA pointers, because
                # another enumeration can reallocate the preference collection.
                live = {_device_key(device) for device in prefs.get_devices_for_type(backend)
                        if device.type == backend}
                if not live:
                    attempts.append(f"{backend}: no GPU")
                    continue
                for device in prefs.devices:
                    device.use = _device_key(device) in live
                _assert_cycles_gpu(prefs)
            except (TypeError, ValueError, RuntimeError) as exc:
                attempts.append(f"{backend}: {type(exc).__name__}")
                continue
            selected = backend
            break
        if selected is None:
            raise RuntimeError("Cycles GPU requested, but no compatible enabled GPU is available "
                               f"({', '.join(attempts)}). Select CPU explicitly or install a supported device/driver.")
        print(f"Morphstage Cycles GPU backend: {selected} (GPU-only device selection)")
        yield
    finally:
        # Enumeration can append entries; remove only those created during the
        # scope and restore pre-existing enable flags and backend. In the
        # headless process no save_userpref operation or save flag is used.
        for index in range(len(prefs.devices) - 1, -1, -1):
            device = prefs.devices[index]
            key = _device_key(device)
            if key not in old_devices:
                prefs.devices.remove(index)
            else:
                device.use = old_devices[key]
        prefs.compute_device_type = old_backend


def configure_render(scene_doc: dict, out_dir: Path, *, will_render: bool = True) -> None:
    import bpy

    render = scene_doc["render"]
    scene = bpy.context.scene
    engine = render["engine"]
    if engine == "eevee":
        try:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        except TypeError:
            scene.render.engine = "BLENDER_EEVEE"
    else:
        device = render.get("device", "CPU")
        if device not in ("CPU", "GPU"):
            raise ValueError("Cycles device must be CPU or GPU.")
        if device == "GPU" and will_render:
            # Direct callers must have an active headless GPU-only selection as well.
            if not bpy.app.background:
                raise RuntimeError("Cycles GPU selection requires Morphstage's headless Blender process.")
            _assert_cycles_gpu(_cycles_preferences(bpy))
        scene.render.engine = "CYCLES"
        scene.cycles.device = device
        scene.cycles.samples = int(render["samples"])
        scene.cycles.use_denoising = True
    scene.render.resolution_x = int(render["width"])
    scene.render.resolution_y = int(render["height"])
    scene.render.resolution_percentage = 100
    scene.render.fps = int(scene_doc["animation"]["fps"])
    scene.frame_start = 1
    scene.frame_end = max(1, int(round(scene_doc["animation"]["duration"] * scene.render.fps)))
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out_dir / "frame_")
    scene.render.film_transparent = bool((scene_doc.get("stage") or {}).get("background"))
    if scene.render.film_transparent:
        scene.render.image_settings.color_mode = "RGBA"


def render_still(*, require_gpu: bool = False) -> None:
    import bpy

    if require_gpu:
        scene = bpy.context.scene
        if scene.render.engine != "CYCLES" or scene.cycles.device != "GPU":
            raise RuntimeError("Explicit Cycles GPU render lost its GPU device setting.")
        if not bpy.app.background:
            raise RuntimeError("Cycles GPU rendering requires Morphstage's headless Blender process.")
        _assert_cycles_gpu(_cycles_preferences(bpy))
    result = bpy.ops.render.render(write_still=True)
    if require_gpu and "FINISHED" not in result:
        raise RuntimeError("Explicit Cycles GPU rendering did not finish; no CPU fallback was attempted.")


def export_glb(path: Path) -> None:
    import bpy

    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        export_morph=True,
        export_apply=False,
        export_skins=True,
    )


def export_fbx(path: Path) -> None:
    import bpy

    bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=False,
        add_leaf_bones=False,
        bake_anim=True,
        path_mode="COPY",
        embed_textures=True,
    )


def render_png_sequence(out_dir: Path) -> None:
    import bpy

    out_dir.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(animation=True)


def encode_mp4(out_dir: Path, fps: int, source_fps: int | None = None) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required to encode mp4")
    mp4 = out_dir / "morphstage.mp4"
    pattern = str(out_dir / "frame_%04d.png")
    # Blender writes frame_0001.png when filepath is frame_
    if not (out_dir / "frame_0001.png").exists():
        pattern = str(out_dir / "frame_*.png")
        cmd = [
            ffmpeg,
            "-y",
            "-framerate",
            str(source_fps or fps),
            "-pattern_type",
            "glob",
            "-i",
            pattern,
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(mp4),
        ]
    else:
        cmd = [
            ffmpeg,
            "-y",
            "-framerate",
            str(source_fps or fps),
            "-i",
            str(out_dir / "frame_%04d.png"),
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(mp4),
        ]
    subprocess.run(cmd, check=True)
    return mp4
