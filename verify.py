"""Test every sample of each recipe, including action boundaries."""

import argparse
import csv
from functools import lru_cache
import multiprocessing as mp
from pathlib import Path
from audit import Audit, problems, summary
from cases import cases
from score import Score
from rig import Body


@lru_cache(4)
def setup(height, age):
    body = Body(height, age, 68, 4)
    return body, Audit(body)


def check(job):
    height, age, key, plan, kw, out = job
    actor, audit = setup(height, age)
    score = Score(actor, plan, **kw)
    rows = audit.check(score, score)
    failures = list(problems(rows))
    name = f"{height:.2f}-{age}-{key}"
    if out:
        save(out / (name + ".csv"), rows)
    if failures:
        print(name, len(failures), failures[0], flush=True)
    return dict(
        clip=key,
        height=height,
        age=age,
        weight=68,
        seed=4,
        **summary(rows),
        failures=len(failures),
    )


def save(dest, rows):
    with dest.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()}
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--detail", type=Path)
    p.add_argument("--only", nargs="+", choices=[k for k, *_ in cases()])
    a = p.parse_args()
    if a.detail:
        a.detail.mkdir(exist_ok=True, parents=True)
    jobs = [
        (h, age, *c, a.detail)
        for h in (1.55, 1.70, 1.90)
        for age in (25, 75)
        for c in cases()
        if not a.only or c[0] in a.only
    ]
    with mp.Pool(a.jobs) as pool:
        results = list(pool.imap(check, jobs))
    save(a.dest, results)
    print(len(results), "clips", sum(r["frames"] for r in results), "frames")
    if any(r["failures"] for r in results):
        raise SystemExit(1)
