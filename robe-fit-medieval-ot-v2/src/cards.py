"""Real GLB roundtrip and exact card calls. All card numbers use the Z-up interface."""

import ast
import json
import sys

import numpy as np

from ancient import styles as earlier
from assemble import build, parts
from costume import ROOT, collect, costume, intersections, styles, zup
from grading import store
from mesh import unit
from readback import decode

PREFIX = {"black": "黒衣", "white": "白衣", "preacher": "黒い外衣の", "grey": "灰茶の"}
ROLE = {
    "monk": "修道士",
    "nun": "修道女",
    "worker": "働く人",
    "merchant": "商人",
    "spinner": "前掛けの女性",
    "elder": "老人",
    "child": "子供",
    "beggar": "つぎのある服",
    "king": "王",
    "queen": "女王",
    "knight": "騎士",
    "clerk": "聖職者",
    "bishop": "司教",
    "pilgrim": "巡礼者",
    "alb": "礼拝の白麻",
}


def label(k):
    if k in earlier:
        return earlier[k].label
    a = k.split("_")
    if a[0] in PREFIX:
        return (
            PREFIX[a[0]]
            + ROLE[a[1]]
            + ("・頭巾をかぶる" if a[2] == "up" else "・頭巾を下ろす")
        )
    return ROLE[a[0]] + " " + a[1] + "年頃"


def make(k, mesh):
    p, _n, _uv, _col, _f = collect(list(mesh.values()))
    size = np.ptp(p, axis=0)
    h = float(p[:, 2].max())
    views = []
    for i, deg in enumerate([0, -90, 180]):
        a = np.radians(deg)
        aim = np.array([0.0, 0.0, 0.493 * h])
        span = max(h * 1.103, abs(p[:, :2]).max() * 3.62)
        d = unit(np.array([-np.sin(a), np.cos(a), -0.057]))
        eye = aim - d * span * 3.7
        views.append(
            {
                "eye": eye.tolist(),
                "look": aim.tolist(),
                "lens": 36 * 3.7 * 1080 / 640,
                "hour": "day",
                "says": label(k) + "・" + ["正面", "横", "背面"][i],
            }
        )
    return dict(
        name=k,
        kind="prop",
        ja=label(k),
        words=[label(k), k.replace("_", " "), styles[k].role, "衣装", "garment"],
        module="costume.py",
        call=f"costume({k!r}, action='stand', frame=0, shape='mid', height=None)",
        world="bible" if k in earlier else "medieval",
        size_m=size.tolist(),
        views=views,
        never=["人物本体、顔、骨格は含まない", "別素体との交差検査を省略しない"],
        **{
            "from": "Procedural cut and materials, MIT, morphstage cfe7711 and afe73e6, see NOTICE.md"
        },
    )


def visible(p, f, v):
    eye = np.asarray(v["eye"])
    d = unit(np.asarray(v["look"]) - eye)
    t = p[f]
    a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    h = np.cross(d, b)
    det = np.einsum("ij,ij->i", h, a)
    allowed = np.abs(det) > 1e-10
    u = eye - t[:, 0]
    q = np.cross(u, a)
    den = np.where(allowed, det, 1.0)
    x = np.sum(u * h, axis=1) / den
    y = (q @ d) / den
    depth = np.sum(b * q, axis=1) / den
    mask = allowed & (x >= 0) & (y >= 0) & (x + y <= 1) & (depth > 0)
    assert mask.any()
    near = depth[mask].min()
    assert near > np.linalg.norm(eye - v["look"]) - np.linalg.norm(np.ptp(p, axis=0))
    return float(near)


def test(k, write):
    path = ROOT / "src" / (k + ".part.json")
    if write:
        path.write_text(
            json.dumps(make(k, costume(k)), ensure_ascii=False, indent=2) + "\n"
        )
    card = json.loads(path.read_text())
    assert (
        card["module"] == "costume.py"
        and card["kind"] == "prop"
        and "stand" not in card
        and "seat" not in card
    )
    c = ast.parse(card["call"], mode="eval").body
    assert c.func.id == "costume"
    data = costume(
        *(ast.literal_eval(x) for x in c.args),
        **{x.arg: ast.literal_eval(x.value) for x in c.keywords},
    )
    assert card == make(k, data)
    p, _n, _uv, _col, f = collect(list(data.values()))
    assert np.isfinite(p).all() and np.allclose(card["size_m"], np.ptp(p, axis=0))
    near = [visible(p, f, v) for v in card["views"]]
    path = ROOT / "models" / (k + ".glb")
    nodes = decode(path)[0]
    assert {(key, m) for key, g in nodes.items() for m in g} == set(data)
    for (node, mat), (xyz, _, _, _, tri) in data.items():
        assert not node.startswith("Body.")
        gl, idx = nodes[node][mat]
        assert np.array_equal(xyz, gl[:, :3]) and np.array_equal(tri, idx)
    if k in earlier:
        assert "Hose" not in nodes
        assert ("Trousers" in nodes) == k.startswith("persia_")
        assert k.startswith("persia_") or {"Soles", "Straps"} <= set(nodes)
    if k == "ephod":
        assert (
            sum(node.startswith("Gem") for node in nodes) == 12 and "Letters" in nodes
        )
    build(k)
    body = collect(
        [
            t
            for key, g in parts.items()
            for ts in g.values()
            for t in ts
            if key.startswith("Body.")
        ]
    )
    hits = intersections(data, zup(body[0]), body[-1])
    assert hits == 0
    assert path.stat().st_size <= 10_000_000
    print(k, len(f), path.stat().st_size, hits, flush=True)
    return [k, label(k), len(f), path.stat().st_size, hits, *near]


if __name__ == "__main__":
    rows = [test(k, "--write" in sys.argv) for k in styles]
    store("cards.csv", "name label triangles bytes hits front_m side_m back_m", rows)
