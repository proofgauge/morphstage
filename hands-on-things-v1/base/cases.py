"""Public render and test recipes. Every integer duration is in seconds."""

from score import PROPS

JOIN = [("walk", 5.5), ("stop", 3.0), ("sit", 3.5), ("write", 8.0)]


def cases():
    for name, d in [
        ("wait", 10),
        ("stand", 3),
        ("walk", 4),
        ("cane", 4),
        ("load", 4),
        ("hurry", 4),
        ("turn", 4),
    ]:
        yield name, [(name, d)], {}
    for seat in ("chair", "stone", "ground"):
        t = 4 if seat == "ground" else 3
        yield seat, [("sit", t), ("rise", t)], dict(seat=seat)
    yield "kneel", [("kneel", 4), ("pray", 3), ("bow", 3), ("getup", 4)], {}
    for name, d in [("write", 7.3), ("page", 4), ("unroll", 4)]:
        yield name, [(name, d)], {}
    for prop in PROPS:
        for name in ("hold", "give", "receive"):
            yield name + "-" + prop, [(name, 2.5)], dict(prop=prop)
    for name in ("talk", "listen", "lookback", "distance", "lookup"):
        yield name, [(name, 4)], {}
    yield "speaker", [("talk", 4), ("listen", 4)], dict(target=(0, 1.52, 1.60))
    yield "listener", [("listen", 4), ("talk", 4)], dict(target=(0, 1.59, 1.60))
    yield "joined", JOIN, {}
