from assembly import *
import ast, csv, importlib

JP = ["地面に座る", "立って聞く", "石段に座る", "広間の席", "戸口からのぞく"]
WORDS = [
    "地面 座る あぐら ground seated",
    "立つ 子ども 抱く 歩き出す standing child",
    "石段 階段 大勢 steps terrace",
    "広間 椅子 会議 hall chairs",
    "入口 戸口 のぞく doorway gate",
]


def gaze(scene):
    e, l, f, o = camera(scene.key, scene.n)
    return dict(
        eye=e, look=l, hour="day", says=JP[scene.kind], **({"ortho_width_m": f} if o else {"lens": 36 / f})
    )


def surfaces(g, i, v):
    a = np.zeros((g.n, 6), "f")
    span = v["ortho_width_m"] if "ortho_width_m" in v else 36 / v["lens"]
    lens = np.array([*v["eye"], *v["look"], span, "ortho_width_m" in v], "f")
    box = np.empty((2, 3), "f")
    depth = np.empty(9, "f")
    g.lib.support(
        g.n, g.kind, ptr(g.data), ptr(g.keys[i]), ptr(g.table), ptr(lens), ptr(a), ptr(box), ptr(depth)
    )
    return a, box, depth


def card(k, n):
    g = make(k, n)
    v = gaze(g)
    _, box, _ = surfaces(g, 0, v)
    points = []
    seated = g.kind in [0, 2, 3]
    for a in g.data.astype(float):
        if a[34] == 10:
            continue
        direction = (90 - np.rad2deg(a[2])) % 360.0
        points.append([*a[:2], a[38] + a[39], direction] if seated else [*a[:2], direction])
    sun = np.array([0.81, -1.18, 1.81] if g.kind == 3 else [-0.74, -0.79, 1.41])
    return {
        "name": k + str(n),
        "kind": "act",
        "ja": f"{JP[g.kind]}聞き手{n}人",
        "words": WORDS[g.kind].split() + ["聞く", "群衆", "listening", "crowd"],
        "module": "assembly.py",
        "call": f"make('{k}',{n},137,'sequence')",
        "world": "bible",
        "hours": ["day"],
        "size_m": np.ptp(box, axis=0).tolist(),
        "ground": f"ground('{k}',x,y) -> z",
        ("seat" if seated else "stand"): points,
        "views": [v],
        "light": {"sun": (sun / np.linalg.norm(sun)).tolist()},
        "never": ["個人の同定", "列間の歩行経路", "特定の式の復元"],
        "from": "Code-generated meshes and motion. See SOURCES.md and LICENSE.",
    }


def check(path):
    card = json.loads(path.read_text())
    assert card["module"] == "assembly.py"
    module = importlib.import_module(Path(card["module"]).stem)
    call = ast.parse(card["call"], mode="eval").body
    assert call.func.id == "make" and not call.keywords
    g = getattr(module, call.func.id)(*[ast.literal_eval(x) for x in call.args])
    mark = card.get("stand", card.get("seat"))
    assert len(mark) == sum(a[34] != 10 for a in g.data)
    assert card["ground"] == f"ground('{g.key}',x,y) -> z"
    worst = 0.0
    for v in card["views"]:
        assert v == gaze(g)
        a, box, depth = surfaces(g, 0, v)
        assert np.allclose(np.ptp(box, axis=0), card["size_m"])
        assert abs(a).max() <= 0.01, (path, a.min(0), a.max(0))
        # A foreground wall would be closer than the camera to the first row.
        distance = np.linalg.norm(np.array(v["look"]) - v["eye"])
        nearest = np.min(np.linalg.norm(g.data[:, :2] - np.array(v["eye"])[:2], axis=1))
        assert depth.min() >= nearest - 0.7, (g.key, depth.min(), nearest)
        g.frame(0, 640, 1)
        assert (g.visible[:, 1] > 0).all(), (path, g.visible.min(axis=0))
        worst = max(worst, abs(a).max())
    g.data[:, 3] = 1.7
    for i, m in enumerate(mark):
        x, y, b = m[0], m[1], m[-1]
        z = module.ground(g.key, x, y)
        assert abs(z - g.data[i, 39]) < 1.0e-5
        g.data[i, :3] = x, y, np.deg2rad(90 - b)
        g.data[i, 39] = z
        if "seat" in card:
            assert abs(m[2] - z - g.data[i, 38]) < 1.0e-5
            g.data[i, 38] = m[2] - z
    a, _, _ = surfaces(g, 0, gaze(g))
    assert abs(a).max() <= 0.01, (path, a.min(0), a.max(0))
    worst = max(worst, abs(a).max())
    return [
        path.stem,
        len(mark),
        round(float(worst) * 1000, 6),
        int(g.visible[:, 1].min()),
        round(float(depth.min()), 4),
    ]


if __name__ == "__main__":
    rows = []
    for k, n in CASES:
        p = ROOT / f"{k}{n}.part.json"
        if "--make" in sys.argv:
            p.write_text(json.dumps(card(k, n), indent=2, ensure_ascii=False) + "\n")
        rows.append(check(p))
        print(rows[-1], flush=True)
    with open(ROOT / "placements.csv", "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(
            [["name", "marks", "gap_mm", "least_head_samples", "wall_depth_m"], *rows]
        )
