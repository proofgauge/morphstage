"""Sample a background plate and composite the grounded character onto it."""

from __future__ import annotations

from pathlib import Path

import numpy as np


def _read_rgb(path: Path) -> np.ndarray:
    from .looks import _read_png

    if path.suffix.lower() in {".png"}:
        return _read_png(path)
    try:
        from PIL import Image
    except ImportError:
        Image = None
    if Image is not None:
        image = Image.open(path).convert("RGB")
        return np.asarray(image, dtype=np.float32) / 255.0
    # Fallback: ask ffmpeg for a PNG frame, including the first frame of a video plate.
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "plate.png"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(path), "-frames:v", "1", str(out)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return _read_png(out)


def _band(image: np.ndarray, y0: float, y1: float) -> np.ndarray:
    h = image.shape[0]
    sl = image[int(h * y0) : max(int(h * y0) + 1, int(h * y1))]
    return np.median(sl.reshape(-1, 3), axis=0)


def estimate_kelvin(rgb: np.ndarray) -> float:
    r, g, b = [float(max(c, 1e-4)) for c in rgb]
    # McCamy's approximation from CIE xy, itself estimated from linear-ish sRGB.
    x = 0.4124 * r + 0.3576 * g + 0.1805 * b
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = 0.0193 * r + 0.1192 * g + 0.9505 * b
    denom = x + y + z
    cx, cy = x / denom, y / denom
    n = (cx - 0.3320) / max(0.1858 - cy, 1e-4)
    kelvin = 449.0 * n**3 + 3525.0 * n**2 + 6823.3 * n + 5520.33
    return float(max(1800.0, min(10000.0, kelvin)))


def sample_plate(path: str | Path) -> dict:
    image = _read_rgb(Path(path))
    sky = _band(image, 0.0, 0.18)
    ground = _band(image, 0.82, 1.0)
    luma = float(np.dot(sky, [0.299, 0.587, 0.114]))
    exposure = float(np.clip(np.log2(max(luma, 0.04) / 0.28), -1.2, 1.2))
    return {
        "sky": sky.tolist(),
        "ground": ground.tolist(),
        "temperature_k": estimate_kelvin(sky),
        "exposure": exposure,
        "shadow_tint": (ground * 0.65 + sky * 0.35).tolist(),
    }


def apply_plate_lighting(lighting: dict, sample: dict) -> dict:
    resolved = dict(lighting)
    sun = dict(resolved.get("sun") or {})
    # Keep the authored sun direction; match the plate's colour temperature and exposure.
    authored = float(sun.get("temperature_k", sample["temperature_k"]))
    sun["temperature_k"] = 0.35 * authored + 0.65 * float(sample["temperature_k"])
    resolved["sun"] = sun
    resolved["exposure"] = float(resolved.get("exposure", 0.0)) + float(sample["exposure"]) * 0.65
    resolved["plate"] = sample
    return resolved


def composite_plate(beauty: Path, plate: Path, mask: Path | None, dest: Path, light_wrap: float = 0.35) -> None:
    from .looks import _read_png, _write_png

    fg = _read_png(beauty)
    bg = _read_rgb(plate)
    if bg.shape[0] != fg.shape[0] or bg.shape[1] != fg.shape[1]:
        ys = (np.linspace(0, bg.shape[0] - 1, fg.shape[0])).astype(np.int32)
        xs = (np.linspace(0, bg.shape[1] - 1, fg.shape[1])).astype(np.int32)
        bg = bg[ys][:, xs]
    if mask is not None and mask.exists():
        alpha = _read_png(mask)
        if alpha.ndim == 3:
            alpha = alpha[..., 0]
    else:
        alpha = np.clip((fg.max(axis=-1) - 0.02) * 4.0, 0.0, 1.0)
    alpha = np.clip(alpha, 0.0, 1.0)
    # Soft edge wrap: pull a little plate colour into the silhouette.
    edge = np.clip(alpha * (1.0 - alpha) * 4.0, 0.0, 1.0) * float(light_wrap)
    wrapped = fg * (1.0 - edge[..., None]) + bg * edge[..., None]
    out = bg * (1.0 - alpha[..., None]) + wrapped * alpha[..., None]
    _write_png(dest, np.clip(out, 0.0, 1.0))


def write_rgba(beauty: Path, mask: Path, dest: Path) -> None:
    from .looks import _read_png

    fg = _read_png(beauty)
    alpha = _read_png(mask)
    if alpha.ndim == 3:
        alpha = alpha[..., :1]
    rgba = np.concatenate([fg, alpha], axis=-1)
    _write_rgba_png(dest, rgba)


def _write_rgba_png(path: Path, rgba: np.ndarray) -> None:
    import struct
    import zlib

    data = np.clip(rgba * 255.0, 0, 255).astype(np.uint8)
    height, width, _ = data.shape
    raw = b"".join(b"\x00" + data[y].tobytes() for y in range(height))

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)
