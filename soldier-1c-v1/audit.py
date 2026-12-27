from armour import helmet
from arms import weapons
from check import Surface
from dress import clothes, drape, sandals
from forge import Kit
from parade import CAST, MOVES, model, np, pose


def scene(m):
    g = Kit()
    v, _ = clothes(g, m)
    sandals(g, m)
    drape(g, m, v)
    helmet(g, m)
    weapons(g, m, v)
    return g.merge()


# These seams are sewn edge to edge with exactly shared positions.
SEWN = {"Wool tunic", "Hamata", "Belt", "Bound collar"}


def join(parts):
    q = []
    n = 0
    for p in parts:
        q.append(p.f + n)
        n += len(p.p)
    vs = np.concatenate([p.p for p in parts])
    v, inv = np.unique(vs, return_inverse=True, axis=0)
    return v, inv.reshape(-1)[np.concatenate(q)]


class Checks:
    def __init__(self):
        self.trees = {}

    def get(self, name, v, q):
        a = self.trees.get(name)
        if a is None or not np.array_equal(a.faces, q):
            a = self.trees[name] = Surface(q)
        return a.update(v)

    def step(self, items, verbose=False):
        a = []
        for item in items:
            a.append((item.name, item.group, self.get(item.name, item.p, item.f)))
        seen = {}

        def test(n1, t, n2, o):
            k, pairs = t.hits(o, 2000 if verbose else 0)
            if k:
                seen[n1 + "/" + n2] = k
                if verbose:
                    xyz = t.v[t.faces[pairs[:, 0]]]
                    print(n1, n2, k, xyz.min((0, 1)).round(3), xyz.max((0, 1)).round(3))

        for i, (name, kind, m) in enumerate(a):
            if kind == "set":
                continue
            for key, other, b in a[:i]:
                if other == "set" or (kind == other and kind != "skin"):
                    continue
                if name in SEWN and key in SEWN:
                    continue
                test(name, m, key, b)
        v, q = join([p for p in items if p.name in SEWN])
        seam = Surface(q).update(v)
        test("Cut", seam, "Cut", seam)
        return seen


if __name__ == "__main__":
    import sys

    for k in range(6):
        a = Checks()
        for f in [0, 36, 71]:
            if len(sys.argv) > 1 and k != int(sys.argv[1]):
                continue
            m = pose(model(CAST[k]), MOVES[k], f)
            items = scene(m)
            print(MOVES[k], f, a.step(items, len(sys.argv) > 1), flush=True)
