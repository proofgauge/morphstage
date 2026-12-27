"""Triangle by triangle comparison of all body parts with the garment."""

import numpy as np
from mesh import collect, parts
from check import Surface
from assemble import build
from collections import Counter


class Audit:
    def __init__(self):
        self.cached = {}

    def group(self, key, items, verbose):
        pos = np.concatenate([t[0] for _, t in items])
        offsets = np.cumsum([0] + [len(t[0]) for _, t in items], dtype=np.int32)
        f = np.concatenate([t[4] + offset for offset, (_, t) in zip(offsets, items)])
        labels = (
            np.repeat([name for name, _ in items], [len(t[4]) for _, t in items])
            if verbose
            else None
        )
        if key not in self.cached or not np.array_equal(self.cached[key].faces, f):
            self.cached[key] = Surface(f)
        return self.cached[key].update(pos), labels

    def contact(self, verbose=False):
        actor, wardrobe = [], []
        for part, group in parts.items():
            dest = actor if part.startswith("Body.") else wardrobe
            dest.extend((part, t) for data in group.values() for t in data)
        a, al = self.group(0, actor, verbose)
        b, bl = self.group(1, wardrobe, verbose)
        hits, ids = a.hits(b, 4000 if verbose else 0)
        if verbose and hits:
            pair = list(zip(al[ids[:, 0]].tolist(), bl[ids[:, 1]].tolist()))
            stats = Counter(pair)
            print(stats)
            for label, n in stats.items():
                tri = b.v[b.faces[ids[[key == label for key in pair], 1]]]
                print(
                    *label,
                    n,
                    np.round(tri.min((0, 1)), 3),
                    np.round(tri.max((0, 1)), 3),
                )
        return hits


if __name__ == "__main__":
    import sys

    for v in sys.argv[1:]:
        name, act, f, shape = (
            (v + " stand 0 mid").split()[:4] if " " not in v else v.split()
        )
        m = build(name, act, int(f), 1.7 if shape == "mid" else float(shape))
        print(v, Audit().contact(True), flush=True)
