from __future__ import annotations

import math


def _lerp_morphs(a: dict, b: dict, t: float) -> dict:
    return {name: a[name] + (b[name] - a[name]) * t for name in a}


def sample_morphs(base: dict, keys: list[dict] | None, time: float) -> dict:
    if not keys:
        return base
    ordered = sorted(keys, key=lambda item: item["t"])
    if time <= ordered[0]["t"]:
        return ordered[0]["morphs"]
    if time >= ordered[-1]["t"]:
        return ordered[-1]["morphs"]
    for i in range(len(ordered) - 1):
        a = ordered[i]
        b = ordered[i + 1]
        if a["t"] <= time <= b["t"]:
            u = (time - a["t"]) / max(1e-6, b["t"] - a["t"])
            return _lerp_morphs(a["morphs"], b["morphs"], u)
    return base


def apply_clip_pose(root, objects, clip: str, time: float) -> None:
    if clip == "turntable":
        root.rotation_euler[2] = time * 0.7
    elif clip == "idle":
        root.location[2] = math.sin(time * 1.6) * 0.012
    elif clip == "walk_cycle":
        swing = math.sin(time * 6.2)
        root.location[2] = abs(swing) * 0.025
        for obj in objects:
            name = obj.name
            if "thigh_L" in name or name.endswith("thigh_L"):
                obj.rotation_euler[0] = swing * 0.55
            elif "thigh_R" in name:
                obj.rotation_euler[0] = -swing * 0.55
            elif "upper_arm_L" in name or "fore_L" in name:
                obj.rotation_euler[0] = -swing * 0.4
            elif "upper_arm_R" in name or "fore_R" in name:
                obj.rotation_euler[0] = swing * 0.4


def keyframe_animation(root, objects, scene_doc: dict) -> None:
    fps = int(scene_doc["animation"]["fps"])
    duration = float(scene_doc["animation"]["duration"])
    frames = max(1, int(round(duration * fps)))
    clip = scene_doc["animation"]["clip"]
    base = scene_doc["character"]["morphs"]
    keys = scene_doc["animation"].get("morph_keys")
    for frame in range(frames + 1):
        t = frame / fps
        morphs = sample_morphs(base, keys, t)
        apply_clip_pose(root, objects, clip, t)
        root.keyframe_insert(data_path="rotation_euler", frame=frame + 1)
        root.keyframe_insert(data_path="location", frame=frame + 1)
        for obj in objects:
            if obj.type == "MESH" and obj.data.shape_keys:
                for name, value in morphs.items():
                    block = obj.data.shape_keys.key_blocks.get(name)
                    if block:
                        block.value = float(value)
                        block.keyframe_insert(data_path="value", frame=frame + 1)
            if clip == "walk_cycle":
                obj.keyframe_insert(data_path="rotation_euler", frame=frame + 1)
