"""Act manifests use sampled poses. The stage is open and has no walls."""

import ast
import json
import sys
from pathlib import Path
import numpy as np
from field import walking, pasture, pose_view
from render import Engine

WORDS = {
    "sheep": ["歩く羊", "羊", "羊毛", "sheep", "wool"],
    "donkey": ["空荷のロバ", "ロバ", "ろば", "donkey"],
    "pack": ["荷を運ぶロバ", "荷駄", "袋", "pack donkey"],
    "pasture": ["羊の群れ", "羊飼いの群れ", "放牧", "草を食べる", "flock", "graze"],
}


def call(card):
    tree = ast.parse(card["call"], mode="eval").body
    assert card["module"] == "field.py"
    assert (
        isinstance(tree, ast.Call)
        and isinstance(tree.func, ast.Name)
        and not tree.keywords
    )
    return {"walking": walking, "pasture": pasture}[tree.func.id](
        *[ast.literal_eval(it) for it in tree.args]
    )


def make(label):
    words = WORDS[label]
    spec = dict(
        name="gait-" + label,
        kind="act",
        ja=words[0],
        words=words,
        module="field.py",
        world="bible",
        call="pasture(0.0)" if label == "pasture" else f"walking('{label}', 0.0)",
        hours=["day", "dusk", "night"],
        never=["走歩", "不整地への直接配置", "実測の歩行記録としての使用"],
    )
    v, _ = call(spec)
    spec["size_m"] = np.ptp(v[:, :3], axis=0).astype(float).tolist()
    eye, look, span, _ = pose_view(label, 0)
    spec["views"] = [
        dict(
            eye=eye.tolist(),
            look=look.tolist(),
            lens=36 * np.linalg.norm(look - eye) / span,
            hour="day",
            says=words[0],
        )
    ]
    sun = np.array([0.65, -0.46, 1.0])
    spec["light"] = {"sun": (sun / np.linalg.norm(sun)).tolist(), "lamps": []}
    spec["from"] = (
        "Numerical geometry from the third revision with new skin and motion. See LICENSE and SOURCES.md."
    )
    return spec


def check(path):
    c = json.loads(path.read_text())
    assert path.name == c["name"] + ".part.json"
    v, f = call(c)
    assert np.allclose(np.ptp(v[:, :3], axis=0), c["size_m"], atol=1.0e-5)
    assert abs(v[:, 2].min()) <= 0.01
    assert "stand" not in c and "seat" not in c
    # No environment meshes in these calls. Require occupied, visible pixels.
    for q in c["views"]:
        eye, at = np.array(q["eye"]), np.array(q["look"])
        span = np.linalg.norm(eye - at) * 36 / q["lens"]
        assert eye[2] > 0 and at[2] > 0
        mask = Engine().draw(
            v, f, eye, at, span, 0.65, w=384, h=216, samples=1, quality=0, mask=1
        )
        inside = np.array(mask)[:, :, 0] < 128
        assert inside[36:180, 52:332].sum() > 1000
        assert not inside[[0, -1]].any() and not inside[:, [0, -1]].any()


if __name__ == "__main__":
    for label in WORDS:
        path = Path("gait-" + label + ".part.json")
        if "--write" in sys.argv:
            path.write_text(
                json.dumps(make(label), indent=2, ensure_ascii=False) + "\n"
            )
        check(path)
        print(path, flush=True)
