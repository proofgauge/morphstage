"""Part entry points and card tests. Card space is right handed with Z up."""

from pathlib import Path
import ast, csv, sys, json, inspect
from details import shots
from studio import *
from fit import Audit
from run import quads
from letters import runs

HERE = ROOT / "cards"
regions = {
    "levant": "西アジアの旅人",
    "egypt": "エジプト",
    "wilderness": "荒れ野",
    "priesthood": "祭司",
    "highland": "山地の王国",
    "assyria": "アッシリア",
    "babylon": "バビロン",
    "persia": "ペルシア",
}


def ground(x, y):
    return 0.0


def role(name):
    def generate(height=1.7, action="stand", frame=0):
        m = build(name, action, frame, height)
        return m, dict(parts)

    generate.__name__ = name
    return generate


for name in styles:
    globals()[name] = role(name)


def views(name, v):
    span = max(v[:, 2].max() * 1.122, 2.15 * np.abs(v[:, :2]).max() * 792 / 448)
    aim = [0, 0, v[:, 2].max() * 0.493]
    for angle, label in zip([0, -90, 180], ["正面", "横", "背中"]):
        yield angle, aim, span, 0.057, 448, 792, styles[name].label + "・" + label
    for key, a, at, sz, slope, label in shots:
        if name == key:
            yield a, at, sz, slope, 1280, 920, label


def camera(angle, aim, span, tilt, w, h, label):
    a = np.deg2rad(angle)
    d = unit(V([-sin(a), cos(a), -tilt]))
    right = unit(np.cross(d, [0, 0, 1]))
    up = np.cross(right, d)
    eye = aim - d * span * 3.7
    sun = unit(-right * 0.87 - d * 0.844 + up * 1.12)
    return dict(
        eye=eye.tolist(),
        look=np.asarray(aim).tolist(),
        lens=3.7 * h / w * 36,
        hour="day",
        says=label,
    ), sun.tolist()


def filename(name):
    return HERE / (name + ".part.json")


def data(name):
    return decode(ROOT / "models" / (name + ".glb"))


def recipe(key, src):
    g = Stage(src)
    v = g.v[:, :3]
    m, _ = globals()[key](1.7, "sit", 0)
    shots0, lights = zip(*(camera(*a) for a in views(key, v)))
    return dict(
        name=key,
        kind="person",
        ja=m.label,
        words=list(
            dict.fromkeys(
                [m.label, regions[m.group], key.replace("_", " "), m.group, m.role]
            )
        ),
        module="src/cards.py",
        call=f"{key}(height=1.7, action='stand', frame=0)",
        world="bible",
        hours=["day"],
        size_m=np.ptp(v, axis=0).tolist(),
        ground="ground(x,y) -> z",
        stand=[[0.0, 0.0, 0.0]],
        seat=[[0.0, 0.0, m.chair * m.scale, 0.0]],
        views=list(shots0),
        light=dict(sun=lights[0], lamps=[]),
        never=[
            "実在の人物の肖像",
            "史実としての色や裁断の断定",
            "別体型への無検査の流用",
        ],
        **{
            "from": "手続き生成、MIT。資料.md 参照。"
            + ("字形は Noto Sans Hebrew、SIL OFL 1.1。" if key == "ephod" else "")
        },
    )


def write_cards():
    HERE.mkdir(exist_ok=True)
    for key in styles:
        filename(key).write_text(
            json.dumps(recipe(key, data(key)), indent=2, ensure_ascii=False) + "\n"
        )


def test(key):
    c = json.loads(filename(key).read_text())
    src = data(key)
    assert c == recipe(key, src)
    assert (ROOT / c["module"]).resolve() == Path(__file__).resolve()
    expr = ast.parse(c["call"], mode="eval").body
    fn = globals()[expr.func.id]
    args = {v.arg: ast.literal_eval(v.value) for v in expr.keywords}
    assert fn.__name__ == key and args == {
        k: v.default for k, v in inspect.signature(fn).parameters.items()
    }
    a = Audit()
    foot = []
    for state in ["stand", "seat"]:
        for x, y, *rest in c[state]:
            assert x == y == rest[-1] == 0.0
            m, group = fn(**(args if state == "stand" else args | {"action": "sit"}))
            assert m.sit == (state == "seat")
            if m.sit:
                assert abs(rest[0] - m.chair * m.scale) < 1.0e-5
            assert a.contact() == 0, (key, state)
            sole = group["Shoes"]["Leather"]
            for s in np.array_split(np.arange(len(sole)), 2):
                u = np.vstack([sole[i][0] for i in s])
                x0, z0, y0 = u[u[:, 1].argmin()]
                err = abs(z0 - ground(x + x0, y - y0))
                assert err < 0.01
                foot.append(round(float(err) * 1000, 6))
            if not m.sit:
                assert set(group) == set(src[0])
                h = np.max(
                    [
                        p[:, 1].max()
                        for k, g in group.items()
                        if k.startswith("Body.")
                        and k not in ("Body.hair", "Body.beard")
                        for array in g.values()
                        for p, *_ in array
                    ]
                )
                assert abs(h - 1.7) < 0.001, (key, h)
                for part, mats in group.items():
                    for mat, bits in mats.items():
                        p, _, _, _, faces = collect(bits)
                        quads(faces)
                        v, f = src[0][part][mat]
                        assert np.allclose(
                            v[:, :3], p[:, [0, 2, 1]] * [1, -1, 1], rtol=0, atol=1e-6
                        )
                        assert np.array_equal(f, faces)
                if key == "ephod":
                    assert sorted(k for k in group if k.startswith("Gem")) == [
                        f"Gem{i:02d}" for i in range(1, 13)
                    ]
                    assert (
                        len(group["Bell"]["Gold"]) == 20
                        and len(group["Letters"]["Wood"][0][0]) == len(runs()) * 4
                    )
    g = Stage(src)
    v = g.v[:, :3]
    minborder = 1.0
    for j, view in enumerate(c["views"]):
        e = np.array(view["eye"])
        d = unit(np.array(view["look"]) - e)
        right = unit(np.cross(d, [0, 0, 1]))
        up = np.cross(right, d)
        depth = (v - e) @ d
        assert depth.min() > 0.0
        # Only actor triangles are in this scene. A hit must lie inside the actor's depth interval.
        p, r = np.float32(e), np.float32(d)
        assert lib.visible(ptr(p), ptr(r), ct.c_float(max(0.0002, depth.min() - 0.001)))
        assert not lib.visible(ptr(p), ptr(r), ct.c_float(depth.max() + 0.001)), (
            key,
            j,
        )
        if j < 3:
            xy = (
                ((v - e) @ np.array([right, up]).T) / depth[:, None] * view["lens"] / 36
            )
            border = 0.5 - (np.abs(xy) * [1, 448 / 792]).max()
            assert border > 0, (key, j, border)
            minborder = min(minborder, border)
    size = (ROOT / "models" / (key + ".glb")).stat().st_size
    assert size <= 20000000
    return [
        key,
        size,
        len(g.v),
        len(g.f),
        *foot,
        len(c["views"]),
        round(float(minborder) * 100, 3),
    ]


if __name__ == "__main__":
    if "--write" in sys.argv:
        write_cards()
    rows = []
    for key in styles:
        row = test(key)
        rows.append(row)
        print(*row, flush=True)
    with (ROOT / "card-tests.csv").open("w") as f:
        csv.writer(f, lineterminator="\n").writerows(
            [
                [
                    "role",
                    "bytes",
                    "vertices",
                    "triangles",
                    "stand_foot1_mm",
                    "stand_foot2_mm",
                    "sit_foot1_mm",
                    "sit_foot2_mm",
                    "views",
                    "min_margin_percent",
                ],
                *rows,
            ]
        )
