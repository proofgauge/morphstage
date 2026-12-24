"""Keep garments outside the body, and outer layers outside inner garments."""

from __future__ import annotations

import math

import numpy as np

from .lbs import recompute_normals
from .sleeve_strain import raised_upper_arm_mobility, relax_sleeve_strain

BODY_CLEARANCE = 0.008
LAYER_CLEARANCE = 0.006
SHELL_LAYER_CLEARANCE = 0.014
SEARCH_RADIUS = 0.16
CELL = 0.04
SLACK = 0.0015

_SKIP = {"staff", "cane", "cane_crook"}
_RANK = {
    "briefs": 1,
    "bottom": 1,
    "skirt": 1,
    "top": 2,
    "tunica": 2,
    "chiton": 2,
    "chest_wrap": 2,
    "chiton_fold": 2,
    "deity_drape": 2,
    "venus_drape": 2,
    "venus_wrap": 2,
    "shendyt": 2,
    "hood": 2,
    "coat_body": 3,
    "lapel": 3,
    "cloak": 3,
    "classical_cloak": 3,
    "toga": 3,
    "himation": 3,
    "deity_fall": 3,
    "renaissance_cloak": 3,
    "shendyt_apron": 3,
    "belt": 4,
    "sash": 4,
    "safe_sash": 4,
    "hem_trim": 4,
}


_PANEL_LIFT = {
    "toga",
    "himation",
    "cloak",
    "classical_cloak",
    "renaissance_cloak",
    "deity_fall",
    "shendyt_apron",
}

_RING_NAMES = {
    "belt",
    "sash",
    "safe_sash",
    "hem_trim",
    "shendyt",
    "venus_drape",
    "venus_wrap",
    "chest_wrap",
}


def _is_ring(name: str) -> bool:
    return name in _RING_NAMES


def _is_jewelry(name: str) -> bool:
    return name in {"usekh", "necklace", "circlet", "headband"} or name.startswith("armband")


def _clamp_to_origin(point: np.ndarray, origin: np.ndarray, limit: float) -> np.ndarray:
    delta = point - origin
    length = float(np.linalg.norm(delta))
    if length > limit:
        return origin + delta * (limit / length)
    return point


def fit_jewelry(cloth: np.ndarray, indices: np.ndarray, surface: SurfaceHash, clearance: float, limit: float = 0.14) -> np.ndarray:
    """Clear a collar or band along the body normal without letting the ring tear open."""
    origin = np.asarray(cloth, dtype=np.float32).copy()
    out = origin.copy()
    tris = np.asarray(indices, dtype=np.int32).reshape(-1, 3)
    for _ in range(8):
        moved = False
        for index in range(out.shape[0]):
            hit = surface.nearest(out[index], SEARCH_RADIUS)
            if hit is None:
                continue
            nearest, _dist = hit
            signed = _signed(out[index], surface, nearest)
            if signed >= clearance:
                continue
            out[index] = _clamp_to_origin(out[index] + surface.normals[nearest] * (clearance - signed), origin[index], limit)
            moved = True
        for tri in tris:
            corners = out[tri]
            samples = (corners.mean(axis=0), (corners[0] + corners[1]) * 0.5, (corners[1] + corners[2]) * 0.5, (corners[2] + corners[0]) * 0.5)
            for sample in samples:
                hit = surface.nearest(sample, SEARCH_RADIUS)
                if hit is None:
                    continue
                nearest, _dist = hit
                signed = _signed(sample, surface, nearest)
                if signed >= clearance:
                    continue
                delta = surface.normals[nearest] * (clearance - signed)
                for vertex in tri:
                    vertex = int(vertex)
                    out[vertex] = _clamp_to_origin(out[vertex] + delta, origin[vertex], limit)
                moved = True
        if not moved:
            break
    for _ in range(10):
        moved = False
        for index in range(out.shape[0]):
            hit = surface.nearest(out[index], SEARCH_RADIUS)
            if hit is None:
                continue
            nearest, _dist = hit
            signed = _signed(out[index], surface, nearest)
            if signed >= clearance:
                continue
            out[index] = _clamp_to_origin(out[index] + surface.normals[nearest] * (clearance - signed), origin[index], limit)
            moved = True
        if not moved:
            break
    for index in range(out.shape[0]):
        hit = surface.nearest(out[index], SEARCH_RADIUS)
        if hit is None:
            continue
        nearest, _dist = hit
        signed = _signed(out[index], surface, nearest)
        if signed < clearance:
            out[index] = _clamp_to_origin(out[index] + surface.normals[nearest] * (clearance - signed), origin[index], limit)
    for _ in range(8):
        moved = False
        for tri in tris:
            corners = out[tri]
            samples = (corners.mean(axis=0), (corners[0] + corners[1]) * 0.5, (corners[1] + corners[2]) * 0.5, (corners[2] + corners[0]) * 0.5)
            for sample in samples:
                hit = surface.nearest(sample, SEARCH_RADIUS)
                if hit is None:
                    continue
                nearest, _dist = hit
                signed = _signed(sample, surface, nearest)
                if signed >= 0.0:
                    continue
                delta = surface.normals[nearest] * (clearance - signed)
                for vertex in tri:
                    vertex = int(vertex)
                    out[vertex] = _clamp_to_origin(out[vertex] + delta, origin[vertex], limit)
                moved = True
        if not moved:
            break
    return out


def _clear_footwear_floor(cloth: np.ndarray, indices: np.ndarray, surface: SurfaceHash, clearance: float) -> np.ndarray:
    """Keep sandals on the floor, then slide any sole vertex that the clamp pushed inward back outside."""
    out = np.asarray(cloth, dtype=np.float32).copy()
    center = out[:, [0, 2]].mean(axis=0)
    for _ in range(8):
        out[:, 1] = np.maximum(out[:, 1], 0.004)
        moved = False
        for index in range(out.shape[0]):
            hit = surface.nearest(out[index], SEARCH_RADIUS)
            if hit is None:
                continue
            nearest, _dist = hit
            signed = _signed(out[index], surface, nearest)
            if signed >= clearance:
                continue
            normal = surface.normals[nearest]
            if float(normal[1]) < -0.55:
                radial = out[index, [0, 2]] - center
                length = float(np.linalg.norm(radial))
                direction = radial / length if length > 1e-5 else normal[[0, 2]]
                step = max(0.003, clearance - signed)
                out[index, 0] += float(direction[0]) * step
                out[index, 2] += float(direction[1]) * step
            else:
                delta = normal * (clearance - signed)
                delta[1] = max(float(delta[1]), 0.0)
                out[index] = out[index] + delta
            moved = True
        for tri in np.asarray(indices, dtype=np.int32).reshape(-1, 3):
            sample = out[tri].mean(axis=0)
            hit = surface.nearest(sample, SEARCH_RADIUS)
            if hit is None:
                continue
            nearest, _dist = hit
            signed = _signed(sample, surface, nearest)
            if signed >= 0.0:
                continue
            normal = surface.normals[nearest]
            for vertex in tri:
                vertex = int(vertex)
                if float(normal[1]) < -0.55:
                    radial = out[vertex, [0, 2]] - center
                    length = float(np.linalg.norm(radial))
                    direction = radial / length if length > 1e-5 else normal[[0, 2]]
                    out[vertex, 0] += float(direction[0]) * 0.004
                    out[vertex, 2] += float(direction[1]) * 0.004
                else:
                    delta = normal * max(0.003, -signed)
                    delta[1] = max(float(delta[1]), 0.0)
                    out[vertex] = out[vertex] + delta
            moved = True
        if not moved:
            break
    return out


def stays_under_outer(name: str) -> bool:
    """Footwear and jewelry stay visible. Cloth layers stay under a coat or drape."""
    if name.startswith(("sandal", "boot", "armband", "bracelet", "glasses")):
        return False
    return name not in {"circlet", "headband", "necklace", "usekh", "staff", "cane", "cane_crook"}


def couple_shell_wind(layers: list[dict]) -> list[dict]:
    """Inner shells follow the covering shell's wind on every shared body vertex.

    Independent wind weights let a shirt billow through a coat. Copying the outer
    displacement keeps the rest gap, and the later clearance pass restores the order.
    """
    shells = [
        layer
        for layer in layers
        if layer.get("sources") is not None
        and layer.get("skinned") is not None
        and garment_rank(str(layer.get("name", ""))) is not None
    ]
    shells.sort(key=lambda layer: (garment_rank(str(layer.get("name", ""))) or 0, len(layer["sources"])), reverse=True)
    for outer in shells:
        outer_rank = garment_rank(str(outer.get("name", "")))
        outer_map = {int(source): index for index, source in enumerate(outer["sources"])}
        outer_delta = np.asarray(outer["posed"], dtype=np.float32) - np.asarray(outer["skinned"], dtype=np.float32)
        for inner in shells:
            inner_rank = garment_rank(str(inner.get("name", "")))
            if inner_rank is None or outer_rank is None or inner_rank >= outer_rank:
                continue
            if not stays_under_outer(str(inner.get("name", ""))):
                continue
            posed = np.asarray(inner["posed"], dtype=np.float32).copy()
            skinned = np.asarray(inner["skinned"], dtype=np.float32)
            for index, source in enumerate(inner["sources"]):
                outer_index = outer_map.get(int(source))
                if outer_index is None:
                    continue
                posed[index] = skinned[index] + outer_delta[outer_index]
            inner["posed"] = posed
    for layer in layers:
        layer.pop("skinned", None)
    return layers


def garment_rank(name: str) -> int | None:
    """None marks a held prop. Higher ranks stay outside lower ranks."""
    if name in _SKIP or name.startswith("glasses"):
        return None
    if name.startswith("sandal") or name.startswith("boot"):
        return 1
    if name.startswith("armband") or name.startswith("bracelet"):
        return 1
    return _RANK.get(name, 2)


class SurfaceHash:
    """Uniform grid over a surface, queried by nearest vertex."""

    def __init__(self, points: np.ndarray, normals: np.ndarray, cell: float = CELL):
        array = np.asarray(points, dtype=np.float32)
        normal_array = np.asarray(normals, dtype=np.float32)
        self.points = array
        self.normals = normal_array
        self.px = array[:, 0].tolist()
        self.py = array[:, 1].tolist()
        self.pz = array[:, 2].tolist()
        self.nx = normal_array[:, 0].tolist()
        self.ny = normal_array[:, 1].tolist()
        self.nz = normal_array[:, 2].tolist()
        self.cell = float(cell)
        buckets: dict[tuple[int, int, int], list[int]] = {}
        inv = 1.0 / self.cell
        for index in range(array.shape[0]):
            key = (int(math.floor(self.px[index] * inv)), int(math.floor(self.py[index] * inv)), int(math.floor(self.pz[index] * inv)))
            buckets.setdefault(key, []).append(index)
        self.buckets = buckets

    def nearest(self, point: np.ndarray, radius: float) -> tuple[int, float] | None:
        if self.points.shape[0] == 0:
            return None
        cell = self.cell
        inv = 1.0 / cell
        px0, py0, pz0 = float(point[0]), float(point[1]), float(point[2])
        px, py, pz = self.px, self.py, self.pz
        cx = int(math.floor(px0 * inv))
        cy = int(math.floor(py0 * inv))
        cz = int(math.floor(pz0 * inv))
        max_ring = max(1, int(math.ceil(radius / cell)))
        best = -1
        best_d = radius * radius
        for ring in range(max_ring + 1):
            # Cell offsets must not be overwritten by point-to-query deltas
            # when scanning a populated bucket; the remaining ring is still live.
            for ox in range(-ring, ring + 1):
                for oy in range(-ring, ring + 1):
                    for oz in range(-ring, ring + 1):
                        if ring and max(abs(ox), abs(oy), abs(oz)) != ring:
                            continue
                        ids = self.buckets.get((cx + ox, cy + oy, cz + oz))
                        if not ids:
                            continue
                        for index in ids:
                            dx = px[index] - px0
                            dy = py[index] - py0
                            dz = pz[index] - pz0
                            dist = dx * dx + dy * dy + dz * dz
                            if dist < best_d:
                                best_d = dist
                                best = index
            margin = min(
                px0 - (cx - ring) * cell,
                (cx + ring + 1) * cell - px0,
                py0 - (cy - ring) * cell,
                (cy + ring + 1) * cell - py0,
                pz0 - (cz - ring) * cell,
                (cz + ring + 1) * cell - pz0,
            )
            if best >= 0 and best_d <= margin * margin:
                break
        if best < 0:
            return None
        return best, math.sqrt(best_d)


def project_against_sources(cloth: np.ndarray, body: np.ndarray, normals: np.ndarray, sources: np.ndarray, clearance: float) -> np.ndarray:
    """Keep each shell vertex at least `clearance` outside its source, and preserve the sideways drape."""
    out = np.asarray(cloth, dtype=np.float32).copy()
    src = np.asarray(sources, dtype=np.int32)
    anchor = body[src]
    normal = normals[src]
    delta = out - anchor
    signed = np.einsum("ij,ij->i", delta, normal)
    need = signed < clearance
    if np.any(need):
        tangent = delta[need] - signed[need, None] * normal[need]
        out[need] = anchor[need] + normal[need] * clearance + tangent
    return out


def source_gaps(cloth: np.ndarray, body: np.ndarray, normals: np.ndarray, sources: np.ndarray) -> np.ndarray:
    src = np.asarray(sources, dtype=np.int32)
    return np.einsum("ij,ij->i", cloth - body[src], normals[src])


def enforce_outer_shell(
    outer: np.ndarray,
    outer_sources: np.ndarray,
    inner: np.ndarray,
    inner_sources: np.ndarray,
    body: np.ndarray,
    normals: np.ndarray,
    clearance: float,
) -> np.ndarray:
    """Outer shell vertices stay farther from the body than the inner shell on the same source."""
    gaps: dict[int, float] = {}
    inner_gap = source_gaps(inner, body, normals, inner_sources)
    for index, source in enumerate(np.asarray(inner_sources, dtype=np.int32)):
        gaps[int(source)] = float(inner_gap[index])
    out = np.asarray(outer, dtype=np.float32).copy()
    src = np.asarray(outer_sources, dtype=np.int32)
    for index, source in enumerate(src):
        inner_value = gaps.get(int(source))
        if inner_value is None:
            continue
        normal = normals[int(source)]
        anchor = body[int(source)]
        delta = out[index] - anchor
        gap = float(np.dot(delta, normal))
        need = inner_value + clearance
        if gap < need:
            tangent = delta - gap * normal
            out[index] = anchor + normal * need + tangent
    return out


def _signed(point: np.ndarray, surface: SurfaceHash, index: int) -> float:
    return float(np.dot(point - surface.points[index], surface.normals[index]))


def project_ring_outside(cloth: np.ndarray, surface: SurfaceHash, clearance: float, max_radius: float | None = None) -> np.ndarray:
    """Push a belt or sash out along its own radius so the ring keeps its shape."""
    out = np.asarray(cloth, dtype=np.float32).copy()
    if out.shape[0] == 0 or surface.points.shape[0] == 0:
        return out
    center = out[:, [0, 2]].mean(axis=0)
    start_radius = float(np.linalg.norm(out[:, [0, 2]] - center, axis=1).max()) if out.shape[0] else 0.0
    limit = start_radius + 0.08 if max_radius is None else float(max_radius)
    for index in range(out.shape[0]):
        radial = out[index, [0, 2]] - center
        length = float(np.linalg.norm(radial))
        direction = np.array([0.0, 1.0], dtype=np.float32) if length < 1e-5 else (radial / length).astype(np.float32)
        for _ in range(16):
            hit = surface.nearest(out[index], SEARCH_RADIUS)
            if hit is None:
                break
            nearest, _dist = hit
            signed = _signed(out[index], surface, nearest)
            if signed >= clearance:
                break
            step = max(0.004, clearance - signed)
            next_radius = float(np.linalg.norm(out[index, [0, 2]] + direction * step - center))
            if next_radius > limit:
                break
            out[index, 0] += direction[0] * step
            out[index, 2] += direction[1] * step
    return out


def ring_is_flat(cloth: np.ndarray) -> bool:
    """A waist ring stays nearly level. A lying pose turns that ring on its side."""
    if cloth.shape[0] == 0:
        return True
    return float(cloth[:, 1].max() - cloth[:, 1].min()) <= 0.12


def ring_radius_limit(name: str, cloth: np.ndarray) -> float:
    """Keep collars, sandals, and hems near their incoming radius. Skirts may open around the legs."""
    center = cloth[:, [0, 2]].mean(axis=0)
    radius = float(np.linalg.norm(cloth[:, [0, 2]] - center, axis=1).max()) if cloth.shape[0] else 0.0
    if name == "hem_trim":
        growth = 0.30
    elif name in {"belt", "sash", "safe_sash"}:
        growth = 0.24
    elif name in {"shendyt", "venus_drape", "venus_wrap", "chest_wrap"}:
        growth = 0.16
    else:
        growth = 0.045
    return radius + growth


def settle_ring_centers(cloth: np.ndarray, indices: np.ndarray, surface: SurfaceHash, clearance: float, max_radius: float) -> np.ndarray:
    """Open a ring just enough for triangle centres to clear, without stretching it into a sheet."""
    out = np.asarray(cloth, dtype=np.float32).copy()
    tris = np.asarray(indices, dtype=np.int32).reshape(-1, 3)
    if out.shape[0] == 0 or tris.shape[0] == 0:
        return out
    for _ in range(8):
        center = out[:, [0, 2]].mean(axis=0)
        worst = 0.0
        for tri in tris:
            sample = (out[int(tri[0])] + out[int(tri[1])] + out[int(tri[2])]) / 3.0
            hit = surface.nearest(sample, SEARCH_RADIUS)
            if hit is None:
                continue
            signed = _signed(sample, surface, hit[0])
            if signed < clearance:
                worst = max(worst, clearance - signed)
        if worst <= 0.0:
            break
        radius = float(np.linalg.norm(out[:, [0, 2]] - center, axis=1).max())
        room = max_radius - radius
        if room <= 1e-4:
            break
        grow = min(worst + 0.001, room)
        radial = out[:, [0, 2]] - center
        length = np.maximum(np.linalg.norm(radial, axis=1, keepdims=True), 1e-5)
        out[:, [0, 2]] += radial / length * grow
    return project_ring_outside(out, surface, clearance, max_radius)


def project_outside(cloth: np.ndarray, surface: SurfaceHash, clearance: float, iterations: int = 2) -> np.ndarray:
    """Push cloth vertices out along the nearest surface normal until the clearance holds."""
    if cloth.shape[0] == 0 or surface.points.shape[0] == 0:
        return np.asarray(cloth, dtype=np.float32)
    out = np.asarray(cloth, dtype=np.float32).copy()
    # Both the initial and four cleanup passes use the same per-vertex
    # normal push. Once a whole pass makes no movement, another identical
    # pass over the unchanged surface and cloth cannot find a new violation.
    for _ in range(max(0, iterations) + 4):
        moved = False
        for i in range(out.shape[0]):
            hit = surface.nearest(out[i], SEARCH_RADIUS)
            if hit is None:
                continue
            index, _dist = hit
            signed = (float(out[i, 0]) - surface.px[index]) * surface.nx[index] + (float(out[i, 1]) - surface.py[index]) * surface.ny[index] + (float(out[i, 2]) - surface.pz[index]) * surface.nz[index]
            if signed < clearance:
                push = clearance - signed
                out[i, 0] += surface.nx[index] * push
                out[i, 1] += surface.ny[index] * push
                out[i, 2] += surface.nz[index] * push
                moved = True
        if not moved:
            break
    return out


def clear_triangle_interiors(cloth: np.ndarray, indices: np.ndarray, surface: SurfaceHash, clearance: float, passes: int = 4) -> np.ndarray:
    """Push a triangle out when its centre or an edge crosses the body, even if the corners are clear."""
    out = np.asarray(cloth, dtype=np.float32).copy()
    tris = np.asarray(indices, dtype=np.int32).reshape(-1, 3)
    if out.shape[0] == 0 or tris.shape[0] == 0:
        return out
    for _ in range(passes):
        push = np.zeros_like(out)
        weight = np.zeros(out.shape[0], dtype=np.float32)
        moved = False
        for tri in tris:
            corners = out[tri]
            samples = [corners[0], corners[1], corners[2], corners.mean(axis=0), (corners[0] + corners[1]) * 0.5, (corners[1] + corners[2]) * 0.5, (corners[2] + corners[0]) * 0.5]
            for sample in samples:
                hit = surface.nearest(sample, SEARCH_RADIUS)
                if hit is None:
                    continue
                index, _dist = hit
                signed = _signed(sample, surface, index)
                if signed >= clearance:
                    continue
                delta = surface.normals[index] * (clearance - signed)
                for vertex in tri:
                    push[int(vertex)] += delta
                    weight[int(vertex)] += 1.0
                moved = True
        if not moved:
            # The following seating phase uses the same samples and threshold.
            # With no violating sample, it would only re-query this unchanged mesh.
            return out
        chosen = weight > 0
        out[chosen] += push[chosen] / weight[chosen, None]
    # Averaged pushes can leave one centre a few millimetres inside. Seat that triangle.
    for _ in range(6):
        moved = False
        for tri in tris:
            corners = out[tri]
            samples = [corners[0], corners[1], corners[2], corners.mean(axis=0), (corners[0] + corners[1]) * 0.5, (corners[1] + corners[2]) * 0.5, (corners[2] + corners[0]) * 0.5]
            for sample in samples:
                hit = surface.nearest(sample, SEARCH_RADIUS)
                if hit is None:
                    continue
                index, _dist = hit
                signed = _signed(sample, surface, index)
                if signed >= clearance:
                    continue
                out[tri] += surface.normals[index] * (clearance - signed)
                moved = True
        if not moved:
            break
    return out


def penetration_stats(cloth: np.ndarray, surface: SurfaceHash, clearance: float) -> tuple[int, float]:
    """Count vertices inside the clearance shell and return the worst signed gap."""
    if cloth.shape[0] == 0:
        return 0, clearance
    bad = 0
    worst = clearance
    for point in cloth:
        hit = surface.nearest(point, SEARCH_RADIUS)
        if hit is None:
            continue
        index, _dist = hit
        signed = (float(point[0]) - surface.px[index]) * surface.nx[index] + (float(point[1]) - surface.py[index]) * surface.ny[index] + (float(point[2]) - surface.pz[index]) * surface.nz[index]
        if signed < clearance - SLACK:
            bad += 1
            if signed < worst:
                worst = signed
    return bad, worst


def orient_normals_outward(points: np.ndarray, normals: np.ndarray, body: SurfaceHash) -> np.ndarray:
    """Flip a garment normal that points back into the body."""
    out = np.asarray(normals, dtype=np.float32).copy()
    for index, point in enumerate(points):
        hit = body.nearest(point, SEARCH_RADIUS)
        if hit is None:
            continue
        nearest, _dist = hit
        if float(np.dot(out[index], body.normals[nearest])) < 0.0:
            out[index] *= -1.0
    return out


LAYER_REACH = 0.42
_SPINE = ("hips", "spine_1", "spine_2", "spine_3", "neck")


def spine_polyline(joints: np.ndarray | None, joint_names: list[str] | None) -> np.ndarray | None:
    """Spine used as the stable inward reference for a draped panel."""
    if joints is None or not joint_names:
        return None
    names = list(joint_names)
    points = []
    for name in _SPINE:
        if name in names:
            points.append(np.asarray(joints[names.index(name)], dtype=np.float32))
    if len(points) < 2:
        return None
    return np.stack(points)


def _closest_on_polyline(point: np.ndarray, spine: np.ndarray) -> np.ndarray:
    best = spine[0]
    best_d = 1e9
    for start, end in zip(spine[:-1], spine[1:]):
        span = end - start
        denom = float(np.dot(span, span))
        t = 0.0 if denom < 1e-12 else float(np.clip(np.dot(point - start, span) / denom, 0.0, 1.0))
        candidate = start + span * t
        dist = float(np.dot(point - candidate, point - candidate))
        if dist < best_d:
            best_d = dist
            best = candidate
    return best


def _spine_away(point: np.ndarray, spine: np.ndarray, surface: SurfaceHash | None = None) -> np.ndarray:
    """Outward from the spine in the ground plane, so a hem lift cannot drive cloth into the floor."""
    del surface
    away = point - _closest_on_polyline(point, spine)
    away[1] = 0.0
    length = float(np.linalg.norm(away))
    if length < 1e-5:
        return np.array([0.0, 0.0, 1.0], dtype=np.float32)
    return (away / length).astype(np.float32)


def _closest_points(points: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Closest points on one triangle, plus a mask of hits that land on a corner."""
    ab = b - a
    ac = c - a
    ap = points - a
    d1 = ap @ ab
    d2 = ap @ ac
    bp = points - b
    d3 = bp @ ab
    d4 = bp @ ac
    cp = points - c
    d5 = cp @ ab
    d6 = cp @ ac
    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4
    denom = va + vb + vc
    safe = np.where(np.abs(denom) < 1e-12, 1.0, denom)
    closest = a + (vb / safe)[:, None] * ab + (vc / safe)[:, None] * ac
    corner_a = (d1 <= 0.0) & (d2 <= 0.0)
    corner_b = (d3 >= 0.0) & (d4 <= d3)
    edge_ab = (vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0)
    corner_c = (d6 >= 0.0) & (d5 <= d6)
    edge_ac = (vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0)
    edge_bc = (va <= 0.0) & ((d4 - d3) >= 0.0) & ((d5 - d6) >= 0.0)
    closest = np.where(corner_a[:, None], a, closest)
    closest = np.where(corner_b[:, None], b, closest)
    span = np.where(np.abs(d1 - d3) < 1e-12, 1.0, d1 - d3)
    closest = np.where((edge_ab & ~corner_a & ~corner_b)[:, None], a + (d1 / span)[:, None] * ab, closest)
    used = corner_a | corner_b | edge_ab
    closest = np.where((corner_c & ~used)[:, None], c, closest)
    used = used | corner_c
    span = np.where(np.abs(d2 - d6) < 1e-12, 1.0, d2 - d6)
    closest = np.where((edge_ac & ~used)[:, None], a + (d2 / span)[:, None] * ac, closest)
    used = used | edge_ac
    span_bc = (d4 - d3) + (d5 - d6)
    span_bc = np.where(np.abs(span_bc) < 1e-12, 1.0, span_bc)
    closest = np.where((edge_bc & ~used)[:, None], b + ((d4 - d3) / span_bc)[:, None] * (c - b), closest)
    corner = corner_a | corner_b | corner_c
    return closest.astype(np.float32), corner


def _inner_samples(inner: np.ndarray, inner_indices: np.ndarray | None) -> np.ndarray:
    """Vertices plus face centers, so a tunic triangle cannot cross between its corners."""
    if inner_indices is None or len(inner_indices) < 3:
        return np.asarray(inner, dtype=np.float32)
    tris = np.asarray(inner_indices, dtype=np.int32).reshape(-1, 3)
    centers = (inner[tris[:, 0]] + inner[tris[:, 1]] + inner[tris[:, 2]]) / 3.0
    return np.concatenate([np.asarray(inner, dtype=np.float32), centers.astype(np.float32)], axis=0)


class _SampleBounds:
    """Exact box-query broad phase with a sorted one-axis index."""

    def __init__(self, samples: np.ndarray):
        self.samples = samples
        self.order = None
        self.coords = None
        self.axis = 0
        if samples.shape[0] >= 128 and np.isfinite(samples).all():
            self.axis = int(np.argmax(np.ptp(samples.astype(np.float64), axis=0)))
            coords = samples[:, self.axis].astype(np.float64, copy=False)
            self.order = np.argsort(coords, kind="stable")
            self.coords = coords[self.order]

    def within(self, low: np.ndarray, high: np.ndarray) -> np.ndarray:
        # Retain the former exact inequality and ascending input index order.
        if self.order is None or not np.isfinite(low).all() or not np.isfinite(high).all():
            return np.flatnonzero(np.all((self.samples >= low) & (self.samples <= high), axis=1))
        start = int(np.searchsorted(self.coords, float(low[self.axis]), side="left"))
        stop = int(np.searchsorted(self.coords, float(high[self.axis]), side="right"))
        if stop - start >= self.samples.shape[0] * 0.8:
            return np.flatnonzero(np.all((self.samples >= low) & (self.samples <= high), axis=1))
        candidates = self.order[start:stop]
        points = self.samples[candidates]
        keep = np.all((points >= low) & (points <= high), axis=1)
        return np.sort(candidates[keep])


def _covering_contacts(
    samples: np.ndarray,
    outer: np.ndarray,
    indices: np.ndarray,
    spine: np.ndarray,
    reach: float = LAYER_REACH,
    surface: SurfaceHash | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Nearest covering triangle for each inner sample, ignoring corner grazes."""
    tris = np.asarray(indices, dtype=np.int32).reshape(-1, 3)
    best_d = np.full(samples.shape[0], reach, dtype=np.float32)
    best_t = np.full(samples.shape[0], -1, dtype=np.int32)
    best_signed = np.zeros(samples.shape[0], dtype=np.float32)
    if samples.shape[0] == 0 or tris.shape[0] == 0:
        return best_t, best_signed, best_d
    sample_bounds = _SampleBounds(samples)
    cents = (outer[tris[:, 0]] + outer[tris[:, 1]] + outer[tris[:, 2]]) / 3.0
    away = np.stack([_spine_away(cent, spine, surface) for cent in cents])
    for tri_index, (ia, ib, ic) in enumerate(tris):
        a, b, c = outer[int(ia)], outer[int(ib)], outer[int(ic)]
        low = np.minimum(np.minimum(a, b), c) - reach
        high = np.maximum(np.maximum(a, b), c) + reach
        chosen = sample_bounds.within(low, high)
        if chosen.size == 0:
            continue
        closest, corner = _closest_points(samples[chosen], a, b, c)
        delta = samples[chosen] - closest
        dist = np.linalg.norm(delta, axis=1)
        usable = (~corner) & (dist < best_d[chosen])
        if not np.any(usable):
            continue
        hit = chosen[usable]
        best_d[hit] = dist[usable]
        best_t[hit] = tri_index
        best_signed[hit] = delta[usable] @ away[tri_index]
    return best_t, best_signed, best_d


def _lift_outer_over_inner(
    inner: np.ndarray,
    outer: np.ndarray,
    indices: np.ndarray,
    clearance: float,
    spine: np.ndarray | None,
    inner_indices: np.ndarray | None = None,
    passes: int = 8,
    surface: SurfaceHash | None = None,
) -> np.ndarray:
    """Push a covering panel out wherever the inner garment crosses it.

    Separation is measured from the spine, so a kneeling thigh cannot flip the
    outward direction after it has already moved in front of the drape.
    """
    if inner.shape[0] == 0 or outer.shape[0] == 0 or spine is None:
        return np.asarray(outer, dtype=np.float32)
    out = np.asarray(outer, dtype=np.float32).copy()
    samples = _inner_samples(np.asarray(inner, dtype=np.float32), inner_indices)
    tris = np.asarray(indices, dtype=np.int32).reshape(-1, 3)
    for _ in range(passes):
        low = out.min(axis=0) - LAYER_REACH
        high = out.max(axis=0) + LAYER_REACH
        active = samples[np.all((samples >= low) & (samples <= high), axis=1)]
        if active.shape[0] == 0:
            break
        best_t, best_signed, _best_d = _covering_contacts(active, out, indices, spine, surface=surface)
        push = np.zeros(out.shape[0], dtype=np.float32)
        direction = np.zeros_like(out)
        moved = False
        cents = (out[tris[:, 0]] + out[tris[:, 1]] + out[tris[:, 2]]) / 3.0
        for sample_index in np.flatnonzero(best_t >= 0):
            signed = float(best_signed[sample_index])
            if signed <= -clearance:
                continue
            tri_index = int(best_t[sample_index])
            need = min(0.40, signed + clearance)
            away = _spine_away(cents[tri_index], spine, surface)
            for vertex in tris[tri_index]:
                vertex = int(vertex)
                if need > push[vertex]:
                    push[vertex] = need
                    direction[vertex] = away
                    moved = True
        if not moved:
            break
        out = out + direction * push[:, None]
    return out


def covered_poke_count(
    inner: np.ndarray,
    outer_points: np.ndarray,
    outer_indices: np.ndarray,
    cover: float = 0.012,
    spine: np.ndarray | None = None,
    inner_indices: np.ndarray | None = None,
    reach: float = LAYER_REACH,
    surface: SurfaceHash | None = None,
) -> int:
    """Count inner samples that sit outside the covering garment surface."""
    del cover
    if spine is None:
        raise ValueError("covered_poke_count needs the spine")
    samples = _inner_samples(np.asarray(inner, dtype=np.float32), inner_indices)
    best_t, best_signed, _best_d = _covering_contacts(samples, np.asarray(outer_points, dtype=np.float32), outer_indices, spine, reach, surface)
    covered = best_t >= 0
    # A crossing is an inner sample that has reached the outer surface. Clearance is
    # enforced by the solver; the check fails only when the inner layer comes through.
    return int(np.count_nonzero(covered & (best_signed > 0.0005)))


def body_surface(body: np.ndarray, normals: np.ndarray, skin: np.ndarray | None = None) -> SurfaceHash:
    if skin is None:
        return SurfaceHash(body, normals)
    mask = np.asarray(skin).astype(bool)
    return SurfaceHash(body[mask], normals[mask])


def _fit_business_sleeve(layer, baseline, body, normals, surface, joints, joint_names, inner_layers):
    """Constrain local strain without undoing the old body/layer projection."""
    mobility = raised_upper_arm_mobility(layer["skin_index"], layer["skin_weight"], joints, joint_names)
    if not np.any(mobility > 0):
        return baseline
    sources = np.asarray(layer["sources"], dtype=np.int32)
    required = np.full(len(sources), BODY_CLEARANCE, dtype=np.float64)
    own_index = {int(source): i for i, source in enumerate(sources)}
    for inner in inner_layers:
        inner_sources = inner.get("sources")
        # The pre-existing nearest non-shell contact lacks a common-source
        # constraint here. Don't relax through such a lower layer.
        if inner_sources is None or len(inner_sources) != len(inner["posed"]):
            return baseline
        for source, gap in zip(inner_sources, source_gaps(inner["posed"], body, normals, inner_sources)):
            i = own_index.get(int(source))
            if i is not None:
                required[i] = max(required[i], float(gap) + SHELL_LAYER_CLEARANCE)

    def signed(point):
        hit = surface.nearest(point, SEARCH_RADIUS)
        return BODY_CLEARANCE if hit is None else _signed(point, surface, hit[0])

    def sample_ok(before, after):
        # Shells can already have an imperfect nearest-surface sample despite
        # a valid source gap. Never create or worsen such a local deficiency.
        return signed(after) >= min(BODY_CLEARANCE, signed(before)) - 1e-5

    def vertex_ok(i, before, after):
        source = sources[i]
        return (
            after[1] >= 0.012 - 1e-5
            and float(np.dot(after - body[source], normals[source])) >= required[i] - 1e-5
            and sample_ok(before, after)
        )

    return relax_sleeve_strain(layer["posed"], baseline, layer["indices"], mobility, vertex_ok, sample_ok)


def resolve_garment_collisions(
    body: np.ndarray,
    normals: np.ndarray,
    skin: np.ndarray | None,
    layers: list[dict],
    joints: np.ndarray | None = None,
    joint_names: list[str] | None = None,
) -> list[dict]:
    """Project every garment outside the skin, then outside every lower garment rank."""
    surface = body_surface(body, normals, skin)
    spine = spine_polyline(joints, joint_names)
    order = sorted(range(len(layers)), key=lambda i: garment_rank(str(layers[i].get("name", ""))) or 0)
    resolved = [dict(layer) for layer in layers]
    colliders: list[tuple[int, str, np.ndarray]] = []
    for index in order:
        layer = layers[index]
        posed = np.asarray(layer["posed"], dtype=np.float32)
        rank = garment_rank(str(layer.get("name", "")))
        if rank is None or posed.shape[0] == 0:
            resolved[index] = {**layer, "posed": posed}
            continue
        sources = layer.get("sources")
        shell = sources is not None and len(sources) == posed.shape[0]
        jewelry = _is_jewelry(str(layer.get("name", "")))
        ring = _is_ring(str(layer.get("name", ""))) and ring_is_flat(posed)
        indices = np.asarray(layer["indices"])
        ring_limit = ring_radius_limit(str(layer.get("name", "")), posed) if ring else None
        if shell:
            posed = project_against_sources(posed, body, normals, np.asarray(sources), BODY_CLEARANCE)
        elif jewelry or str(layer.get("name", "")).startswith(("sandal", "boot")):
            pass
        elif ring:
            posed = project_ring_outside(posed, surface, BODY_CLEARANCE, ring_limit)
        else:
            posed = project_outside(posed, surface, BODY_CLEARANCE, iterations=2)
        # A posed limb can carry a shell into another part of the body. Push those vertices out,
        # then restore the source gap so the shell stays outside its own skin.
        if jewelry or str(layer.get("name", "")).startswith(("sandal", "boot")):
            pass
        elif ring:
            posed = project_ring_outside(posed, surface, BODY_CLEARANCE, ring_limit)
        else:
            posed = project_outside(posed, surface, BODY_CLEARANCE, iterations=1)
        if shell:
            posed = project_against_sources(posed, body, normals, np.asarray(sources), BODY_CLEARANCE)
        elif jewelry or str(layer.get("name", "")).startswith(("sandal", "boot")):
            pass
        elif not ring:
            posed = clear_triangle_interiors(posed, indices, surface, BODY_CLEARANCE)
            posed = project_outside(posed, surface, BODY_CLEARANCE, iterations=1)
        elif ring:
            posed = settle_ring_centers(posed, indices, surface, BODY_CLEARANCE, ring_limit)
        for lower_rank, inner_name, inner_points in colliders:
            if lower_rank >= rank or not stays_under_outer(inner_name):
                continue
            inner = next(item for item in resolved if str(item.get("name", "")) == inner_name)
            inner_sources = inner.get("sources")
            if shell and inner_sources is not None and len(inner_sources) == len(inner["posed"]):
                posed = enforce_outer_shell(posed, np.asarray(sources), inner["posed"], np.asarray(inner_sources), body, normals, SHELL_LAYER_CLEARANCE)
            else:
                garment_normals = orient_normals_outward(inner_points, recompute_normals(inner_points, np.asarray(inner["indices"])), surface)
                garment = SurfaceHash(inner_points, garment_normals)
                posed = project_ring_outside(posed, garment, LAYER_CLEARANCE, ring_limit) if ring else project_outside(posed, garment, LAYER_CLEARANCE, iterations=1)
                if not shell and str(layer.get("name", "")) in _PANEL_LIFT:
                    posed = _lift_outer_over_inner(inner["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner["indices"]), surface=surface)
        if shell:
            posed = project_against_sources(posed, body, normals, np.asarray(sources), BODY_CLEARANCE)
        elif jewelry or str(layer.get("name", "")).startswith(("sandal", "boot")):
            pass
        elif ring:
            posed = settle_ring_centers(posed, indices, surface, BODY_CLEARANCE, ring_limit)
        else:
            posed = project_outside(posed, surface, BODY_CLEARANCE, iterations=1)
            # Body repair can tuck a panel back under the tunic. Lift the covering
            # triangles again, then seat the panel on the skin if needed.
            for lower_rank, inner_name, _inner_points in colliders:
                if str(layer.get("name", "")) in _PANEL_LIFT and lower_rank < rank and stays_under_outer(inner_name):
                    inner_layer = next(item for item in resolved if str(item.get("name", "")) == inner_name)
                    posed = _lift_outer_over_inner(inner_layer["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner_layer["indices"]), passes=8, surface=surface)
            posed = project_outside(posed, surface, BODY_CLEARANCE, iterations=1)
            for lower_rank, inner_name, _inner_points in colliders:
                if str(layer.get("name", "")) in _PANEL_LIFT and lower_rank < rank and stays_under_outer(inner_name):
                    inner_layer = next(item for item in resolved if str(item.get("name", "")) == inner_name)
                    posed = _lift_outer_over_inner(inner_layer["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner_layer["indices"]), passes=4, surface=surface)
            posed = project_outside(posed, surface, BODY_CLEARANCE, iterations=1)
            for lower_rank, inner_name, _inner_points in colliders:
                if str(layer.get("name", "")) in _PANEL_LIFT and lower_rank < rank and stays_under_outer(inner_name):
                    inner_layer = next(item for item in resolved if str(item.get("name", "")) == inner_name)
                    posed = _lift_outer_over_inner(inner_layer["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner_layer["indices"]), passes=3, surface=surface)
            posed = project_outside(posed, surface, BODY_CLEARANCE, iterations=1)
            posed = clear_triangle_interiors(posed, indices, surface, BODY_CLEARANCE)
            posed = project_outside(posed, surface, BODY_CLEARANCE, iterations=1)
            # The last skin projection can leave a millimetre of tunic outside the drape.
            for lower_rank, inner_name, _inner_points in colliders:
                if str(layer.get("name", "")) in _PANEL_LIFT and lower_rank < rank and stays_under_outer(inner_name):
                    inner_layer = next(item for item in resolved if str(item.get("name", "")) == inner_name)
                    posed = _lift_outer_over_inner(inner_layer["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner_layer["indices"]), passes=16, surface=surface)
            if str(layer.get("name", "")).startswith(("sandal", "boot")):
                posed[:, 1] = np.maximum(posed[:, 1], 0.004)
            posed = clear_triangle_interiors(posed, indices, surface, BODY_CLEARANCE, passes=6)
            for lower_rank, inner_name, _inner_points in colliders:
                if str(layer.get("name", "")) in _PANEL_LIFT and lower_rank < rank and stays_under_outer(inner_name):
                    inner_layer = next(item for item in resolved if str(item.get("name", "")) == inner_name)
                    posed = _lift_outer_over_inner(inner_layer["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner_layer["indices"]), passes=8, surface=surface)
        if not str(layer.get("name", "")).startswith(("sandal", "boot")):
            posed[:, 1] = np.maximum(posed[:, 1], 0.012)
        if str(layer.get("name", "")) in _PANEL_LIFT:
            for lower_rank, inner_name, _inner_points in colliders:
                if lower_rank < rank and stays_under_outer(inner_name):
                    inner_layer = next(item for item in resolved if str(item.get("name", "")) == inner_name)
                    posed = _lift_outer_over_inner(inner_layer["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner_layer["indices"]), passes=12, surface=surface)
            posed = project_outside(posed, surface, BODY_CLEARANCE, iterations=1)
            for lower_rank, inner_name, _inner_points in colliders:
                if lower_rank < rank and stays_under_outer(inner_name):
                    inner_layer = next(item for item in resolved if str(item.get("name", "")) == inner_name)
                    posed = _lift_outer_over_inner(inner_layer["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner_layer["indices"]), passes=8, surface=surface)
            if not str(layer.get("name", "")).startswith(("sandal", "boot")):
                posed[:, 1] = np.maximum(posed[:, 1], 0.012)
        if shell:
            pass
        elif jewelry:
            limit = 0.12 if str(layer.get("name", "")).startswith("armband") else 0.08 if str(layer.get("name", "")) in {"usekh", "necklace"} else 0.05
            posed = fit_jewelry(posed, indices, surface, BODY_CLEARANCE, limit)
        elif str(layer.get("name", "")).startswith(("sandal", "boot")):
            posed = fit_jewelry(posed, indices, surface, BODY_CLEARANCE, 0.05)
            posed[:, 1] = np.maximum(posed[:, 1], 0.006)
            posed = fit_jewelry(posed, indices, surface, BODY_CLEARANCE, 0.05)
        elif not shell:
            posed = clear_triangle_interiors(posed, indices, surface, BODY_CLEARANCE, passes=2) if not ring else settle_ring_centers(posed, indices, surface, BODY_CLEARANCE, ring_limit or 0.4)
        if not shell and not jewelry and not str(layer.get("name", "")).startswith(("sandal", "boot")):
            if not ring:
                posed = clear_triangle_interiors(posed, indices, surface, BODY_CLEARANCE, passes=4)
            posed[:, 1] = np.maximum(posed[:, 1], 0.012)
            if str(layer.get("name", "")) in _PANEL_LIFT:
                for lower_rank, inner_name, _inner_points in colliders:
                    if lower_rank < rank and stays_under_outer(inner_name):
                        inner_layer = next(item for item in resolved if str(item.get("name", "")) == inner_name)
                        posed = _lift_outer_over_inner(inner_layer["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner_layer["indices"]), passes=8, surface=surface)
                posed = clear_triangle_interiors(posed, indices, surface, BODY_CLEARANCE, passes=4)
                for lower_rank, inner_name, _inner_points in colliders:
                    if lower_rank < rank and stays_under_outer(inner_name):
                        inner_layer = next(item for item in resolved if str(item.get("name", "")) == inner_name)
                        posed = _lift_outer_over_inner(inner_layer["posed"], posed, np.asarray(layer["indices"]), LAYER_CLEARANCE, spine, np.asarray(inner_layer["indices"]), passes=6, surface=surface)
                posed = clear_triangle_interiors(posed, indices, surface, BODY_CLEARANCE, passes=2)
                posed[:, 1] = np.maximum(posed[:, 1], 0.012)
        elif not str(layer.get("name", "")).startswith(("sandal", "boot")):
            posed[:, 1] = np.maximum(posed[:, 1], 0.012)
        if str(layer.get("name", "")).startswith(("sandal", "boot")):
            posed[:, 1] = np.maximum(posed[:, 1], 0.004)
            if shell:
                posed = project_against_sources(posed, body, normals, np.asarray(sources), BODY_CLEARANCE)
                posed[:, 1] = np.maximum(posed[:, 1], 0.004)
            else:
                posed = fit_jewelry(posed, indices, surface, BODY_CLEARANCE, 0.05)
                posed = _clear_footwear_floor(posed, indices, surface, BODY_CLEARANCE)
        if shell and layer.get("fit_business_sleeve"):
            inner_layers = [
                next(item for item in resolved if str(item.get("name", "")) == name)
                for lower_rank, name, _points in colliders if lower_rank < rank and stays_under_outer(name)
            ]
            posed = _fit_business_sleeve(layer, posed, body, normals, surface, joints, joint_names, inner_layers)
        resolved[index] = {**layer, "posed": posed}
        colliders.append((rank, str(layer.get("name", "")), posed))
    _align_apron_hem(resolved)
    _seat_hem_trim(resolved, surface)
    return resolved


def _align_apron_hem(layers: list[dict]) -> None:
    """Keep the front apron from hanging below the skirt hem that the trim follows."""
    skirt = next((layer for layer in layers if str(layer.get("name", "")) == "shendyt"), None)
    apron = next((layer for layer in layers if str(layer.get("name", "")) == "shendyt_apron"), None)
    if skirt is None or apron is None:
        return
    skirt_pts = np.asarray(skirt["posed"], dtype=np.float32)
    apron_pts = np.asarray(apron["posed"], dtype=np.float32).copy()
    if skirt_pts.shape[0] == 0 or apron_pts.shape[0] == 0:
        return
    floor = float(skirt_pts[:, 1].min())
    apron_pts[:, 1] = np.maximum(apron_pts[:, 1], floor)
    apron["posed"] = apron_pts


def _clear_hem_vertices(cloth: np.ndarray, surface: SurfaceHash, clearance: float) -> np.ndarray:
    """Push any hem vertex the ring settle left inside back out, without dropping the band."""
    out = np.asarray(cloth, dtype=np.float32).copy()
    for _ in range(16):
        moved = False
        for index in range(out.shape[0]):
            hit = surface.nearest(out[index], SEARCH_RADIUS)
            if hit is None:
                continue
            nearest, _dist = hit
            signed = _signed(out[index], surface, nearest)
            if signed >= clearance:
                continue
            amount = max(clearance - signed, 0.004)
            push = surface.normals[nearest] * amount
            # Keep the hem ring level. A vertical body normal would otherwise drag the band off the hem.
            push[1] = 0.0
            radial = out[index, [0, 2]] - out[:, [0, 2]].mean(axis=0)
            length = float(np.linalg.norm(radial))
            direction = np.array([0.0, 1.0], dtype=np.float32) if length < 1e-5 else (radial / length).astype(np.float32)
            # An inner-thigh normal points toward the gap between the legs. Follow it and the ring collapses.
            if float(np.linalg.norm(push[[0, 2]])) < 1e-4 or float(np.dot(push[[0, 2]], direction)) <= 0.0:
                push[0] = direction[0] * amount
                push[2] = direction[1] * amount
            out[index] = out[index] + push
            moved = True
        if not moved:
            break
    out[:, 1] = np.maximum(out[:, 1], 0.012)
    return out


def _clear_hem_centers(cloth: np.ndarray, indices: np.ndarray, surface: SurfaceHash, clearance: float) -> np.ndarray:
    out = np.asarray(cloth, dtype=np.float32).copy()
    tris = np.asarray(indices, dtype=np.int32).reshape(-1, 3)
    for _ in range(12):
        moved = False
        for tri in tris:
            center = out[tri].mean(axis=0)
            hit = surface.nearest(center, SEARCH_RADIUS)
            if hit is None:
                continue
            nearest, _dist = hit
            signed = _signed(center, surface, nearest)
            if signed >= 0.0:
                continue
            amount = clearance - signed
            delta = surface.normals[nearest] * amount
            delta[1] = 0.0
            # A chord across a limb can stay inside after a normal push. Move that
            # triangle out along the ring radius until the centre clears the skin.
            radial = center[[0, 2]] - out[:, [0, 2]].mean(axis=0)
            length = float(np.linalg.norm(radial))
            direction = np.array([0.0, 1.0], dtype=np.float32) if length < 1e-5 else (radial / length).astype(np.float32)
            if float(np.linalg.norm(delta[[0, 2]])) < 1e-5 or float(np.dot(delta[[0, 2]], direction)) <= 0.0 or signed < -0.004:
                delta[0] = direction[0] * amount
                delta[2] = direction[1] * amount
            for vertex in tri:
                out[int(vertex)] = out[int(vertex)] + delta
            moved = True
        if not moved:
            break
    out[:, 1] = np.maximum(out[:, 1], 0.012)
    return out


def _hem_cloth(name: str) -> bool:
    if name in {"hem_trim", "hood", "headband", "circlet", "necklace", "usekh", "chest_wrap", "chiton_fold", "shendyt_apron"}:
        return False
    if name.startswith(("sandal", "boot", "armband", "bracelet", "glasses")):
        return False
    return garment_rank(name) in {2, 3}


def _seat_hem_trim(layers: list[dict], surface: SurfaceHash) -> None:
    """Seat the hem band on a level ring outside every garment hem and above the floor."""
    trim = next((layer for layer in layers if str(layer.get("name", "")) == "hem_trim"), None)
    if trim is None:
        return
    cloth = [
        np.asarray(layer["posed"], dtype=np.float32)
        for layer in layers
        if _hem_cloth(str(layer.get("name", ""))) and np.asarray(layer["posed"]).shape[0]
    ]
    if not cloth:
        return
    wrapping = [
        points
        for points in cloth
        if float(points[:, 2].max() - points[:, 2].min()) >= 0.14
    ]
    hems = wrapping or cloth
    hem_y = max(min(float(points[:, 1].min()) for points in hems), 0.012)
    # The apron is a front panel, so it does not set the ring height, but the ring
    # still has to clear its hem.
    apron = next((layer for layer in layers if str(layer.get("name", "")) == "shendyt_apron"), None)
    measure = [
        layer
        for layer in layers
        if (_hem_cloth(str(layer.get("name", ""))) or str(layer.get("name", "")) == "shendyt_apron")
        and np.asarray(layer["posed"]).shape[0]
    ]
    bands = []
    for layer in measure:
        points = np.asarray(layer["posed"], dtype=np.float32)
        # Size the ring from cloth at the ring height, including face centres.
        # A hem triangle can bulge past the ring even when its corners stay inside.
        band = points[(points[:, 1] >= hem_y - 0.01) & (points[:, 1] <= hem_y + 0.03)]
        if band.shape[0] == 0:
            local = float(points[:, 1].min())
            band = points[points[:, 1] <= local + 0.04]
        tris = np.asarray(layer["indices"], dtype=np.int32).reshape(-1, 3)
        if tris.shape[0]:
            centers = (points[tris[:, 0]] + points[tris[:, 1]] + points[tris[:, 2]]) / 3.0
            near = centers[(centers[:, 1] >= hem_y - 0.01) & (centers[:, 1] <= hem_y + 0.03)]
            if near.shape[0]:
                band = np.concatenate([band, near], axis=0) if band.shape[0] else near
        if band.shape[0]:
            bands.append(band)
    if not bands:
        return
    band = _outer_hem_samples(np.concatenate(bands, axis=0))
    if band.shape[0] == 0:
        return
    posed = np.asarray(trim["posed"], dtype=np.float32).copy()
    # Size the ring from the garment hem. Body points at ankle height follow the
    # feet, and a running stride would otherwise open the ring into a floor hoop.
    # Local body clearance then keeps the ring outside the legs.
    posed = _place_hem_ring(posed, band, hem_y, 0.014)
    cover = _outer_hem_samples(_hem_cover_samples(measure, hem_y))
    if cover.shape[0]:
        band = cover
    posed = _clear_hem_vertices(posed, surface, BODY_CLEARANCE)
    posed = _clear_hem_centers(posed, np.asarray(trim["indices"]), surface, BODY_CLEARANCE)
    # Body clearance can leave a hem corner outside the ring. Push the ring back out,
    # then clear the body again without shrinking the ring or dropping it off the hem.
    posed = _expand_hem_over_cloth(posed, band, 0.018)
    posed = _clear_hem_vertices(posed, surface, BODY_CLEARANCE)
    posed = _clear_hem_centers(posed, np.asarray(trim["indices"]), surface, BODY_CLEARANCE)
    posed = _expand_hem_over_cloth(posed, band, 0.018)
    posed = _level_hem_ring(posed, hem_y)
    posed = _clear_hem_vertices(posed, surface, BODY_CLEARANCE)
    posed = _clear_hem_centers(posed, np.asarray(trim["indices"]), surface, BODY_CLEARANCE)
    posed = _expand_hem_over_cloth(posed, band, 0.018)
    posed = _clear_hem_vertices(posed, surface, BODY_CLEARANCE)
    posed = _clear_hem_centers(posed, np.asarray(trim["indices"]), surface, BODY_CLEARANCE)
    posed = _expand_hem_over_cloth(posed, band, 0.018)
    posed = _clear_hem_vertices(posed, surface, BODY_CLEARANCE)
    # Finish outside the cloth. A body push can slide a ring vertex inward past the hem.
    posed = _expand_hem_over_cloth(posed, band, 0.018)
    posed = _clear_hem_vertices(posed, surface, BODY_CLEARANCE)
    posed = _expand_hem_over_cloth(posed, band, 0.018)
    posed = _push_hem_edges_outside(posed, np.asarray(trim["indices"]), band, 0.022)
    posed = _level_hem_ring(posed, hem_y)
    trim["posed"] = posed


def _level_hem_ring(posed: np.ndarray, hem_y: float) -> np.ndarray:
    out = np.asarray(posed, dtype=np.float32).copy()
    mid = float(np.median(out[:, 1]))
    out[:, 1] = np.where(out[:, 1] >= mid, hem_y + 0.018, max(hem_y, 0.012))
    return out


def _hem_cover_samples(measure: list[dict], hem_y: float) -> np.ndarray:
    """Cloth at the trim height, including face centres, so the ring covers the hem it sits on."""
    samples = []
    for layer in measure:
        points = np.asarray(layer["posed"], dtype=np.float32)
        near = points[(points[:, 1] >= hem_y - 0.012) & (points[:, 1] <= hem_y + 0.04)]
        if near.shape[0]:
            samples.append(near)
        tris = np.asarray(layer["indices"], dtype=np.int32).reshape(-1, 3)
        if tris.shape[0]:
            centers = (points[tris[:, 0]] + points[tris[:, 1]] + points[tris[:, 2]]) / 3.0
            hit = centers[(centers[:, 1] >= hem_y - 0.012) & (centers[:, 1] <= hem_y + 0.04)]
            if hit.shape[0]:
                samples.append(hit)
    if not samples:
        return np.zeros((0, 3), dtype=np.float32)
    return np.concatenate(samples, axis=0)


def _outer_hem_samples(band: np.ndarray) -> np.ndarray:
    """Drop folded cloth that landed near the hem centre. Those samples collapse the ring."""
    if band.shape[0] == 0:
        return band
    center = _hem_center(band)
    radius = np.linalg.norm(band[:, [0, 2]] - center, axis=1)
    floor = max(0.05, float(np.median(radius)) * 0.45)
    kept = band[radius >= floor]
    return kept if kept.shape[0] else band


def _hem_center(band: np.ndarray) -> np.ndarray:
    return np.array(
        [(float(band[:, 0].min()) + float(band[:, 0].max())) * 0.5, (float(band[:, 2].min()) + float(band[:, 2].max())) * 0.5],
        dtype=np.float32,
    )


def _hem_radius_at(band: np.ndarray, center: np.ndarray, angle: float, margin: float) -> float:
    delta = band[:, [0, 2]] - center
    cloth_angle = np.arctan2(delta[:, 1], delta[:, 0])
    cloth_radius = np.linalg.norm(delta, axis=1)
    diff = np.abs((cloth_angle - angle + np.pi) % (2.0 * np.pi) - np.pi)
    near = diff <= 0.40
    if np.any(near):
        return float(cloth_radius[near].max()) + margin
    nearest = int(np.argmin(diff))
    return float(cloth_radius[nearest]) + margin


def _place_hem_ring(posed: np.ndarray, band: np.ndarray, hem_y: float, margin: float) -> np.ndarray:
    out = np.asarray(posed, dtype=np.float32).copy()
    center = _hem_center(band)
    radial = out[:, [0, 2]] - center
    angle = np.arctan2(radial[:, 1], radial[:, 0])
    for index, heading in enumerate(angle):
        radius = _hem_radius_at(band, center, float(heading), margin)
        out[index, 0] = center[0] + radius * math.cos(float(heading))
        out[index, 2] = center[1] + radius * math.sin(float(heading))
    mid = float(np.median(out[:, 1]))
    out[:, 1] = np.where(out[:, 1] >= mid, hem_y + 0.018, hem_y)
    return out


def _push_hem_edges_outside(posed: np.ndarray, indices: np.ndarray, band: np.ndarray, margin: float) -> np.ndarray:
    """Push a hem edge out when a cloth sample sits beyond the chord between its vertices."""
    out = np.asarray(posed, dtype=np.float32).copy()
    if band.shape[0] == 0 or out.shape[0] == 0:
        return out
    center = _hem_center(band)
    edges = set()
    for tri in np.asarray(indices, dtype=np.int32).reshape(-1, 3):
        edges.add(tuple(sorted((int(tri[0]), int(tri[1])))))
        edges.add(tuple(sorted((int(tri[1]), int(tri[2])))))
        edges.add(tuple(sorted((int(tri[2]), int(tri[0])))))
    for _ in range(4):
        moved = False
        for point in band:
            sample = point[[0, 2]]
            for ia, ib in edges:
                a = out[ia, [0, 2]]
                b = out[ib, [0, 2]]
                span = b - a
                denom = float(np.dot(span, span))
                t = 0.0 if denom < 1e-12 else float(np.clip(np.dot(sample - a, span) / denom, 0.0, 1.0))
                closest = a + span * t
                if float(np.linalg.norm(sample - closest)) > 0.08:
                    continue
                sample_r = float(np.linalg.norm(sample - center))
                edge_r = float(np.linalg.norm(closest - center))
                if sample_r + margin <= edge_r:
                    continue
                radial = closest - center
                length = float(np.linalg.norm(radial))
                direction = np.array([0.0, 1.0], dtype=np.float32) if length < 1e-5 else (radial / length).astype(np.float32)
                push = sample_r + margin - edge_r
                out[ia, 0] += direction[0] * push
                out[ia, 2] += direction[1] * push
                out[ib, 0] += direction[0] * push
                out[ib, 2] += direction[1] * push
                moved = True
        if not moved:
            break
    return out


def _expand_hem_over_cloth(posed: np.ndarray, band: np.ndarray, margin: float) -> np.ndarray:
    """Grow the ring wherever a hem sample still sits outside it."""
    out = np.asarray(posed, dtype=np.float32).copy()
    center = _hem_center(band)
    ring = out[:, [0, 2]] - center
    ring_angle = np.arctan2(ring[:, 1], ring[:, 0])
    ring_radius = np.linalg.norm(ring, axis=1)
    for point in band:
        delta = point[[0, 2]] - center
        heading = math.atan2(float(delta[1]), float(delta[0]))
        need = math.hypot(float(delta[0]), float(delta[1])) + margin
        diff = np.abs((ring_angle - heading + np.pi) % (2.0 * np.pi) - np.pi)
        for index in np.flatnonzero(diff <= 0.40):
            if float(ring_radius[index]) >= need:
                continue
            out[index, 0] = center[0] + need * math.cos(float(ring_angle[index]))
            out[index, 2] = center[1] + need * math.sin(float(ring_angle[index]))
            ring_radius[index] = need
    return out
