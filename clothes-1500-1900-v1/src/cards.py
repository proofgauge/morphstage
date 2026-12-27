"""Programmatic entry, bounds, two soles per anchor and view tests on GLB."""

import ast
from studio import *
from run import quads

cards = ROOT / "cards"
keywords = dict(
    faculty="teacher",
    friar="black habit",
    pressman="printer",
    trader="merchant",
    matron="merchant household",
    field="farmer",
    crown="king",
    clerk="official",
    guard="soldier",
    rope="brown habit",
    noble="noble",
    deck="crew",
    puritan="puritan",
    coif="puritan woman",
    preacher="preacher",
    pit="coal miner",
    lady="lady",
    sailor="sailor",
    mission="missionary",
    nurse="nurse",
    mill="factory worker",
    settler="settler",
    child="child",
)


def ground(x, y):
    return 0.0


def entry(key):
    def actor(
        height=size(key), action="stand", frame=0, dirt=None, patch=None, wear=None
    ):
        a = player(key, dirt, patch, wear)
        p = a.frame(action, frame, height)
        return a, p

    return actor


for name in catalog:
    globals()[name.replace("-", "_")] = entry(name)


def glass(name):
    scene(name)
    v = np.vstack([v[:, :3] for v in bank if v.ndim == 2 and v.shape[1] == 15][:-1])
    return v


def view_list(name):
    for a, d in zip([0, 90, 180], ["正面", "横", "背中"]):
        eye, target, lens = camera(a, scale=size(name) / 1.7)
        yield dict(
            eye=eye.tolist(),
            look=target.tolist(),
            lens=lens,
            hour="day",
            says=catalog[name] + "の" + d,
        )
    for i, (key, a, z, x, r, text) in enumerate(details):
        if key != name:
            continue
        eye, target, lens = camera(a, z, x, r)
        yield dict(
            eye=eye.tolist(),
            look=target.tolist(),
            lens=lens,
            hour="dusk" if i == 5 else "day",
            says=text,
        )


def recipe(name, v):
    who, year = name.split("-")
    views = list(view_list(name))
    return dict(
        name=name,
        ja=catalog[name],
        kind="person",
        words=[catalog[name], keywords[who], year + "年頃", name.replace("-", " ")],
        module="src/cards.py",
        call=name.replace("-", "_") + f"(height={size(name)}, action='stand', frame=0)",
        hours=sorted({d["hour"] for d in views}),
        size_m=np.ptp(v, axis=0).tolist(),
        ground="ground(x,y) -> z",
        stand=[[0.0, 0.0, 0.0]],
        views=views,
        light=dict(sun=unit(V([-0.783, -1.162, 1.341])).tolist(), lamps=[]),
        never=[
            "実在人物の再現",
            "衣装から所属を断定する用途",
            "未検証の体型への直接転用",
        ],
        **{
            "from": "既存の衣装生成コードを改修。追加造形もコード製。出典・許諾範囲は資料.md参照。"
        },
    )


def test(name, generate):
    v = glass(name)
    file = cards / (name + ".part.json")
    if generate:
        file.write_text(
            json.dumps(recipe(name, v), indent=2, ensure_ascii=False) + "\n"
        )
    c = json.loads(file.read_text())
    assert recipe(name, v) == c
    call = ast.parse(c["call"], mode="eval").body
    assert isinstance(call, ast.Call) and call.func.id == name.replace("-", "_")
    fn = globals()[call.func.id]
    kwargs = {e.arg: ast.literal_eval(e.value) for e in call.keywords}
    a, p = fn(**kwargs)
    assert a.check(p) == 0 and np.allclose(v, p, atol=2e-7, rtol=0)
    assert abs(p[a.names == "form-head", 2].max() - size(name)) < 1.0e-4
    for _, _, _, f, _ in a.parts:
        quads(f)
    mm = []
    for x, y, angle in c["stand"]:
        assert angle == x == y == 0.0
        actor, q = fn(**(kwargs | dict(height=1.7)))
        assert (
            np.isclose(q[actor.names == "form-head", 2].max(), 1.7)
            and actor.check(q) == 0
        )
        for u, pts in [(a, p), (actor, q)]:
            for mask in u.feet:
                bottom = pts[mask]
                fx, fy, fz = bottom[np.argmin(bottom[:, 2])]
                mm.append(float(abs(fz - ground(x + fx, y + fy))) * 1000)
    assert max(mm) <= 10
    margins = []
    for i, view in enumerate(c["views"]):
        e = V(view["eye"])
        target = V(view["look"])
        d = unit(target - e)
        right = unit(np.cross(d, Z))
        up = np.cross(right, d)
        depth = (v - e) @ d
        assert depth.min() > 0
        vp = V([*e, *target, 14.21], "f")
        ids = np.zeros((1, 1), "i")
        lib.prepare(1, 1, 0, 1, 0, ptr(vp))
        lib.identify(ptr(ids))
        assert 0 < ids.item() < len(labels), (name, i, ids)
        if i < 3:
            pos = np.abs((v - e) @ V([right, up]).T) / depth[:, None] * [1, 2 / 3]
            margin = 0.5 - pos.max() * view["lens"] / 36
            assert margin > 0.016, (name, margin)
            margins.append(margin)
    length = (ROOT / "scenes" / (name + ".glb")).stat().st_size
    assert length < 20000000
    return [
        name,
        length,
        len(v),
        len(c["views"]),
        max(mm),
        round(float(min(margins)) * 100, 4),
    ]


if __name__ == "__main__":
    cards.mkdir(exist_ok=True)
    results = []
    for name in catalog:
        row = test(name, "--write" in sys.argv)
        print(*row, flush=True)
        results.append(row)
    write(
        ROOT / "card-tests.csv",
        [
            [
                "role",
                "bytes",
                "vertices",
                "views",
                "largest_foot_error_mm",
                "min_border_percent",
            ],
            *results,
        ],
    )
