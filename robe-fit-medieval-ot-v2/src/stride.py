"""Check intervening samples of the full walk, independently of the size table."""

from multiprocessing import Pool

from assemble import build, styles
from fit import Audit
from grading import POSES, SHAPES, store


def interval(args):
    k, s = args
    audit = Audit()
    row = []
    for f in range(30):
        if ("walk", f) in POSES:
            continue
        build(k, "walk", f, s, height=1.7149)
        n = audit.contact()
        row.append([k, s, f, n])
        if n:
            print(k, s, f, n, flush=True)
            audit.contact(True)
    return row


if __name__ == "__main__":
    with Pool(3) as pp:
        rows = [
            r
            for batch in pp.imap(interval, [(k, s) for k in styles for s in SHAPES])
            for r in batch
        ]
    store("stride.csv", "name shape frame hits", rows)
    print(len(rows), sum(r[-1] for r in rows))
    assert all(r[-1] == 0 for r in rows)
