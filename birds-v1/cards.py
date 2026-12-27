"""Machine-readable motion cards, generated only from runnable sample poses."""

import ast
import json
import sys
from pathlib import Path

import numpy as np

from birds import BIRDS, bird
from scenes import flock

ACTIONS = {
    "hover": "空中停止",
    "launch": "飛び立つ",
    "land": "着地",
    "spiral": "旋回降下",
    "thermal": "上昇旋回",
    "cruise": "水平飛行",
}


def spec():
    for kind, b in BIRDS.items():
        actions = (
            ["hover", "spiral", "land", "launch"]
            if kind == "dove"
            else ["thermal" if kind == "eagle" else "cruise"]
        )
        for action in actions:
            label = kind + "-" + action
            yield (
                label,
                b.ja + "の" + ACTIONS[action],
                [kind, b.ja, action, ACTIONS[action], "鳥", "bird"],
                "birds.py",
                f'bird(kind="{kind}", seconds=0.0, action="{action}")',
            )
    for kind in ["swallow", "sparrow", "distant"]:
        distant = kind == "distant"
        ja = BIRDS[kind].ja if not distant else "遠い鳥"
        k = kind if not distant else "swallow"
        yield (
            kind + "-flock",
            ja + "の群れ",
            [kind, ja, "群れ", "flock", "鳥", "birds"],
            "scenes.py",
            f'flock(kind="{k}", seconds=0.0, count=50, seed=863, distant={distant})',
        )


def evaluate(doc):
    call = ast.parse(doc["call"], mode="eval").body
    funcs = {("birds.py", "bird"): bird, ("scenes.py", "flock"): flock}
    func = funcs[(doc["module"], call.func.id)]
    assert not call.args
    v, f, *_ = func(**{k.arg: ast.literal_eval(k.value) for k in call.keywords})
    assert np.isfinite(v).all() and f.max() < len(v)
    return v[:, :3]


def generate():
    for key, ja, words, module, call in spec():
        doc = dict(
            name=key,
            kind="act",
            ja=ja,
            words=words,
            module=module,
            call=call,
            never=["人の足場として使わない", "群れ用の軽い形を接写しない"],
            **{
                "from": "Procedural geometry and motion, MIT. Numerical literature in SOURCES.md."
            },
        )
        xyz = evaluate(doc)
        doc["size_m"] = np.ptp(xyz, axis=0).tolist()
        Path(key + ".part.json").write_text(
            json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
        )


def verify():
    paths = sorted(Path().glob("*.part.json"))
    assert {p.name for p in paths} == {row[0] + ".part.json" for row in spec()}
    for path in paths:
        doc = json.loads(path.read_text())
        assert doc["kind"] == "act" and path.name == doc["name"] + ".part.json"
        xyz = evaluate(doc)
        np.testing.assert_allclose(
            doc["size_m"], np.ptp(xyz, axis=0), atol=1e-6, rtol=0
        )
        # An airborne action has no floor, seat or camera. Reject a bogus placement.
        assert not any(doc.get(k) for k in ["stand", "seat", "views", "ground"])
    print(len(paths), "motion cards checked")


if __name__ == "__main__":
    if "--write" in sys.argv:
        generate()
    verify()
