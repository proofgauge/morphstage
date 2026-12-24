from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.character import evaluate_character  # noqa: E402
from lib.collide import (  # noqa: E402
    BODY_CLEARANCE,
    LAYER_CLEARANCE,
    SHELL_LAYER_CLEARANCE,
    body_surface,
    covered_poke_count,
    garment_rank,
    penetration_stats,
    source_gaps,
    spine_polyline,
)
from lib.lbs import skin_normals  # noqa: E402
from lib.orient import orient_points  # noqa: E402
from lib.scene import load_scene  # noqa: E402


def _collision_normals(evaluated: dict) -> np.ndarray:
    asset = evaluated["asset"]
    normals = skin_normals(asset["normals"], asset["skin_index"], asset["skin_weight"], evaluated["rotations"])
    orient = np.asarray(getattr(evaluated["pose"], "orient", np.zeros(3)), dtype=np.float32)
    return orient_points(normals, np.zeros(3, dtype=np.float32), orient)


def _scene(outfit: str, clip: str, wind: dict | None = None, morphs: dict | None = None) -> dict:
    scene = load_scene(ROOT / "presets" / "studio_turntable.json")
    scene["character"]["outfit"] = outfit
    scene["animation"]["clip"] = clip
    if wind:
        scene["wind"] = wind
    if morphs:
        scene["character"]["morphs"].update(morphs)
    return scene


def _triangle_centers(points: np.ndarray, indices: np.ndarray) -> np.ndarray:
    tris = np.asarray(indices, dtype=np.int32).reshape(-1, 3)
    if tris.shape[0] == 0:
        return np.zeros((0, 3), dtype=np.float32)
    return (points[tris[:, 0]] + points[tris[:, 1]] + points[tris[:, 2]]) / 3.0


def _assert_outside_body(evaluated: dict) -> None:
    body = evaluated["body"]
    normals = _collision_normals(evaluated)
    surface = body_surface(body, normals, evaluated["asset"]["masks"]["skin"])
    for layer in evaluated["layers"]:
        if garment_rank(layer["name"]) is None:
            continue
        sources = layer.get("sources")
        if sources is not None and len(sources) == len(layer["posed"]):
            gaps = source_gaps(layer["posed"], body, normals, np.asarray(sources))
            assert float(gaps.min()) >= BODY_CLEARANCE - 1e-4, layer["name"]
            assert int(np.count_nonzero(gaps < 0.001)) == 0, layer["name"]
        else:
            inside, worst = penetration_stats(layer["posed"], surface, 0.001)
            assert inside == 0, (layer["name"], inside, worst)
            centers = _triangle_centers(layer["posed"], layer["indices"])
            buried, center_worst = penetration_stats(centers, surface, 0.0)
            assert buried == 0, (layer["name"], "center", buried, center_worst)


def _stays_under_outer(name: str) -> bool:
    """Footwear and jewelry stay visible. Cloth layers stay under the coat or drape."""
    if name.startswith(("sandal", "boot", "armband", "bracelet", "glasses")):
        return False
    return name not in {"circlet", "headband", "necklace", "usekh", "staff", "cane", "cane_crook"}


def _assert_layers(evaluated: dict, *, outfit: str = 'unknown', clip: str = 'unknown', time: float = 0.0) -> None:
    case = f"outfit={outfit} clip={clip} t={time:.2f}s"
    body = evaluated["body"]
    normals = _collision_normals(evaluated)
    surface = body_surface(body, normals, evaluated["asset"]["masks"]["skin"])
    layers = [layer for layer in evaluated["layers"] if garment_rank(layer["name"]) is not None]
    for outer in layers:
        outer_rank = garment_rank(outer["name"])
        for inner in layers:
            inner_rank = garment_rank(inner["name"])
            if inner_rank is None or outer_rank is None or inner_rank >= outer_rank:
                continue
            jewelry = ("usekh", "necklace", "circlet", "headband")
            if inner["name"].startswith(("armband", "bracelet", "sandal", "boot")) or outer["name"].startswith(("armband", "bracelet", "sandal", "boot")) or inner["name"] in jewelry or outer["name"] in jewelry:
                continue
            if inner.get("sources") is not None and outer.get("sources") is not None:
                inner_map = {int(source): index for index, source in enumerate(inner["sources"])}
                for index, source in enumerate(outer["sources"]):
                    source = int(source)
                    if source not in inner_map:
                        continue
                    outer_gap = float(np.dot(outer["posed"][index] - body[source], normals[source]))
                    inner_gap = float(np.dot(inner["posed"][inner_map[source]] - body[source], normals[source]))
                    assert outer_gap >= inner_gap + SHELL_LAYER_CLEARANCE - 1e-4, (
                        f"{case} inner={inner['name']} outer={outer['name']} "
                        f"outer_gap={outer_gap} required_gap={inner_gap + SHELL_LAYER_CLEARANCE - 1e-4}"
                    )
            elif _stays_under_outer(inner["name"]):
                spine = spine_polyline(evaluated["joints"], evaluated["asset"]["manifest"]["jointNames"])
                inner_points = inner["posed"]
                inner_indices = inner["indices"]
                reach = None
                if outer["name"] == "hem_trim":
                    # The trim is a thin ring. Cloth wider above the ring is the garment,
                    # and only a sample inside the ring's own height can pass through it.
                    reach = 0.04
                    low = float(outer["posed"][:, 1].min()) - 0.012
                    high = float(outer["posed"][:, 1].max()) + 0.012
                    keep = (inner_points[:, 1] >= low) & (inner_points[:, 1] <= high)
                    inner_points = inner_points[keep]
                    remap = np.full(keep.shape[0], -1, dtype=np.int32)
                    remap[keep] = np.arange(int(np.count_nonzero(keep)), dtype=np.int32)
                    tris = np.asarray(inner["indices"], dtype=np.int32).reshape(-1, 3)
                    kept_tris = [tri for tri in tris if np.all(keep[tri])]
                    inner_indices = remap[np.asarray(kept_tris, dtype=np.int32)].reshape(-1) if kept_tris else np.zeros(0, dtype=np.int32)
                kwargs = {"spine": spine, "inner_indices": inner_indices, "surface": surface}
                if reach is not None:
                    kwargs["reach"] = reach
                pokes = covered_poke_count(inner_points, outer["posed"], outer["indices"], **kwargs)
                assert pokes == 0, (
                    f"{case} inner={inner['name']} outer={outer['name']} remaining_covered_pokes={pokes}"
                )


def test_garments_stay_outside_the_body_across_poses_wind_and_morphs():
    wind = {"strength": 0.85, "direction_deg": 70, "gust": 0.4, "turbulence": 0.3}
    cases = [
        ("casual_tee_jeans", "walk", wind, None),
        ("casual_tee_jeans", "run", wind, None),
        ("casual_tee_jeans", "crouch", None, None),
        ("casual_tee_jeans", "kneel", None, None),
        ("greek_chiton", "pray", None, None),
        ("casual_tee_jeans", "sleep_supine", None, {"fat": 0.9, "muscle": 0.8, "chest_volume": 0.88, "bust_size": 0.9}),
        ("venus_drape", "idle", wind, {"bust_size": 0.92, "fat": 0.82, "chest_volume": 0.8}),
        ("venus_drape", "walk", wind, None),
        ("egyptian_shendyt", "walk", wind, None),
        ("renaissance_drape", "walk", wind, None),
        ("classical_cloak", "idle", None, None),
    ]
    for outfit, clip, case_wind, morphs in cases:
        evaluated = evaluate_character(_scene(outfit, clip, case_wind, morphs), 0.36)
        assert evaluated["layers"], outfit
        _assert_outside_body(evaluated)


def _front_poke_pixels(
    outer: np.ndarray,
    outer_indices: np.ndarray,
    inner: np.ndarray,
    inner_indices: np.ndarray,
    body: np.ndarray,
    body_normals: np.ndarray,
) -> int:
    """Count front-view pixels where the inner garment draws in front of the outer garment."""
    width, height = 120, 180
    xlim, ylim = (-0.55, 0.55), (-0.05, 1.8)

    def raster(points: np.ndarray, indices: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        depth = np.full((height, width), -1e9, dtype=np.float32)
        tri = np.full((height, width), -1, dtype=np.int32)
        for tri_index, (a, b, c) in enumerate(np.asarray(indices).reshape(-1, 3)):
            pts = points[[int(a), int(b), int(c)]]
            xs = (pts[:, 0] - xlim[0]) / (xlim[1] - xlim[0]) * (width - 1)
            ys = (1.0 - (pts[:, 1] - ylim[0]) / (ylim[1] - ylim[0])) * (height - 1)
            zs = pts[:, 2]
            minx, maxx = int(max(0, np.floor(xs.min()))), int(min(width - 1, np.ceil(xs.max())))
            miny, maxy = int(max(0, np.floor(ys.min()))), int(min(height - 1, np.ceil(ys.max())))
            v0 = np.array([xs[1] - xs[0], ys[1] - ys[0]])
            v1 = np.array([xs[2] - xs[0], ys[2] - ys[0]])
            denom = v0[0] * v1[1] - v1[0] * v0[1]
            if abs(denom) < 1e-8:
                continue
            for y in range(miny, maxy + 1):
                for x in range(minx, maxx + 1):
                    v2 = np.array([x - xs[0], y - ys[0]])
                    u = (v2[0] * v1[1] - v1[0] * v2[1]) / denom
                    v = (v0[0] * v2[1] - v2[0] * v0[1]) / denom
                    if u >= -0.01 and v >= -0.01 and u + v <= 1.01:
                        z = zs[0] + u * (zs[1] - zs[0]) + v * (zs[2] - zs[0])
                        if z > depth[y, x]:
                            depth[y, x] = z
                            tri[y, x] = tri_index
        return depth, tri

    outer_depth, outer_tri = raster(outer, outer_indices)
    inner_depth, _inner_tri = raster(inner, inner_indices)
    covered = outer_depth > -1e8
    poke = covered & (inner_depth > outer_depth + 0.002)
    # Ignore the silhouette and garment openings. A poke is the inner layer showing
    # through a covered interior of the outer garment.
    interior = np.zeros_like(poke)
    interior[4:-4, 4:-4] = (
        covered[4:-4, 4:-4]
        & covered[:-8, 4:-4]
        & covered[8:, 4:-4]
        & covered[4:-4, :-8]
        & covered[4:-4, 8:]
    )
    # The far side of a coat can sit behind an opening. Count a crossing only
    # where the nearest outer triangle faces the camera.
    facing = np.zeros_like(poke)
    tris = np.asarray(outer_indices).reshape(-1, 3)
    for y, x in zip(*np.where(poke & interior)):
        tri_index = int(outer_tri[y, x])
        if tri_index < 0:
            continue
        a, b, c = tris[tri_index]
        normal = np.cross(outer[int(b)] - outer[int(a)], outer[int(c)] - outer[int(a)])
        length = float(np.linalg.norm(normal))
        if length <= 1e-8:
            continue
        normal = normal / length
        centroid = (outer[int(a)] + outer[int(b)] + outer[int(c)]) / 3.0
        nearest = int(np.argmin(np.sum((body - centroid) ** 2, axis=1)))
        if float(np.dot(normal, body_normals[nearest])) < 0.0:
            normal = -normal
        if normal[2] > 0.15:
            facing[y, x] = True
    return int(np.count_nonzero(facing))


@pytest.mark.parametrize(
    ("outfit", "clip"),
    [
        ("overcoat", "walk"),
        ("overcoat", "run"),
        ("roman_toga", "walk"),
        ("roman_toga", "run"),
        ("roman_toga", "kneel"),
    ],
)
def test_outer_coats_and_drapes_stay_outside_inner_garments(outfit: str, clip: str, capsys):
    # Same five scenes, same wind, same time and tests; one evaluation per case.
    # Separate cases ensure a failing early pose cannot conceal later ones.
    time = 0.36
    wind = {"strength": 0.8, "direction_deg": 40, "gust": 0.35, "turbulence": 0.25}
    evaluated = evaluate_character(_scene(outfit, clip, wind), time)
    with capsys.disabled():
        print("MORPHSTAGE_WIND_CASE", outfit, clip, time, "actual_force", evaluated["wind_force"].tolist())
    _assert_outside_body(evaluated)
    _assert_layers(evaluated, outfit=outfit, clip=clip, time=time)
    layers = {layer["name"]: layer for layer in evaluated["layers"]}
    body = evaluated["body"]
    body_normals = _collision_normals(evaluated)
    if outfit == "roman_toga":
        poke = _front_poke_pixels(
            layers["toga"]["posed"],
            layers["toga"]["indices"],
            layers["tunica"]["posed"],
            layers["tunica"]["indices"],
            body,
            body_normals,
        )
        assert poke == 0, (
            f"outfit={outfit} clip={clip} t={time:.2f}s "
            f"inner=tunica outer=toga remaining_front_poke_pixels={poke}"
        )
    if outfit == "overcoat":
        poke = _front_poke_pixels(
            layers["coat_body"]["posed"],
            layers["coat_body"]["indices"],
            layers["top"]["posed"],
            layers["top"]["indices"],
            body,
            body_normals,
        )
        assert poke == 0, (
            f"outfit={outfit} clip={clip} t={time:.2f}s "
            f"inner=top outer=coat_body remaining_front_poke_pixels={poke}"
        )

def test_unclad_figure_has_no_garment_layers():
    evaluated = evaluate_character(_scene("anatomical_figure", "idle"), 0.0)
    assert evaluated["layers"] == []
