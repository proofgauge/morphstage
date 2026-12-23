#!/usr/bin/env python3
"""Rebuild GNM anatomy maps from the exported bind mesh.

Clavicle and sternum were empty because the shoulder joints sit near the
spine and the sternum line sat inside the ribcage. This repair writes the
same channels the écorché view reads, without re-running the GNM evaluator.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GNM_DIR = ROOT / "assets" / "gnm"
STUDIO_DIR = ROOT / "packages" / "studio" / "public" / "gnm"


def _segment_weight(points: np.ndarray, a: np.ndarray, b: np.ndarray, radius: float) -> np.ndarray:
    ab = b - a
    denom = float(np.dot(ab, ab)) + 1e-8
    t = np.clip(((points - a) @ ab) / denom, 0.0, 1.0)
    closest = a + t[:, None] * ab
    dist = np.linalg.norm(points - closest, axis=1)
    return (np.clip(1.0 - dist / radius, 0.0, 1.0) ** 1.25).astype(np.float32)


def _gauss(points: np.ndarray, center: np.ndarray, radius: float) -> np.ndarray:
    dist = np.linalg.norm(points - center[None, :], axis=1)
    return np.exp(-0.5 * (dist / max(radius, 1e-5)) ** 2).astype(np.float32)


def _read_chunk(blob: bytes, spec: dict) -> np.ndarray:
    dtype = np.dtype(spec["dtype"])
    start = int(spec["offset"])
    end = start + int(spec["bytes"])
    return np.frombuffer(blob[start:end], dtype=dtype).reshape(spec["shape"]).copy()


def classify(positions, normals, joints, names, skin, head, facial) -> dict[str, np.ndarray]:
    def joint(name: str) -> np.ndarray:
        return joints[names.index(name)]

    n = positions.shape[0]
    ch = {key: np.zeros(n, dtype=np.float32) for key in (
        "bone", "muscle", "fat", "landmark", "clavicle", "sternum", "ribcage", "scapula",
        "iliac", "spine", "scm", "trapezius", "deltoid", "pectoralis", "rectus", "oblique",
        "biceps", "triceps", "quadriceps", "gastrocnemius",
    )}

    def add(name: str, weight: np.ndarray) -> None:
        ch[name] = np.maximum(ch[name], np.clip(weight, 0.0, 1.0).astype(np.float32))

    neck, l_arm, r_arm = joint("neck"), joint("left_arm"), joint("right_arm")
    spine3, spine1, hips = joint("spine_3"), joint("spine_1"), joint("hips")
    front = normals[:, 2] > -0.15
    add("clavicle", np.maximum(_segment_weight(positions, neck, l_arm, 0.10), _segment_weight(positions, neck, r_arm, 0.10)) * front * skin)
    # Spine joints sit ~14 cm behind the chest wall, so the sternum line is placed on the front surface.
    sternum = _segment_weight(
        positions,
        np.array([0.0, float(spine3[1]) + 0.02, 0.15], np.float32),
        np.array([0.0, float(spine1[1]) + 0.04, 0.14], np.float32),
        0.038,
    )
    add("sternum", sternum * (normals[:, 2] > 0.25) * (np.abs(positions[:, 0]) < 0.04) * skin)
    rib = skin & (positions[:, 1] > 1.06) & (positions[:, 1] < 1.36) & (np.abs(positions[:, 0]) > 0.05) & (np.abs(positions[:, 0]) < 0.17)
    add("ribcage", rib.astype(np.float32) * np.clip(np.abs(normals[:, 0]) + np.maximum(normals[:, 2], 0.0), 0.0, 1.0))
    add("scapula", np.maximum(_gauss(positions, l_arm + np.array([-0.02, 0.02, -0.06], np.float32), 0.07), _gauss(positions, r_arm + np.array([0.02, 0.02, -0.06], np.float32), 0.07)) * (normals[:, 2] < 0.08) * skin)
    add("spine", _segment_weight(positions, joint("head") * np.array([0.0, 1.0, 0.0]) + np.array([0.0, 0.0, -0.04], np.float32), hips + np.array([0.0, 0.04, -0.05], np.float32), 0.045) * (normals[:, 2] < 0.0) * skin)
    add("iliac", np.maximum(_gauss(positions, hips + np.array([0.11, 0.02, 0.01], np.float32), 0.055), _gauss(positions, hips + np.array([-0.11, 0.02, 0.01], np.float32), 0.055)) * skin)

    add("scm", np.maximum(
        _segment_weight(positions, joint("head") + np.array([0.03, -0.04, 0.03], np.float32), neck + np.array([0.04, -0.02, 0.02], np.float32), 0.04),
        _segment_weight(positions, joint("head") + np.array([-0.03, -0.04, 0.03], np.float32), neck + np.array([-0.04, -0.02, 0.02], np.float32), 0.04),
    ) * skin)
    add("trapezius", np.maximum(
        _segment_weight(positions, neck + np.array([0.0, 0.02, -0.03], np.float32), joint("left_shoulder") + np.array([0.04, 0.0, -0.03], np.float32), 0.07),
        _segment_weight(positions, neck + np.array([0.0, 0.02, -0.03], np.float32), joint("right_shoulder") + np.array([-0.04, 0.0, -0.03], np.float32), 0.07),
    ) * (normals[:, 2] < 0.3) * skin)
    add("deltoid", np.maximum(_gauss(positions, l_arm, 0.085), _gauss(positions, r_arm, 0.085)) * skin)
    pec = skin & (positions[:, 1] > 1.16) & (positions[:, 1] < 1.38) & (np.abs(positions[:, 0]) < 0.16) & (normals[:, 2] > 0.12)
    add("pectoralis", pec.astype(np.float32))
    add("rectus", (skin & (positions[:, 1] > 0.96) & (positions[:, 1] < 1.22) & (np.abs(positions[:, 0]) < 0.06) & (normals[:, 2] > 0.2)).astype(np.float32))
    add("oblique", (skin & (positions[:, 1] > 0.96) & (positions[:, 1] < 1.22) & (np.abs(positions[:, 0]) > 0.045) & (np.abs(positions[:, 0]) < 0.14) & (normals[:, 2] > -0.15)).astype(np.float32))
    add("biceps", np.maximum(_segment_weight(positions, l_arm, joint("left_elbow"), 0.11), _segment_weight(positions, r_arm, joint("right_elbow"), 0.11)) * (normals[:, 2] > -0.2) * skin)
    add("triceps", np.maximum(_segment_weight(positions, l_arm, joint("left_elbow"), 0.11), _segment_weight(positions, r_arm, joint("right_elbow"), 0.11)) * (normals[:, 2] < 0.15) * skin)
    add("quadriceps", np.maximum(_segment_weight(positions, joint("left_leg"), joint("left_knee"), 0.16), _segment_weight(positions, joint("right_leg"), joint("right_knee"), 0.16)) * (normals[:, 2] > -0.1) * skin)
    add("gastrocnemius", np.maximum(_segment_weight(positions, joint("left_knee"), joint("left_foot"), 0.12), _segment_weight(positions, joint("right_knee"), joint("right_foot"), 0.12)) * (normals[:, 2] < 0.2) * skin)

    fat = np.zeros(n, dtype=np.float32)
    fat = np.maximum(fat, ((positions[:, 1] > 0.92) & (positions[:, 1] < 1.12) & (np.abs(positions[:, 0]) < 0.12) & (normals[:, 2] > 0.1) & skin).astype(np.float32))
    fat = np.maximum(fat, ((positions[:, 1] > 0.78) & (positions[:, 1] < 0.98) & (np.abs(positions[:, 0]) > 0.08) & skin).astype(np.float32) * 0.85)
    fat = np.maximum(fat, ((positions[:, 1] > 1.42) & (positions[:, 1] < 1.50) & (positions[:, 2] > 0.02) & head).astype(np.float32) * 0.7)
    fat = np.maximum(fat, ((positions[:, 1] > 0.55) & (positions[:, 1] < 0.82) & skin).astype(np.float32) * 0.45)
    ch["fat"] = fat
    return ch


def repair(directory: Path) -> None:
    manifest = json.loads((directory / "body.json").read_text(encoding="utf-8"))
    blob = bytearray((directory / "body.bin").read_bytes())
    chunks = manifest["chunks"]
    positions = _read_chunk(bytes(blob), chunks["positions"])
    normals = _read_chunk(bytes(blob), chunks["normals"])
    joints = _read_chunk(bytes(blob), chunks["jointBind"])
    skin = _read_chunk(bytes(blob), chunks["mask_skin"]).astype(bool)
    head = _read_chunk(bytes(blob), chunks["mask_head"]).astype(bool)
    facial = {
        name: _read_chunk(bytes(blob), chunks[f"anat_{name}"])
        for name in ("zygomatic", "brow", "mandible", "facial")
    }
    rebuilt = classify(positions, normals, joints, manifest["jointNames"], skin, head, facial)
    bone = np.maximum.reduce([
        rebuilt["clavicle"], rebuilt["sternum"], rebuilt["ribcage"], rebuilt["scapula"],
        rebuilt["iliac"], rebuilt["spine"], facial["zygomatic"], facial["brow"], facial["mandible"],
    ])
    muscle = np.maximum.reduce([
        rebuilt["scm"], rebuilt["trapezius"], rebuilt["deltoid"], rebuilt["pectoralis"],
        rebuilt["rectus"], rebuilt["oblique"], rebuilt["biceps"], rebuilt["triceps"],
        rebuilt["quadriceps"], rebuilt["gastrocnemius"], facial["facial"],
    ])
    rebuilt["bone"] = bone
    rebuilt["muscle"] = muscle
    rebuilt["landmark"] = np.maximum(bone, facial["brow"])
    for name, values in rebuilt.items():
        spec = chunks[f"anat_{name}"]
        payload = np.clip(values, 0.0, 1.0).astype(np.float32).tobytes()
        if len(payload) != int(spec["bytes"]):
            raise SystemExit(f"anatomy chunk size mismatch: {name}")
        start = int(spec["offset"])
        blob[start : start + len(payload)] = payload
        print(f"{name:14} nonzero={(values > 0.05).mean():.3f} max={float(values.max()):.3f}")
    (directory / "body.bin").write_bytes(blob)


def main() -> None:
    repair(GNM_DIR)
    STUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for name in ("body.bin", "body.json", "parts.bin", "rig.json", "gnm_body.glb", "LICENSE.GNM.txt"):
        src = GNM_DIR / name
        if src.exists():
            shutil.copy2(src, STUDIO_DIR / name)
    print(f"repaired anatomy maps in {GNM_DIR} and {STUDIO_DIR}")


if __name__ == "__main__":
    main()
