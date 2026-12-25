#!/usr/bin/env python3
"""Headless morphstage renderer.

Usage:
  blender -b -P blender/morphstage_render.py -- scene.json --out out/
  blender -b -P blender/morphstage_render.py -- scene.json --out out/ --look ecorche
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.camera import create_camera, keyframe_camera  # noqa: E402
from lib.gnm_scene import GnmScene, add_ground  # noqa: E402
from lib.grade import grade_png  # noqa: E402
from lib.lighting import apply_view_grade, setup_lighting  # noqa: E402
from lib.lipsync import jaw_at, load_envelope  # noqa: E402
from lib.looks import canonical_look, needs_stylize, stylize_sequence  # noqa: E402
from lib.passes import enable_passes, write_passes  # noqa: E402
from lib.presentation import apply_presentation, hide_character_from_camera, resolve_presentation  # noqa: E402
from lib.render import configure_render, cycles_device_scope, encode_mp4, export_fbx, export_glb, render_still  # noqa: E402
from lib.scene import load_scene, try_jsonschema, validate_daylight_angular_diameter  # noqa: E402
from lib.stage import apply_stage_weather  # noqa: E402


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    parser = argparse.ArgumentParser(description="Render a morphstage.scene.v1 document")
    parser.add_argument("scene", help="Path to scene JSON")
    parser.add_argument("--out", default="out", help="Output directory")
    parser.add_argument("--glb", default=None, help="Optional baked character GLB")
    parser.add_argument("--look", default=None, help="photoreal|ecorche|oil|watercolor|illustration")
    parser.add_argument("--skip-render", action="store_true", help="Build the scene and export without rendering frames")
    parser.add_argument("--prefer-mpfb", action="store_true", help="Ignored; GNM Body is the commercial-safe character")
    parser.add_argument("--export-passes", action="store_true", help="Write depth, normal, mask, RGBA, and shadow passes beside beauty frames")
    parser.add_argument("--fps", type=int, default=None, help="Animatic sample rate: 4, 8, or 12. Full rates 24, 30, and 60 also accepted")
    parser.add_argument("--final-fps", type=int, default=None, help="Conform the animatic to 24, 30, or 60 fps")
    parser.add_argument("--background", default=None, help="Background photo or video plate to composite under the character")
    return parser.parse_args(argv)


def _write_shadow_pass(out_dir: Path, frame: int, *, require_gpu: bool = False) -> None:
    """Hide the beauty character and keep only the catcher shadow."""
    import bpy

    from lib.presentation import hide_character_from_camera

    scene = bpy.context.scene
    previous = scene.render.film_transparent
    scene.render.film_transparent = True
    hide_character_from_camera()
    path = out_dir / f"shadow_{frame:04d}.png"
    scene.render.filepath = str(path)
    render_still(require_gpu=require_gpu)
    scene.render.film_transparent = previous
    for obj in bpy.data.objects:
        if obj.get("morphstage_part"):
            obj.visible_camera = True


def render_frames(scene_doc: dict, builder: GnmScene, out_dir: Path, export_passes: bool = False) -> None:
    import bpy

    require_gpu = (scene_doc["render"]["engine"] == "cycles" and scene_doc["render"].get("device", "CPU") == "GPU")
    fps = int(scene_doc["animation"]["fps"])
    duration = float(scene_doc["animation"]["duration"])
    frames = max(1, int(round(duration * fps)))
    look = canonical_look(scene_doc.get("look") or scene_doc.get("character", {}).get("look") or scene_doc.get("render", {}).get("look") or "photoreal")
    out_dir.mkdir(parents=True, exist_ok=True)
    envelope = None
    audio = scene_doc["animation"].get("audio")
    if audio and scene_doc["animation"].get("lip_sync", True):
        audio_path = Path(audio)
        if not audio_path.is_absolute():
            audio_path = ROOT.parent / audio_path
        if audio_path.exists():
            envelope = load_envelope(audio_path, fps, duration)
    width = int(scene_doc["render"]["width"])
    height = int(scene_doc["render"]["height"])
    for frame in range(frames):
        t = frame / fps
        if envelope is not None:
            scene_doc.setdefault("animation", {})["jaw_open"] = jaw_at(envelope, t, fps)
        builder.update(scene_doc, t)
        if resolve_presentation(scene_doc) == "shadow_only":
            hide_character_from_camera()
        bpy.context.scene.frame_set(frame + 1)
        path = out_dir / f"frame_{frame + 1:04d}.png"
        bpy.context.scene.render.filepath = str(path)
        render_still(require_gpu=require_gpu)
        if look == "photoreal":
            grade_png(path, scene_doc.get("lighting"))
        if export_passes:
            write_passes(out_dir, frame + 1, width, height)
            mask = out_dir / f"mask_{frame + 1:04d}.png"
            if mask.exists():
                from lib.plate import write_rgba

                write_rgba(path, mask, out_dir / f"rgba_{frame + 1:04d}.png")
        plate = (scene_doc.get("stage") or {}).get("background")
        if plate:
            from lib.plate import composite_plate

            plate_path = Path(plate)
            if not plate_path.is_absolute():
                plate_path = ROOT.parent / plate_path
            composite_plate(
                path,
                plate_path,
                out_dir / f"mask_{frame + 1:04d}.png",
                path,
                float((scene_doc.get("stage") or {}).get("light_wrap", 0.35)),
            )
        if export_passes:
            _write_shadow_pass(out_dir, frame + 1, require_gpu=require_gpu)


def main() -> None:
    args = parse_args(sys.argv)
    scene_path = Path(args.scene)
    out_dir = Path(args.out)
    try_jsonschema(scene_path)
    scene = load_scene(scene_path)
    if args.look:
        scene["look"] = args.look
        scene.setdefault("character", {})["look"] = args.look
    if args.fps:
        scene.setdefault("animation", {})["fps"] = int(args.fps)
    if args.background:
        scene.setdefault("stage", {})["background"] = args.background
        scene["stage"]["match_background"] = True
    # CLI overrides must not make a Blender-only angular diameter silently ineffective.
    validate_daylight_angular_diameter(scene, skip_render=args.skip_render)
    # GPU device discovery is needed only for frame output, not a mesh export.
    will_render = scene["render"]["format"] in {"png_seq", "mp4"} and not args.skip_render
    with cycles_device_scope(scene, will_render=will_render):
        out_dir.mkdir(parents=True, exist_ok=True)
        run_job(scene, args, out_dir, will_render=will_render)


def run_job(scene: dict, args: argparse.Namespace, out_dir: Path, *, will_render: bool) -> None:
    scene = apply_stage_weather(scene)
    plate = (scene.get("stage") or {}).get("background")
    if plate and (scene.get("stage") or {}).get("match_background", True):
        from lib.plate import apply_plate_lighting, sample_plate

        plate_path = Path(plate)
        if not plate_path.is_absolute():
            plate_path = ROOT.parent / plate_path
        if plate_path.exists():
            scene["lighting"] = apply_plate_lighting(scene["lighting"], sample_plate(plate_path))
    export_passes = bool(args.export_passes or scene.get("render", {}).get("export_passes") or (scene.get("stage") or {}).get("background"))

    builder = GnmScene()
    root, objects, _evaluated = builder.build(scene, 0.0)
    add_ground(scene)
    lighting = scene["lighting"]
    hdri = lighting.get("hdri")
    if hdri and not Path(hdri).is_absolute():
        candidate = ROOT.parent / hdri
        hdri = str(candidate if candidate.exists() else Path(hdri))
    look = canonical_look(scene.get("look") or scene.get("character", {}).get("look") or scene.get("render", {}).get("look") or "photoreal")
    setup_lighting({**lighting, "hdri": hdri}, hdri, float(lighting.get("hdri_strength", 0.6)), look)
    apply_presentation(scene, lighting)
    apply_view_grade(lighting)
    if export_passes:
        enable_passes(out_dir)
    camera = create_camera(scene)
    keyframe_camera(camera, scene)
    configure_render(scene, out_dir, will_render=will_render)

    fmt = scene["render"]["format"]
    if fmt == "glb" or args.skip_render:
        export_glb(out_dir / "morphstage_character.glb")
    if fmt == "fbx":
        export_fbx(out_dir / "morphstage_character.fbx")
        export_glb(out_dir / "morphstage_character.glb")
    if will_render:
        render_frames(scene, builder, out_dir, export_passes=export_passes)
        look = canonical_look(scene.get("look") or scene.get("character", {}).get("look") or "photoreal")
        if needs_stylize(look):
            stylize_sequence(out_dir, look)
        if fmt == "mp4":
            encode_mp4(out_dir, int(args.final_fps or scene["animation"]["fps"]), source_fps=int(scene["animation"]["fps"]))
    print(f"morphstage render complete source=gnm format={fmt} out={out_dir}")


if __name__ == "__main__":
    main()
