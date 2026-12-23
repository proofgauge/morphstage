"""Minimal GLB writer for procedural morphstage meshes. No Blender required."""

from __future__ import annotations

import json
import struct
from pathlib import Path

from .meshgen import MORPH_NAMES, build_character_meshes
from .scene import resolve_skin_hex


def _pad4(data: bytes, pad_byte: bytes = b"\x00") -> bytes:
    pad = (4 - (len(data) % 4)) % 4
    return data + (pad_byte * pad)


def _align(offset: int) -> int:
    return (offset + 3) & ~3


def write_character_glb(
    path: Path,
    outfit: str,
    morphs: dict[str, float],
    outfit_color: str,
    skin: str,
    skin_hex: str | None = None,
) -> Path:
    meshes = build_character_meshes(outfit)
    resolved_skin = resolve_skin_hex(skin, skin_hex)
    blob = bytearray()
    buffer_views = []
    accessors = []
    gltf_meshes = []
    nodes = []
    materials = []
    material_index = {}

    def add_view(data: bytes, target: int | None = None) -> int:
        nonlocal blob
        offset = _align(len(blob))
        if offset > len(blob):
            blob.extend(b"\x00" * (offset - len(blob)))
        blob.extend(data)
        view = {"buffer": 0, "byteOffset": offset, "byteLength": len(data)}
        if target:
            view["target"] = target
        buffer_views.append(view)
        return len(buffer_views) - 1

    def add_accessor(view: int, component: int, count: int, type_name: str, min_v=None, max_v=None) -> int:
        acc = {
            "bufferView": view,
            "componentType": component,
            "count": count,
            "type": type_name,
        }
        if min_v is not None:
            acc["min"] = min_v
        if max_v is not None:
            acc["max"] = max_v
        accessors.append(acc)
        return len(accessors) - 1

    def material_for(kind: str) -> int:
        if kind in material_index:
            return material_index[kind]
        if kind == "skin":
            color = resolved_skin
            rough = 0.5
        elif kind == "hair":
            color = "#1b1410"
            rough = 0.65
        elif kind == "shoe":
            color = "#1a1c20"
            rough = 0.4
        else:
            color = outfit_color
            rough = 0.7
        raw = color.lstrip("#")
        rgb = [int(raw[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
        materials.append(
            {
                "name": f"MS_{kind}",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [*rgb, 1.0],
                    "metallicFactor": 0.04,
                    "roughnessFactor": rough,
                },
            }
        )
        material_index[kind] = len(materials) - 1
        return material_index[kind]

    def pack_f32(values: list[float]) -> bytes:
        return struct.pack("<" + "f" * len(values), *values)

    def pack_u32(values: list[int]) -> bytes:
        return struct.pack("<" + "I" * len(values), *values)

    def bounds(values: list[float]) -> tuple[list[float], list[float]]:
        xs = values[0::3]
        ys = values[1::3]
        zs = values[2::3]
        return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]

    for built in meshes:
        positions = built.positions
        mn, mx = bounds(positions)
        pos_view = add_view(pack_f32(positions), 34962)
        nrm_view = add_view(pack_f32(built.normals), 34962)
        uv_view = add_view(pack_f32(built.uvs), 34962)
        idx_view = add_view(pack_u32(built.indices), 34963)
        pos_acc = add_accessor(pos_view, 5126, len(positions) // 3, "VEC3", mn, mx)
        nrm_acc = add_accessor(nrm_view, 5126, len(built.normals) // 3, "VEC3")
        uv_acc = add_accessor(uv_view, 5126, len(built.uvs) // 2, "VEC2")
        idx_acc = add_accessor(idx_view, 5125, len(built.indices), "SCALAR")
        targets = []
        target_names = []
        for name in MORPH_NAMES:
            delta = built.morphs[name]
            dmin, dmax = bounds(delta)
            dview = add_view(pack_f32(delta), 34962)
            dacc = add_accessor(dview, 5126, len(delta) // 3, "VEC3", dmin, dmax)
            targets.append({"POSITION": dacc})
            target_names.append(name)
        gltf_meshes.append(
            {
                "name": built.name,
                "extras": {"targetNames": target_names},
                "weights": [float(morphs[name]) for name in MORPH_NAMES],
                "primitives": [
                    {
                        "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc, "TEXCOORD_0": uv_acc},
                        "indices": idx_acc,
                        "material": material_for(built.material),
                        "targets": targets,
                    }
                ],
            }
        )
        nodes.append({"name": built.name, "mesh": len(gltf_meshes) - 1})

    nodes.append({"name": "morphstage_character", "children": list(range(len(meshes)))})
    gltf = {
        "asset": {"version": "2.0", "generator": "morphstage bake"},
        "scene": 0,
        "scenes": [{"nodes": [len(nodes) - 1]}],
        "nodes": nodes,
        "meshes": gltf_meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(blob)}],
    }
    json_bytes = _pad4(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    bin_bytes = _pad4(bytes(blob), b"\x00")
    total = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
    header = struct.pack("<4sII", b"glTF", 2, total)
    json_chunk = struct.pack("<I4s", len(json_bytes), b"JSON") + json_bytes
    bin_chunk = struct.pack("<I4s", len(bin_bytes), b"BIN\x00") + bin_bytes
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + json_chunk + bin_chunk)
    return path
