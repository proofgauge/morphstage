"""Bake standing GLBs, enforce construction invariants and skin coverage."""

from pose import *
from coverage import inspect
from motion import write


def generate(name):
    a = player(name)
    p = a.frame("stand", 0)
    assert a.check(p, True) == 0
    tags = set(a.names)
    assert {"sleeve", "sole", "form-core", "form-foot", "form-head", "lining"} <= tags
    assert not {"square", "tassel", "knee"} & tags
    if name == "faculty-1600":
        assert "soft-cap" in tags
    if name.startswith("friar"):
        assert {"hood", "girdle", "strap-end"} <= tags and not {
            "cap",
            "cord",
            "rope",
        } & tags
    if name == "rope-1520":
        assert {"cord", "rope"} <= tags and "cap" not in tags
    if not name.startswith(("crown-", "clerk-")):
        assert GOLD not in [k for n, k, *_ in a.parts]
    if name == "guard-1520":
        knee = p[a.names == "half-knee"]
        assert knee[:, 1].max() < 0 and np.ptp(knee[:, 1]) < 0.084
    if name.startswith("guard-"):
        assert "scuff" in tags
    a.dressed(p).save(name)
    if "--probe" in sys.argv:
        for action in ACTIONS:
            err = inspect(a, action, 7)
            print("probe", name, action, err, flush=True)
            yield [name, action, 7, 8, sum(err.values())]


if __name__ == "__main__":
    (ROOT / "scenes").mkdir(exist_ok=True)
    rows = []
    for name in [x for x in sys.argv[1:] if not x.startswith("--")] or catalog:
        rows.extend(generate(name))
    if "--probe" in sys.argv:
        assert sum(r[-1] for r in rows) == 0
        if len(rows) == len(catalog) * len(ACTIONS):
            write(
                ROOT / "coverage.csv",
                [
                    [
                        "role",
                        "action",
                        "frame",
                        "angles",
                        "exposed_px_sum_of_part_maxima",
                    ],
                    *rows,
                ],
            )
