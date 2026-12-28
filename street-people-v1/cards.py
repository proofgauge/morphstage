"""Create and exercise the four activity descriptions, including independent standing probes."""

import ast
import importlib
import json
import sys
import numpy as np
from street import ROOT, MODES, SUN, ptr, make
from audit import write

TITLES = ["水がめを運ぶ朝", "市の売り手と買い手", "家路を歩く人たち", "枝と太鼓の行列"]
WORDS = [
    "朝 水くみ 水がめ morning water carriers",
    "昼 かご 店 市 market shoppers",
    "夕方 子ども 薪 家路 油皿 evening return lamps",
    "祭り 行列 小太鼓 procession festival",
]
CALLS = ["make(7)", "make(12)", "make(18)", "make('feast')"]
HOURS = ["day", "day", "dusk", "day"]


def details(g):
    i = MODES.index(g.mode)
    title = TITLES[i]
    view = g.camera()
    places = []
    for a in g.people:
        if a["lane"]:
            continue
        j = a["id"]
        places.append(
            [
                float(g.x[0, j]),
                float(g.s[0, j]),
                float(np.rad2deg(np.pi * 0.5 - float(g.keys[0, j, 3])) % 360),
            ]
        )
    stats, _ = g.inspect()
    span = stats[:, :, 3:6].max((0, 1)) - stats[:, :, :3].min((0, 1))
    light = dict(sun=SUN.tolist())
    lamps = [g.points[0, p["id"], 18].tolist() for p in g.people if p["lamp"]]
    if lamps:
        light["lamps"] = lamps
    return dict(
        name="street-" + g.mode,
        kind="act",
        ja=title,
        words=WORDS[i].split(),
        module="street.py",
        call=CALLS[i],
        world="bible",
        hours=[HOURS[i]],
        size_m=span.tolist(),
        ground="ground(x,y) -> z",
        stand=places,
        views=[dict(eye=view[0], look=view[1], lens=view[2], hour=HOURS[i], says=title)],
        light=light,
        never=["接写の手指", "通り全体の夜景", "建物寸法の復元"],
        **{"from": "Code-generated pedestrians and road. MIT, see SOURCES.md."},
    )


def stand(g, marks, module):
    # Construct a 1.70 m upright figure independently at each ledger entry.
    data = np.repeat(g.data[:1], len(marks), axis=0)
    data[:, 0:4] = [0, 2, 1.7, 1]
    data[:, 9] = 1
    data[:, 35:39] = [0, 5, 0, 0]
    p = np.zeros((1, len(marks), 33), "f")
    base = []
    for i, (x, y, yaw) in enumerate(marks):
        z = module.ground(x, y)
        base.append(z)
        ang = np.deg2rad(90 - yaw)
        p[0, i, :5] = [x, y, z + 0.91, ang, ang]
        for j, sign in enumerate((-1, 1)):
            fx, fy = x + sign * 0.095 * np.cos(ang), y - sign * 0.095 * np.sin(ang)
            p[0, i, 6 + 5 * j : 11 + 5 * j] = [fx, fy, z, ang, 0]
            p[0, i, 16 + 3 * j : 19 + 3 * j] = [fx, fy, z + 0.481]
    a = np.zeros((1, len(marks), 42), "f")
    b = np.zeros((1, len(marks), len(marks)), "B")
    # Fit the crown to 1.70 m using the extrema of the generated body.
    for _ in range(2):
        g.lib.check(len(marks), 1, ptr(data), ptr(p), len(g.sections), ptr(g.sections), ptr(a), ptr(b))
        p[0, :, 2] += 1.7 + np.array(base) - a[0, :, 5]
    assert np.max(abs(a[0, :, 5] - np.array(base) - 1.7)) < 1e-5
    gap = abs(a[0, :, 32:40]).max()
    assert gap <= 0.01 and a[0, :, 6].min() > 0 and not b.any()
    return round(float(gap) * 1000, 6)


def load(path):
    card = json.loads(path.read_text())
    assert card["module"] == "street.py"
    module = importlib.import_module("street")
    call = ast.parse(card["call"], mode="eval").body
    assert isinstance(call, ast.Call) and call.func.id == "make" and not call.keywords
    g = getattr(module, call.func.id)(*[ast.literal_eval(a) for a in call.args])
    assert card == details(g)
    gap = stand(g, card["stand"], module)
    nearest = 1000.0
    for v in card["views"]:
        assert abs(v["eye"][0] - g.road.center(v["eye"][1])) < g.road.width(v["eye"][1]) * 0.5
        for f in [0, 48, 94, 136, 185, 239, 320, 479]:
            g.frame(f, 640, 1, (v["eye"], v["look"], v["lens"]))
            assert g.sight.min() > 0.35 and g.sight.max() < 1000 and np.sum(g.visible > 18) > 5, (
                path,
                f,
                g.sight,
            )
            nearest = min(nearest, g.sight.min())
    return [g.mode, len(card["stand"]), gap, round(float(nearest), 3)]


if __name__ == "__main__":
    result = []
    for k in MODES:
        path = ROOT / ("street-" + k + ".part.json")
        if "--make" in sys.argv:
            path.write_text(json.dumps(details(make(k)), ensure_ascii=False, indent=2) + "\n")
        result.append(load(path))
        print(result[-1], flush=True)
    write(ROOT / "results/placements.csv", "mode stands gap_mm nearest_ray_m", result)
