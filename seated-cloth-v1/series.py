"""Build tracks from the same vertex indices at all sample instants."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from dress import outfit
from pose import PROFILES, model

SEQUENCES = [
    ("seventh", "chair", "man", "regular", "sit"),
    ("first", "chair", "elder", "lean", "rise"),
    ("jacket", "chair", "man", "broad", "hands"),
    ("skirt", "low", "woman", "regular", "lean"),
    ("first", "lunge", "man", "regular", "lean"),
    ("seventh", "kneel", "elder", "lean", "lean"),
]
N = 48
CLOTH = {"cloth", "mantle", "trousers"}


def sample(arg):
    c, i, folder = arg
    items, _m = outfit(*SEQUENCES[c], t=i / (N - 1))
    cloth = [it for it in items if it.group in CLOTH]
    file = Path(folder) / f"{c}-{i:02d}.npz"
    arrays = {it.group: it.p.astype("f") for it in cloth}
    arrays.update(body=items[0].p.astype("f"))
    np.savez(file, **arrays)


def build(folder, seq):
    Path(folder).mkdir(exist_ok=True, parents=True)
    for p in PROFILES:
        model(p)
    with ProcessPoolExecutor(4) as ex:
        for j in ex.map(sample, ((c, i, folder) for c in seq for i in range(N))):
            pass


if __name__ == "__main__":
    build(sys.argv[1], list(map(int, sys.argv[2:])) or range(6))
