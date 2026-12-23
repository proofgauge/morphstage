from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def configure_render(scene_doc: dict, out_dir: Path) -> None:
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
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU" if render.get("device", "CPU") == "CPU" else "GPU"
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
