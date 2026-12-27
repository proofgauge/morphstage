"""Measure each digit over the complete hold, give and receive trajectories."""

import argparse
from pathlib import Path
import numpy as np

from grips import ROUND, surface
from rig import Body
from score import EXCHANGE, PROPS, Score
from verify import save


def measure():
    for height in (1.55, 1.70, 1.90):
        for age in (25, 75):
            w = Body(height, age)
            for prop in PROPS:
                for action in EXCHANGE:
                    score = Score(w, [(action, 2.5)], prop=prop)
                    sides = [-1] if prop in ROUND else [-1, 1]
                    samples = []
                    for f in score:
                        distances = []
                        for s in sides:
                            ix, _ = w.pads[s]
                            q = (f.body[ix] - f.object_pos) @ f.object_rot / w.scale
                            d = surface(q, prop)[0]
                            distances.append([d[mask].min() for mask in w.tips[s]])
                        samples.append(distances)
                    values = np.array(samples) * (1000 * w.scale)
                    for i, side in enumerate(sides):
                        yield dict(
                            height=height,
                            age=age,
                            action=action,
                            prop=prop,
                            frames=score.frames,
                            side=side,
                            min_mm=float(values[:, i].min()),
                            **{
                                f"digit_{j + 1}_max_mm": float(col.max())
                                for j, col in enumerate(values[:, i].T)
                            },
                        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    rows = list(measure())
    save(args.dest, rows)
    lower = min(r["min_mm"] for r in rows)
    upper = max(v for r in rows for k, v in r.items() if k.startswith("digit"))
    print(len(rows), "hand trajectories, min/max mm", lower, upper)
    if lower < 0 or upper > 1.5:
        raise SystemExit(1)
