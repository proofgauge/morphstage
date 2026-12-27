"""Regenerate the cards, then call each public entry point and test its placements."""

from render import *
from program import ground
import json, ast, sys


def seats(a):
    if a.mode < 2:
        return []
    return [
        [float(x), float(y), a.seat, float(np.rad2deg(ang))]
        for i, (x, y, ang) in enumerate(a.places)
        if not (a.mode == 4 and i == 0)
    ]


def card(a):
    v = camera(a, 0)
    data = dict(
        name="meal-" + a.action,
        kind="act",
        ja=a.ja,
        words=["食卓", a.ja, a.action, a.style, "meal"],
        module="program.py",
        call=f"Plan({a.action!r}, count={a.n}, seed={a.seed})",
        hours=["day"],
        views=[
            dict(eye=v[:3].tolist(), look=v[3:6].tolist(), lens=36 / float(v[6]), hour="day", says=a.ja)
        ],
        ground="ground(x,y) -> z",
        never=["流体そのもの", "手を拡大した医療用の運動測定"],
        **{"from": "Procedural motion and meshes (MIT), SOURCES.md"},
    )
    if a.mode != 4:
        data["world"] = ["bible", "bible", "7c", "modern"][a.mode]
    if seats(a):
        data["seat"] = seats(a)
    return data


def figure(x, y, yaw, chair=None):
    # 1.70 m articulated gauge, two 425 mm leg segments and 63 mm to the ankle.
    h = 1.70
    size = 0.425
    pelvic = 0.063 + size * 2 if chair is None else chair + 0.107
    crown = pelvic + (h - 0.913)
    base = np.array([x, y, 0.0])
    fig = [base + Z * crown, base + Z * pelvic]
    for sign in [-1, 1]:
        hip = base + rot(yaw, sign * 0.095 * X + Z * pelvic)
        drop = size if chair is None else max(0.0, pelvic - 0.063 - size + 0.003)
        knee = hip - Z * drop - rot(yaw, Y) * np.sqrt(size**2 - drop**2)
        assert abs(np.linalg.norm(knee - hip) - size) < 1.0e-6
        extra = knee[2] - 0.063
        assert 0 < extra <= size + 1e-7
        ankle = knee - Z * extra - rot(yaw, Y) * np.sqrt(max(0.0, size**2 - extra**2))
        assert abs(np.linalg.norm(knee - ankle) - size) < 1.0e-6
        foot = ankle - Z * 0.063
        fig.extend([hip, knee, ankle, foot])
    if chair is None:
        assert abs(crown - h) < 1.0e-7
    return np.array(fig)


def validate(c):
    assert c["kind"] == "act" and c["module"] == "program.py"
    astcall = ast.parse(c["call"], mode="eval").body
    assert isinstance(astcall, ast.Call) and astcall.func.id == "Plan"
    a = Plan(
        *(ast.literal_eval(e) for e in astcall.args),
        **{e.arg: ast.literal_eval(e.value) for e in astcall.keywords},
    )
    assert "meal-" + a.action == c["name"]
    errors = []
    for key in ["stand", "seat"]:
        for row in c.get(key, []):
            x, y, *z, angle = row
            assert len(z) == int(key == "seat")
            p = figure(x, y, np.deg2rad(angle), *z)
            errors.extend([abs(pt[2] - ground(*pt[:2])) for pt in p[[5, 9]]])
    assert max(errors, default=0) <= 0.01 and c.get("seat", []) == seats(a)
    assert len(c["views"]) == 1
    for v in c["views"]:
        eye, at = map(np.asarray, [v["eye"], v["look"]])
        assert max(eye[1], at[1]) < 1.811 - 0.132 and min(eye[2], at[2]) > 0, "wall or floor"
        ray = at - eye
        assert np.linalg.norm(ray) > 0.1 and np.linalg.norm(np.cross(ray, Z)) > 0.1
        assert np.allclose(np.r_[eye, at, 36 / v["lens"]], camera(a, 0)[:7])
    return [a.action, len(errors) // 2, max(errors, default=0), len(c["views"])]


if __name__ == "__main__":
    from deliver import table

    rows = []
    for key in SCENES:
        path = ROOT / ("meal-" + key + ".part.json")
        if "--write" in sys.argv:
            path.write_text(
                json.dumps(card(Plan(key)), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        rows.append(validate(json.loads(path.read_text(encoding="utf-8"))))
    table(ROOT / "results/cards.csv", "action seats worst_foot_error_m views", rows)
    print(rows)
