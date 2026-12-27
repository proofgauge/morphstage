"""Audit actual triangles, including normally hidden parts of the mannequin."""

from costume import *
from check import Surface
from collections import Counter


class Cut:
    def __init__(self, suit):
        self.suit = suit
        self.parts = sorted(
            list(suit.items()), key=lambda m: not m[0].startswith("form-")
        )
        self.body = sum(k.startswith("form-") for k, *_ in self.parts)
        self.offsets = np.cumsum([0] + [len(v) for _, _, v, *_ in self.parts])
        self.names = np.repeat([k for k, *_ in self.parts], np.diff(self.offsets))
        self.base = np.concatenate([v[:, :3] for _, _, v, *_ in self.parts])
        self.bounds = []
        self.labels = []
        for lo, hi in [(0, self.body), (self.body, len(self.parts))]:
            self.bounds.append(
                Surface(
                    np.concatenate(
                        [
                            f + off - self.offsets[lo]
                            for off, (_, _, v, f, _) in zip(
                                self.offsets[lo:hi], self.parts[lo:hi]
                            )
                        ]
                    )
                )
            )
            self.labels.append(
                np.repeat(
                    [k for k, *_ in self.parts[lo:hi]],
                    [len(f) for _, _, _, f, _ in self.parts[lo:hi]],
                )
            )

    def check(self, p, verbose=False):
        a, b = self.bounds
        i = self.offsets[self.body]
        hits, ids = a.update(p[:i]).hits(b.update(p[i:]), 50000 if verbose else 0)
        if verbose and hits:
            labels = Counter(
                zip(
                    self.labels[0][ids[:, 0]].tolist(),
                    self.labels[1][ids[:, 1]].tolist(),
                )
            )
            print(hits, labels)
        return hits


if __name__ == "__main__":
    for k in sys.argv[1:] or roles:
        for y in years:
            cut = Cut(Suit(k, y).create())
            print(k, y, end=" ", flush=True)
            print(cut.check(cut.base, True))
