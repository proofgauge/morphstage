"""Export and read back the six action entries, checking their physical locations."""

import ast
import json
from acting import *
from audit import save


def card(k):
    a = make(k)
    name = "dialog-" + k
    label = JP[KINDS.index(k)]
    d = dict(
        name=name,
        kind="act",
        ja=label + "人と聞き手",
        words=[k, label, "会話", "speaker", "listener", "話す", "聞く"],
        module="acting.py",
        call=f"make({k!r})",
        hours=["day"],
        ground="ground(x,y) -> z",
        views=[],
        never=["音声認識", "実在の人物をまねる用途"],
        light=dict(sun=(np.array([0.39, -0.89, 1.06]) / np.linalg.norm([0.39, -0.89, 1.06])).tolist()),
    )
    d["from"] = "Code synthesis, MIT. See SOURCES.md."
    for i, mode in enumerate(a.modes):
        e = [float(a.cast[i, 0]), float(a.cast[i, 1])]
        if mode != 1:
            e.append(float(a.cast[i, 38]))
        e.append(float(np.rad2deg(a.cast[i, 2])))
        d.setdefault("stand" if mode == 1 else "seat", []).append(e)
    for full in (False, True):
        x = list(map(float, a.camera(full)))
        d["views"].append(
            dict(
                eye=x[:3],
                look=x[3:6],
                lens=36 / x[6],
                hour="day",
                says=label + ("全身と足元" if full else "手と表情"),
            )
        )
    return d


def check(path):
    c = json.loads(path.read_text())
    node = ast.parse(c["call"], mode="eval").body
    assert c["kind"] == "act" and c["module"] == "acting.py" and node.func.id == "make"
    a = make(ast.literal_eval(node.args[0]))
    # Recompute the same action at both contact origins with a nominal 1.70 m body.
    cast = a.cast.copy()
    cast[:, 3] = 1.70
    spots = c.get("stand", []) + c.get("seat", [])
    assert len(spots) == 2
    for i, spot in enumerate(spots):
        assert np.allclose(spot[:2], cast[i, :2]) and abs(spot[-1] - np.rad2deg(cast[i, 2])) < 0.0001
        cast[i, :3] = [*spot[:2], np.deg2rad(spot[-1])]
        if len(spot) == 4:
            assert cast[i, 38] == spot[2]
            cast[i, 38] = spot[2]
    p = np.zeros_like(a.points)
    a.lib.gather(ptr(cast), ptr(a.state), ptr(a.fold), ptr(a.modes), ptr(p), len(a.t))
    gap = max(abs(float(z) - ground(x, y)) for x, y, z in p[:, :, 14:16].reshape(-1, 3))
    assert gap <= 0.01
    # Test the full segment to the subject against the front edge of the rear wall and every column.
    for j, view in enumerate(c["views"]):
        eye = np.array(view["eye"])
        target = np.array(view["look"])
        seg = np.linspace(eye, target, 500)
        assert max(seg[:, 1]) < 2.01 - 0.008 - 0.211
        assert min(seg[:, 2]) > 0
        for x in [-3.2, -2.08, 1.8, 3.0]:
            assert (np.linalg.norm(seg[:, :2] - [x, 1.62], axis=1) > 0.38).all()
        assert np.allclose(a.camera(j), [*eye, *target, 36 / view["lens"], 0])
        forward = target - eye
        forward /= np.linalg.norm(forward)
        side = np.cross(forward, [0, 0, 1])
        side /= np.linalg.norm(side)
        up = np.cross(side, forward)
        xyz = a.points[:, :, [2, 3, 10, 11, 12, 13, 17]] - eye
        uv = (xyz @ np.stack([side, up]).T) / ((xyz @ forward)[..., None]) * view["lens"] / 36
        assert np.all((xyz @ forward) > 0)
        assert np.max(np.abs(uv[..., 0])) <= 0.5 and np.max(np.abs(uv[..., 1])) < 0.28125
    # Confirm the listener's intake before switching turns, including the first spoken reply.
    t, who = a.turns[1]
    peak = float(a.t[np.argmax(np.where((a.t > t - 0.48) & (a.t < t + 0.21), a.state[:, who, 5], -1))])
    assert t - 0.37 < peak < t
    return [c["name"], len(spots), gap * 1000, len(c["views"]), t, peak]


if __name__ == "__main__":
    rows = []
    for k in KINDS:
        c = card(k)
        path = ROOT / (c["name"] + ".part.json")
        path.write_text(json.dumps(c, indent=2, ensure_ascii=False) + "\n")
        rows.append(check(path))
    save("cards", "action bodies gap_mm views turn_s inhale_peak_s", rows)
