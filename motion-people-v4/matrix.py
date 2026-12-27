"""Independent cases; write one row per actor. Run from this directory."""

from pathlib import Path
from multiprocessing import Pool
import argparse
from partners import Take, Profile
from motion import export, table

PROFILES = {
    "6": Profile(6),
    "12": Profile(12),
    "man": Profile(25, "man", 1.70),
    "woman": Profile(28, "woman"),
    "80": Profile(80),
}
SINGLE = "walk run gate jar jar_rest knead wrap sit rise wait0 wait1 wait2 wait3 wait4 wait5".split()
DOUBLE = "lead assist shoulder hug lift".split()


def take_case(action, role, seconds):
    p = PROFILES[role]
    if action.startswith("wait"):
        return Take("wait", seconds, p, wait=int(action[-1]))
    if action == "lead":
        return Take(
            "lead",
            seconds,
            PROFILES["woman"] if p.age < 18 else p,
            p if p.age < 18 else Profile(6),
            stoop=float(role == "80"),
        )
    if action == "lift":
        return Take(
            "lift",
            seconds,
            PROFILES["woman"] if p.age < 18 else p,
            p if p.age < 18 else Profile(6),
        )
    if action == "assist":
        return Take("assist", seconds, p, Profile(80))
    if action in ("up", "down", "ascent", "descent", "bend"):
        slope = {"up": 10, "down": -10}.get(action, 0)
        stair = {"ascent": 0.18, "descent": -0.18}.get(action, 0)
        path = [(0.0, 0.0), (0.0, 1.36 if stair else 2.0)]
        if action == "bend":
            path = [(0.0, 0.0), (0.0, 1.0), (0.5, 1.5), (1.2, 1.5)]
        return Take("walk", seconds, p, path=path, slope=slope, stair=stair)
    if action.startswith("v"):
        return Take("walk", seconds, p, speed=float(action[1:]))
    return Take(action, seconds, p)


def run(case):
    act, role, seconds = case
    take = take_case(act, role, seconds)
    r, bad = export(take, diagnostic=True)
    for x in r:
        x.update(case=act, profile=role, seconds=seconds, issues=len(bad))
    if bad:
        print(
            *case,
            len(bad),
            str(bad[:1])[:200],
            str({x.get("criterion") for x in bad}),
            flush=True
        )
    return r


def cases():
    for t in [3, 7, 16]:
        for action in SINGLE + DOUBLE:
            for name in PROFILES:
                if action in ("assist", "shoulder", "hug") and name not in (
                    "man",
                    "woman",
                ):
                    continue
                if action == "lift" and name in ("12", "80"):
                    continue
                yield action, name, t
        if t == 3:
            for action in ("bend", "up", "down", "ascent", "descent"):
                for name in PROFILES:
                    yield action, name, t
        for name in ("6", "man", "80"):
            for speed in ("v0.3", "v0.5", "v1.4"):
                yield speed, name, t


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("output", type=Path)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--select", nargs="+")
    args = ap.parse_args()
    data = []
    with Pool(args.jobs) as pool:
        for r in pool.imap(
            run, (c for c in cases() if not args.select or c[0] in args.select)
        ):
            data.extend(r)
    table(data, args.output)
    if any(x["issues"] for x in data):
        raise SystemExit(1)
