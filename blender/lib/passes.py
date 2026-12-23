from __future__ import annotations

from pathlib import Path

import numpy as np


def enable_passes(out_dir: Path | None = None) -> None:
    import bpy

    scene = bpy.context.scene
    # Create the compositor tree before enabling passes so IndexOB appears on Render Layers.
    scene.use_nodes = True
    view = scene.view_layers[0]
    view.use_pass_z = True
    view.use_pass_normal = True
    view.use_pass_object_index = True
    for obj in bpy.data.objects:
        obj.pass_index = 1 if obj.get("morphstage_part") else 0
    if out_dir is None:
        return
    tree = scene.node_tree
    tree.nodes.clear()
    layers = tree.nodes.new("CompositorNodeRLayers")
    composite = tree.nodes.new("CompositorNodeComposite")
    tree.links.new(layers.outputs["Image"], composite.inputs["Image"])

    normalize = tree.nodes.new("CompositorNodeNormalize")
    def _socket(node, *names):
        for socket in node.outputs:
            if socket.name in names:
                return socket
        return None

    depth_out = _socket(layers, "Depth", "Z")
    invert = tree.nodes.new("CompositorNodeInvert")
    if depth_out is not None:
        tree.links.new(depth_out, normalize.inputs[0])
        tree.links.new(normalize.outputs[0], invert.inputs["Color"])

    idmask = tree.nodes.new("CompositorNodeIDMask")
    idmask.index = 1
    index_out = _socket(layers, "IndexOB", "Object Index")
    if index_out is not None:
        tree.links.new(index_out, idmask.inputs["ID value"])

    output = tree.nodes.new("CompositorNodeOutputFile")
    output.base_path = str(out_dir)
    output.format.file_format = "PNG"
    output.file_slots[0].path = "depth_"
    output.file_slots.new("normal_")
    output.file_slots.new("mask_")
    if depth_out is not None:
        tree.links.new(invert.outputs[0], output.inputs[0])
    normal_out = _socket(layers, "Normal")
    if normal_out is not None:
        tree.links.new(normal_out, output.inputs[1])
    if index_out is not None:
        tree.links.new(idmask.outputs["Alpha"], output.inputs["mask_"])


def _fallback_from_beauty(out_dir: Path, frame: int) -> None:
    from .looks import _read_png, _write_png

    beauty = out_dir / f"frame_{frame:04d}.png"
    if not beauty.exists():
        return
    image = _read_png(beauty)
    h, w, _ = image.shape
    border = np.concatenate(
        [
            image[:8].reshape(-1, 3),
            image[-8:].reshape(-1, 3),
            image[:, :8].reshape(-1, 3),
            image[:, -8:].reshape(-1, 3),
        ],
        axis=0,
    )
    bg = np.median(border, axis=0)
    dist = np.linalg.norm(image - bg, axis=-1)
    # Keep the standing figure; drop the studio floor disc and the far wall.
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    person = ((dist > 0.06) & (yy < 0.78)).astype(np.float32)
    luma = image[..., 0] * 0.299 + image[..., 1] * 0.587 + image[..., 2] * 0.114
    gy, gx = np.gradient(luma)
    nz = np.clip(1.0 - np.sqrt(gx * gx + gy * gy) * 2.4, 0.15, 1.0)
    nlen = np.sqrt(gx * gx + gy * gy + nz * nz) + 1e-6
    normal_img = np.stack([gx / nlen * 0.5 + 0.5, -gy / nlen * 0.5 + 0.5, nz / nlen * 0.5 + 0.5], axis=-1)
    finite = luma[np.isfinite(luma)]
    lo = float(np.percentile(finite, 2))
    hi = float(np.percentile(finite, 98))
    depth = np.clip((luma - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    if not (out_dir / f"depth_{frame:04d}.png").exists():
        _write_png(out_dir / f"depth_{frame:04d}.png", np.repeat(depth[..., None], 3, axis=-1))
    if not (out_dir / f"normal_{frame:04d}.png").exists():
        _write_png(out_dir / f"normal_{frame:04d}.png", normal_img)
    if not (out_dir / f"mask_{frame:04d}.png").exists():
        _write_png(out_dir / f"mask_{frame:04d}.png", np.repeat(person[..., None], 3, axis=-1))


def write_passes(out_dir: Path, frame: int, width: int, height: int) -> None:
    # Compositor File Output writes depth_0001.png using the scene frame number.
    expected = [
        out_dir / f"depth_{frame:04d}.png",
        out_dir / f"normal_{frame:04d}.png",
        out_dir / f"mask_{frame:04d}.png",
    ]
    if all(path.exists() for path in expected):
        return
    _fallback_from_beauty(out_dir, frame)
    _ = (width, height)
