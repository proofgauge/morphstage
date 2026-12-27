"""Write a callable part manifest. Read it back through a closed function registry."""

import ast
import json
from pathlib import Path
import sys
import numpy as np
from guard import soldier
from kit import LEVELS, arms_rack, shield, make
from yard import CONFIG, scene, camera
from show import view
from view import pack, trace, direction

REGISTRY = {
    ("guard.py", "soldier"): soldier,
    ("kit.py", "arms_rack"): arms_rack,
    ("kit.py", "shield"): shield,
    ("yard.py", "scene"): scene,
}
FIGURES = dict(line="一般兵", palace="宮殿の番兵", command="指揮官")
ACTIONS = dict(
    watch="立ち番と振り向き",
    escort="並んで歩く",
    wait="戸の前で待つ",
    open="門を押し開ける",
)


def call(card):
    expr = ast.parse(card["call"], mode="eval").body
    assert (
        isinstance(expr, ast.Call)
        and isinstance(expr.func, ast.Name)
        and not expr.keywords
    )
    fun = REGISTRY[card["module"], expr.func.id]
    return fun(*[ast.literal_eval(v) for v in expr.args])


def description(name):
    if name in LEVELS:
        kind, ja, mod, expr, shot = (
            "person",
            FIGURES[name],
            "guard.py",
            f"soldier('{name}', 'watch', 0.0)",
            view(),
        )
        terms = [
            "東ローマ",
            "兵",
            "soldier",
            "spear",
            name,
            dict(line="革", palace="鎖帷子", command="小札")[name],
        ]
    elif name in CONFIG:
        time = dict(watch=1.45, escort=2.1, wait=1.7, open=2.35)[name]
        kind, ja, mod, expr, shot = (
            "act",
            ACTIONS[name],
            "yard.py",
            f"scene('{name}', {time})",
            camera(name, time),
        )
        terms = ["東ローマ", "兵", "動作", "guard", name]
    elif name == "oval":
        kind, ja, mod, expr, shot = (
            "prop",
            "長円盾",
            "kit.py",
            "shield()",
            view(0, 0, 2.01, (0, 0)),
        )
        terms = ["盾", "shield", "ΧΡ"]
    else:
        kind, ja, mod, expr, shot = (
            "prop",
            "弓と矢筒と直剣",
            "kit.py",
            "arms_rack()",
            view(-0.27, 0.66, 2.72, (0.16, 0)),
        )
        terms = ["弓", "直剣", "矢筒", "bow", "quiver", "sword"]
    eye, look, fov, _ = shot
    return dict(
        name="east-" + name,
        kind=kind,
        ja=ja,
        words=[ja, *terms],
        module=mod,
        call=expr,
        world="7c",
        hours=["day"],
        views=[
            dict(
                eye=eye.tolist(),
                look=look.tolist(),
                lens=float(18 / np.tan(np.deg2rad(fov / 2))),
                hour="day",
                says=ja,
            )
        ],
        light=dict(sun=direction("day").tolist(), lamps=[]),
        never=["他年代の軍装の確定資料", "発掘品の等寸複製"],
        **{"from": "Procedural shapes, MIT. Historical comparisons in SOURCES.md"},
    )


def extent(g):
    # For an act measure its actors and equipment, omitting the background.
    p = np.concatenate(
        [v.p for v in g.parts if v.node not in ("court", "entry", "leaf")]
    )
    return np.ptp(p, axis=0).astype(float)


def verify(path):
    card = json.loads(path.read_text())
    g = call(card)
    assert card["name"] + ".part.json" == path.name
    assert np.allclose(extent(g), card["size_m"], atol=1.0e-5)
    assert not card.get("seat") and not card.get("stand")
    if card["kind"] != "prop":
        soles = [v.p[:, 2].min() for v in g.parts if v.node == "boots"]
        assert soles and abs(min(soles)) < 0.01
    # Test a grid around the advertised point; allow an empty central ray between two people.
    geo = pack(g)
    labels = np.repeat([i.node for i in g.parts], [len(i.f) for i in g.parts])
    for shot in card["views"]:
        a, b = np.array(shot["eye"]), np.array(shot["look"])
        targets = [
            b + np.array([x, 0, z])
            for x in np.arange(-0.6, 0.601, 0.06)
            for z in np.arange(-0.16, 0.161, 0.04)
        ]
        seg = np.array([(a, p + (p - a) * 0.3) for p in targets])
        r = trace(geo, seg)
        first = trace(geo, [(a, b)])[0, 1]
        assert first < 0 or labels[int(first)] not in ("entry", "leaf", "court")
        hits = labels[r[r[:, 1] >= 0, 1].astype(int)]
        assert np.sum(~np.isin(hits, ["court", "entry", "leaf"])) >= 5
        # Deliberately block the view and require the guard query to see it.
        blocker = make("entry")
        blocker.box((a + b) / 2, [0.25, 0.25, 0.25], "stone")
        assert trace(pack(blocker), [(a, b)])[0, 1] >= 0


def main(folder, write=False):
    for item in [*LEVELS, *CONFIG, "bow", "oval"]:
        spec = description(item)
        path = folder / (spec["name"] + ".part.json")
        if write:
            g = call(spec)
            spec["size_m"] = extent(g).tolist()
            path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n")
        verify(path)
        print(path, flush=True)


if __name__ == "__main__":
    main(Path("."), "--write" in sys.argv)
