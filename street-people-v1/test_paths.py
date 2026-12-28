"""Alternate centre line, malformed inputs and a deliberate intersection."""

import numpy as np
from street import ROOT, make, MODES, Road, period
from audit import audit, write


def rejected(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("missing validation")


def main():
    rejected(lambda: period(24, False))
    rejected(lambda: period(-1, False))
    rejected(lambda: Road({"line": [[0, 0, 0, 8], [0, 60, 0, 3]]}))
    rejected(lambda: Road({"line": [[0, 10, 0, 7], [0, 10, 0, 6], [0, 68, 0, 7]]}))
    assert [period(t, False) for t in (7, 12, 18)] == list(MODES[:3])
    assert period(11, True) == "feast"
    rows = []
    for t in (7, 12, 18):
        g = make(t, ROOT / "branch-road.json", far_stride=1 if t == 7 else 8)
        assert g.mode == period(t, False)
        rows.extend(audit(g)[0])
        print(t, g.n, flush=True)
    # Two identical roots, one displaced beyond a side wall and one planted shoe moved by 4 mm.
    # Work on copies of only the first few frames. A failure to see any fault fails the test.
    sample = make(7, count=32)
    sample.t = sample.t[:12]
    sample.keys = sample.keys[:12].copy()
    sample.support = sample.support[:12].copy()
    sample.keys[0, 1] = sample.keys[0, 0]
    sample.keys[1, 2, 0] = 100
    actor, foot = np.argwhere(sample.support[2] & sample.support[3])[0]
    sample.keys[3, actor, 6 + foot * 5] += 0.004
    from audit import planted_errors

    a, b = sample.inspect()
    assert b[0, 1, 0] and a[1, 2, 6] < 0 and planted_errors(sample, a)[0][3, actor, foot] > 3
    write(
        ROOT / "results/other_road.csv",
        "mode n second frames pairs within10m unresolved wall_hits wall_clear_m supports slip_mm contact_mm duplicates passing slowing waiting deviation_mm",
        rows,
    )
    print("three faults found")


if __name__ == "__main__":
    main()
