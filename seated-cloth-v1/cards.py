"""Motion cards. The public callable returns cloth only. +Y is up."""

import ast
import json
import sys
from pathlib import Path

import numpy as np

from dress import contacts, outfit
from pose import POSES
from series import CLOTH

NAMES = {
    "first": ("長衣と肩掛け", "bible"),
    "seventh": ("長衣", "7c"),
    "jacket": ("上着とズボン", "modern"),
    "skirt": ("スカート", "modern"),
}
POSITIONS = dict(
    zip(
        POSES,
        [
            "椅子に腰掛ける",
            "腰掛け台に座る",
            "床に座る",
            "ひざまずく",
            "片膝をつく",
            "横になって食べる",
        ],
        strict=True,
    )
)


def garment(
    style="seventh", place="chair", profile="man", fit="regular", motion="rest", t=0.0
):
    parts, _ = outfit(style, place, profile, fit, motion, t)
    if any(n or s for _, n, s in contacts(parts)):
        raise ValueError("contact, use a fitted track")
    return [p for p in parts if p.group in CLOTH]


def bounds(card):
    op = ast.parse(card["call"], mode="eval").body
    assert op.func.id == "garment" and not op.args and card["module"] == "cards.py"
    mesh = garment(**{kw.arg: ast.literal_eval(kw.value) for kw in op.keywords})
    for p in mesh:
        assert p.f.max() < len(p.p) and np.isfinite(p.p).all()
    return np.ptp(np.vstack([i.p for i in mesh]), axis=0)[[0, 2, 1]].tolist()


def spec():
    for style, (ja, world) in NAMES.items():
        for key, action in POSITIONS.items():
            yield dict(
                name=style + "-" + key,
                kind="act",
                ja=action + "・" + ja,
                words=[style, ja, key, action, "服", "cloth"],
                module="cards.py",
                call=f'garment(style="{style}", place="{key}", profile="man", fit="regular", motion="rest", t=0.0)',
                world=world,
                never=[
                    "衣服を人の足場や座面に使わない",
                    "体格や姿勢を変えて未検査のまま使わない",
                ],
                **{
                    "from": "Procedural garment and motion, MIT. Fitted on the common GNM body. See NOTICE.md."
                },
            )


def verify(write=False):
    for ref in spec():
        dest = Path(ref["name"] + ".part.json")
        if write:
            data = dict(ref, size_m=bounds(ref))
            dest.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        real = json.loads(dest.read_text())
        assert not any(k in real for k in ("ground", "seat", "views", "stand"))
        np.testing.assert_allclose(real["size_m"], bounds(real), atol=1e-6, rtol=0)
        real.pop("size_m")
        assert ref == real
    assert len(list(Path().glob("*.part.json"))) == 24
    print("24 motion cards ok")


if __name__ == "__main__":
    verify("--write" in sys.argv)
