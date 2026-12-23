from __future__ import annotations

import math


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def sample_move(keys: list[dict], time: float) -> dict:
    ordered = sorted(keys, key=lambda item: item["t"])
    if time <= ordered[0]["t"]:
        return ordered[0]
    if time >= ordered[-1]["t"]:
        return ordered[-1]
    for i in range(len(ordered) - 1):
        a = ordered[i]
        b = ordered[i + 1]
        if a["t"] <= time <= b["t"]:
            u = (time - a["t"]) / max(1e-6, b["t"] - a["t"])
            return {
                "t": time,
                "orbit_deg": _lerp(a["orbit_deg"], b["orbit_deg"], u),
                "elevation_deg": _lerp(a["elevation_deg"], b["elevation_deg"], u),
                "distance": _lerp(a["distance"], b["distance"], u),
            }
    return ordered[-1]


def camera_location(orbit_deg: float, elevation_deg: float, distance: float) -> tuple[float, float, float]:
    orbit = math.radians(orbit_deg)
    elev = math.radians(elevation_deg)
    y = 0.95 + math.sin(elev) * distance
    planar = math.cos(elev) * distance
    # Studio camera sits on +Z in Y-up. Mesh conversion (x, y, z) -> (x, -z, y)
    # puts the face on Blender -Y, so the camera must use -z_fwd.
    x = math.sin(orbit) * planar
    z_fwd = math.cos(orbit) * planar
    return (x, -z_fwd, y)


def look_height(scene_doc: dict, time: float = 0.0) -> float:
    from .orient import look_height as pose_look_height

    clip = (scene_doc.get("animation") or {}).get("clip") or "idle"
    return pose_look_height(clip, time)


def create_camera(scene_doc: dict):
    import bpy

    cam_data = bpy.data.cameras.new("MS_Camera")
    cam_data.lens = float(scene_doc["camera"]["focal_mm"])
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_obj = bpy.data.objects.new("MS_Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    target = bpy.data.objects.new("MS_LookAt", None)
    target.location = (0.0, 0.0, look_height(scene_doc, 0.0))
    bpy.context.collection.objects.link(target)
    constraint = cam_obj.constraints.new("TRACK_TO")
    constraint.target = target
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"

    cam_data.dof.use_dof = bool(scene_doc["camera"]["dof"])
    cam_data.dof.aperture_fstop = float(scene_doc["camera"]["fstop"])
    cam_data.dof.focus_distance = float(scene_doc["camera"]["focus"])
    return cam_obj


def keyframe_camera(cam_obj, scene_doc: dict) -> None:
    import bpy

    fps = int(scene_doc["animation"]["fps"])
    duration = float(scene_doc["animation"]["duration"])
    frames = max(1, int(round(duration * fps)))
    keys = scene_doc["camera"]["move"]
    for frame in range(frames + 1):
        t = frame / fps
        sample = sample_move(keys, t)
        height = look_height(scene_doc, t)
        loc = camera_location(sample["orbit_deg"], sample["elevation_deg"], sample["distance"])
        from .motion import locomotion_travel

        _travel_x, travel_z = locomotion_travel((scene_doc.get("animation") or {}).get("clip") or "idle", t)
        # Studio travel is +Z; Blender conversion maps that to -Y.
        cam_obj.location = (loc[0], loc[1] - travel_z, loc[2] - 0.95 + height)
        cam_obj.keyframe_insert(data_path="location", frame=frame + 1)
        target = bpy.data.objects.get("MS_LookAt")
        if target is not None:
            target.location = (0.0, -travel_z, height)
            target.keyframe_insert(data_path="location", frame=frame + 1)
        cam_obj.data.lens = float(scene_doc["camera"]["focal_mm"])
        cam_obj.data.keyframe_insert(data_path="lens", frame=frame + 1)
