import ast
import json
import sys
from pathlib import Path

import numpy as np

from export import ACTIONS, scene
from props import furnished


def card(name):
    ja, prop = ACTIONS[name]
    return dict(
        name=name,
        kind="act",
        ja=ja,
        words=[name, ja, prop, "手", "動き"],
        module="export.py",
        call=f'scene(key="{name}", profile="man", seconds=5.0, desk=0.766, seat=0.441, bones=None)',
        never=[
            "人の立ち位置や椅子の供給には使わない",
            "他の骨格で検査せず接触を保証しない",
        ],
        **{
            "from": "MIT motion and primitives, GNM Body 4.0 joint specification Apache-2.0, see NOTICE.md."
        },
    )


def measure(spec):
    call = ast.parse(spec["call"], mode="eval").body
    assert call.func.id == "scene" and spec["module"] == "export.py" and not call.args
    a = scene(**{k.arg: ast.literal_eval(k.value) for k in call.keywords})
    assert np.isfinite(a.p).all()
    g = furnished(a)
    low = np.full(3, np.inf)
    high = -low
    for key in g.g:
        if key in g.dynamic:
            v = g.dynamic[key].reshape(-1, 3)
        else:
            v, _, _, _ = g.merged(key)
            p, w = g.transform[key]
            if key in g.stretch:
                v = v[None] * g.stretch[key][:, None, :]
            v = (p[:, None, :] + v @ w.transpose(0, 2, 1)).reshape(-1, 3)
        low = np.minimum(low, v.min(0))
        high = np.maximum(high, v.max(0))
    return ((high - low) * a.m.scale)[[0, 2, 1]].tolist()


def verify(write=False):
    for key in ACTIONS:
        path = Path(key + ".part.json")
        spec = card(key)
        if write:
            data = dict(spec, size_m=measure(spec))
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        actual = json.loads(path.read_text())
        assert not any(k in actual for k in ("stand", "seat", "views", "ground"))
        size = actual.pop("size_m")
        assert spec == actual
        np.testing.assert_allclose(measure(actual), size, atol=1.0e-6, rtol=0)
        print(key, "ok", flush=True)
    assert len(list(Path().glob("*.part.json"))) == len(ACTIONS)


if __name__ == "__main__":
    verify("--write" in sys.argv)
