"""Recreate the measurements. Each job validates the entire sampled surface."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
from motion import ACTIONS, Take, Profile, table, export
from samples import BLIND


def trials():
    for n in (20, 7, 3):
        for name in ACTIONS:
            yield name, n, None, None
    for name, age, shape in BLIND:
        yield name, 3, age, shape
    for name, n in (
        ("wait", 8),
        ("talk", 10),
        ("write", 14),
        ("jar", 5),
        ("lead", 4),
        ("lift", 4),
        ("knead", 4),
        ("wrap", 4),
        ("assist", 4),
        ("cane", 4),
    ):
        yield name, n, None, None


def job(args):
    name, seconds, age, shape = args
    profile = Profile(age, shape) if age is not None else None
    take = Take(
        name,
        seconds,
        profile,
        speed=1.2 if name == "walk" and profile is None else None,
    )
    rows, failed = export(take, diagnostic=True)
    if failed:
        raise RuntimeError(f"{args} {len(failed)} frames or limits. First {failed[0]}")
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--jobs", type=int, default=1)
    args = p.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    rows = []
    with ProcessPoolExecutor(max_workers=args.jobs) as workers:
        for run in workers.map(job, trials()):
            print(run[0]["action"], run[0]["frames"], flush=True)
            rows.extend(run)
    table(rows, args.out)


if __name__ == "__main__":
    main()
