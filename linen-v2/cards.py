"""Export cues and test the documented entry point and first-hit visibility."""

from film import *
import importlib.util, ast, json

names = [
    "台上で反物をほどく",
    "耳をつまんで滑らせる",
    "一枚を二つ折りにする",
    "両腕でかかえて歩く",
    "肩で運ぶ",
    "地面に広げる",
    "縁を風が持ち上げる",
    "朝の光とほどけた小布",
]
extra = [
    "unroll bolt",
    "feel between fingers",
    "fold on table",
    "carry on forearms",
    "over shoulder",
    "lay on ground",
    "ripple in wind",
    "first light and second roll",
]


def card(k):
    i = KEYS.index(k)
    sc = frame(k)
    v = stack(sc)
    eye, look, fov = camera(k, 0.0)
    return dict(
        name="linen-" + k,
        kind="act",
        ja=names[i],
        words=["亜麻布", "平織り", names[i], "linen", k, extra[i]],
        module="audit.py",
        call=f"frame('{k}',time_s=0.0)",
        world="bible",
        hours=["day"],
        size_m=np.ptp(v, axis=0).round(7).tolist(),
        views=[
            dict(eye=eye, look=look, lens=18 / np.tan(pi * fov / 360), hour="day", says=names[i])
        ],
        light=dict(sun=unit(V(sun(k, 0))).tolist()),
        never=["人体の包み込み", "乗れる面", "繊維強度の予測"],
        **{
            "from": "Procedural linen-v2 based on linen-v1 (7a372fe), hand hinge from hands-on-things-v1. MIT, see LICENSE."
        },
    )


def write_cards():
    for k in KEYS:
        c = card(k)
        (ROOT / (c["name"] + ".part.json")).write_text(
            json.dumps(c, ensure_ascii=False, indent=2) + "\n"
        )


def load(c):
    assert c["module"] == "audit.py" and c["kind"] == "act"
    a = ast.parse(c["call"], mode="eval").body
    assert isinstance(a, ast.Call) and a.func.id == "frame"
    spec = importlib.util.spec_from_file_location("sample", ROOT / c["module"])
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return getattr(obj, a.func.id)(
        *[ast.literal_eval(z) for z in a.args],
        **{b.arg: ast.literal_eval(b.value) for b in a.keywords},
    )


def ray_test(points, f, materials, view):
    # A sparse image of first hits. Test actual triangles including the table.
    a, b, c = points[f].transpose(1, 0, 2)
    u = b - a
    v = c - a
    eye = V(view["eye"])
    F = unit(V(view["look"]) - eye)
    R = unit(np.cross(F, Z))
    H = np.cross(R, F)
    orig = eye - a
    q = np.cross(orig, u)
    top = (v * q).sum(1)
    hits = []
    for y in [-0.21, 0, 0.21]:
        for x in [-0.49, -0.245, 0, 0.245, 0.49]:
            d = unit(F + (x * R + y * H) * (18 / view["lens"]))
            h = np.cross(d, v)
            det = (u * h).sum(1)
            valid = abs(det) > 1.0e-13
            det = np.where(valid, det, 1.0)
            r = (h * orig).sum(1) / det
            s = (q @ d) / det
            t = top / det
            good = valid & (t > 1.0e-5) & (r >= 0) & (s >= 0) & (r + s <= 1)
            idx = np.argmin(np.where(good, t, np.inf))
            hits.append(int(materials[idx]) if good[idx] else -1)
    return hits


def check():
    paths = sorted(ROOT.glob("*.part.json"))
    assert len(paths) == len(KEYS)
    rows = []
    for path in paths:
        c = json.loads(path.read_text())
        sc = load(c)
        assert c == card(sc.key) and path.stem == c["name"] + ".part"
        # A changing sheet has no standable or seated support. Reject even one.
        assert not c.get("stand") and not c.get("seat")
        v = stack(sc)
        assert abs(np.ptp(v, axis=0) - c["size_m"]).max() < 1e-6
        rest, f, st, _, mat = layout(sc.key)
        points = np.vstack([v[: len(st) - len(rest)], rest])
        for view in c["views"]:
            hits = ray_test(points, f, mat, view)
            n = hits.count(1) + hits.count(2)
            assert n >= 2 and hits[7] in (-1, 0, 1, 2, 3), (sc.key, hits)
            assert hits[7] != 3 or n >= 5
            # A wall placed directly between lens and subject must fail the same rays.
            eye = V(view["eye"])
            focus = V(view["look"])
            plane = eye + 0.05 * (focus - eye)
            axis = unit(np.cross(focus - eye, Z))
            up = unit(np.cross(axis, focus - eye))
            wall = V([plane + a * axis + b * up for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])
            blocked = ray_test(
                np.vstack([points, wall]),
                np.vstack([f, len(points) + V([[0, 1, 2], [0, 2, 3]])]),
                np.r_[mat, 9, 9],
                view,
            )
            assert blocked == [9] * 15
            rows.append([sc.key, n, len(hits), int(hits[7] == 9), blocked.count(9)])
    write("cards", "key visible_cloth_rays rays centre_wall blocked_control", rows)


if __name__ == "__main__":
    if sys.argv[1:] == ["make"]:
        write_cards()
    check()
