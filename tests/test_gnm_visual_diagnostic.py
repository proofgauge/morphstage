"""Real GNM clothed-mesh diagnostic: a small CPU projection, not a production renderer."""
from __future__ import annotations

import base64
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.character import evaluate_character  # noqa: E402
from lib.scene import load_scene  # noqa: E402


def _png(rgb: np.ndarray) -> bytes:
    height, width, channels = rgb.shape
    assert channels == 3 and rgb.dtype == np.uint8

    def chunk(name: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + name + data
            + struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
        )

    raster = b"".join(b"\x00" + row.tobytes() for row in rgb)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raster, 9))
        + chunk(b"IEND", b"")
    )


def _project(meshes, yaw_degrees: float, width: int = 176, height: int = 200):
    """Orthographic depth-tested flat shading for shape inspection only."""
    radians = np.deg2rad(yaw_degrees)
    cosine, sine = np.cos(radians), np.sin(radians)
    view = np.array([[cosine, 0, -sine], [0, 1, 0], [sine, 0, cosine]])
    background = np.array([31, 36, 45], dtype=np.uint8)
    image = np.broadcast_to(background, (height, width, 3)).copy()
    depth = np.full((height, width), -np.inf)
    layer_at = np.zeros((height, width), dtype=np.uint8)
    light = np.array([-0.38, 0.52, 0.76])
    light /= np.linalg.norm(light)
    # One fixed 2-metre vertical aperture and a centered camera for every panel.
    scale = (height - 16) / 2.0
    for label, positions, indices, color in meshes:
        assert np.isfinite(positions).all()
        vertices = np.asarray(positions, dtype=np.float64) @ view.T
        triangles = np.asarray(indices, dtype=np.int64).reshape(-1, 3)
        assert triangles.size == 0 or (
            int(triangles.min()) >= 0 and int(triangles.max()) < len(vertices)
        )
        points = vertices.copy()
        points[:, 0] = width / 2 + points[:, 0] * scale
        points[:, 1] = height - 8 - points[:, 1] * scale
        # Precompute face shades; double-sided so the image is diagnostic, not a
        # statement about a particular renderer's backface culling.
        tri3 = vertices[triangles]
        cross = np.cross(tri3[:, 1] - tri3[:, 0], tri3[:, 2] - tri3[:, 0])
        norm = np.linalg.norm(cross, axis=1)
        dot = np.divide(cross @ light, norm, out=np.zeros_like(norm), where=norm > 1e-12)
        shades = np.clip((0.32 + 0.68 * np.abs(dot))[:, None] * np.array(color), 0, 255).astype(np.uint8)
        for tri, shade in zip(triangles, shades, strict=True):
            a, b, c = points[tri]
            left, right = max(0, int(np.floor(min(a[0], b[0], c[0])))), min(width-1, int(np.ceil(max(a[0], b[0], c[0]))))
            top, bottom = max(0, int(np.floor(min(a[1], b[1], c[1])))), min(height-1, int(np.ceil(max(a[1], b[1], c[1]))))
            if left > right or top > bottom:
                continue
            denom = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
            if abs(denom) < 1e-9:
                continue
            yy, xx = np.ogrid[top:bottom+1, left:right+1]
            u = ((b[1]-c[1])*(xx+0.5-c[0]) + (c[0]-b[0])*(yy+0.5-c[1]))/denom
            v = ((c[1]-a[1])*(xx+0.5-c[0]) + (a[0]-c[0])*(yy+0.5-c[1]))/denom
            w = 1-u-v
            z = u*a[2] + v*b[2] + w*c[2]
            window = depth[top:bottom+1, left:right+1]
            mask = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6) & (z > window)
            window[mask] = z[mask]
            image[top:bottom+1, left:right+1][mask] = shade
            layer_at[top:bottom+1, left:right+1][mask] = label
    assert np.count_nonzero(layer_at) > width * height * .02
    assert np.count_nonzero(layer_at == 2) > width * height * .01
    return image


def _meshes(evaluated):
    asset = evaluated["asset"]
    result = [(1, evaluated["body"], asset["indices"], (191, 180, 160))]
    for layer in evaluated["layers"]:
        result.append((2, layer["posed"], layer["indices"], (111, 143, 171)))
    for name in ("hair", "beard"):
        if len(evaluated[name]):
            result.append((3, evaluated[name], evaluated[f"{name}_indices"], (58, 50, 43)))
    return result


def test_authentic_gnm_dressed_geometry_diagnostic(capsys):
    # Missing genuine files fail via the real loader; do not generate a dummy.
    business = load_scene(ROOT / "presets" / "business_portrait.json")
    classic = load_scene(ROOT / "presets" / "studio_turntable.json")
    classic["character"]["outfit"] = "greek_chiton"
    classic["character"]["wardrobe"] = {"modesty_mode": "youtube_safe", "fabric": "linen"}
    panels = []
    for scene in (business, classic):
        evaluated = evaluate_character(scene, 0.0)
        assert evaluated["layers"]
        if scene["character"]["outfit"] == "greek_chiton":
            names = {layer["name"] for layer in evaluated["layers"]}
            assert {"chiton", "chiton_fold", "belt"}.issubset(names)
            assert "hem_trim" not in names
        meshes = _meshes(evaluated)
        panels.extend(_project(meshes, yaw) for yaw in (0, 45))
    sheet = np.concatenate(panels, axis=1)
    encoded = base64.b64encode(_png(sheet)).decode("ascii")
    assert len(encoded) <= 180_000
    with capsys.disabled():
        print("MORPHSTAGE_DRESSED_MESH_DIAGNOSTIC_PNG " + encoded)
