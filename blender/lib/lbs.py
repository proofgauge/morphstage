from __future__ import annotations

import math

import numpy as np


def axis_angle_matrix(rx: float, ry: float, rz: float) -> np.ndarray:
    angle = math.sqrt(rx * rx + ry * ry + rz * rz)
    if angle < 1e-8:
        return np.eye(3, dtype=np.float32)
    x, y, z = rx / angle, ry / angle, rz / angle
    c = math.cos(angle)
    s = math.sin(angle)
    t = 1.0 - c
    return np.array(
        [
            [t * x * x + c, t * x * y - s * z, t * x * z + s * y],
            [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
            [t * x * z - s * y, t * y * z + s * x, t * z * z + c],
        ],
        dtype=np.float32,
    )


def euler_xyz_matrix(rx: float, ry: float, rz: float) -> np.ndarray:
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    rx_m = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
    ry_m = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
    rz_m = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float32)
    return rz_m @ ry_m @ rx_m


def forward_kinematics(
    bind: np.ndarray,
    parents: np.ndarray,
    local_rot: np.ndarray,
    root_translation: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """World joint positions and 3x3 rotations from world-aligned local eulers."""
    count = bind.shape[0]
    world_r = np.zeros((count, 3, 3), dtype=np.float32)
    world_p = np.zeros((count, 3), dtype=np.float32)
    for i in range(count):
        local = euler_xyz_matrix(float(local_rot[i, 0]), float(local_rot[i, 1]), float(local_rot[i, 2]))
        parent = int(parents[i])
        if parent < 0:
            world_r[i] = local
            world_p[i] = bind[i] + root_translation
        else:
            world_r[i] = world_r[parent] @ local
            offset = bind[i] - bind[parent]
            world_p[i] = world_p[parent] + world_r[parent] @ offset
    return world_p, world_r


def linear_blend_skin(
    positions: np.ndarray,
    bind_joints: np.ndarray,
    skin_index: np.ndarray,
    skin_weight: np.ndarray,
    posed_joints: np.ndarray,
    posed_rot: np.ndarray,
) -> np.ndarray:
    out = np.zeros_like(positions)
    for k in range(4):
        joint = skin_index[:, k].astype(np.int32)
        weight = skin_weight[:, k][:, None]
        rel = positions - bind_joints[joint]
        rotated = np.einsum("nij,nj->ni", posed_rot[joint], rel)
        out += weight * (rotated + posed_joints[joint])
    return out.astype(np.float32)


def skin_normals(
    normals: np.ndarray,
    skin_index: np.ndarray,
    skin_weight: np.ndarray,
    posed_rot: np.ndarray,
) -> np.ndarray:
    """Rotate rest normals with the same linear-blend weights as the body."""
    out = np.zeros_like(normals)
    for k in range(4):
        joint = skin_index[:, k].astype(np.int32)
        weight = skin_weight[:, k][:, None]
        out += weight * np.einsum("nij,nj->ni", posed_rot[joint], normals)
    lens = np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-8)
    return (out / lens).astype(np.float32)


def recompute_normals(positions: np.ndarray, indices: np.ndarray) -> np.ndarray:
    normals = np.zeros_like(positions)
    tris = indices.reshape(-1, 3)
    p0 = positions[tris[:, 0]]
    p1 = positions[tris[:, 1]]
    p2 = positions[tris[:, 2]]
    face = np.cross(p1 - p0, p2 - p0)
    for i in range(3):
        np.add.at(normals, tris[:, i], face)
    lens = np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-8)
    return (normals / lens).astype(np.float32)
