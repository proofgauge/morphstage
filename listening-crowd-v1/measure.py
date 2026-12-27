"""Measure the exact landmarks the shared CPU mesher supplies, in world metres."""

from cards import *
from itertools import groupby


def norm(v):
    return np.linalg.norm(v, axis=-1)


def longest(flags):
    return max((sum(1 for _ in group) for key, group in groupby(flags) if key), default=0)


def export(g, p, valid):
    base = ROOT / "points" / f"{g.key}{g.n}"
    np.savez_compressed(
        base.with_suffix(".npz"),
        xyz=p,
        valid=valid,
        keys=g.keys,
        profiles=g.data,
        seconds=np.arange(TICKS) / FPS,
    )
    meta = dict(
        scene=g.key,
        seed=g.seed,
        rate=FPS,
        units="m",
        axes=["right", "depth", "up"],
        points=LANDMARKS,
        controls=KEYS,
        profiles=FIELDS,
        events_s=dict(zip(MOODS, CUES)),
        listeners=g.roster,
    )
    base.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    with np.load(base.with_suffix(".npz"), allow_pickle=False) as data:
        assert np.array_equal(data["xyz"], p) and np.array_equal(data["valid"], valid)


def metrics(g, save=False):
    a = g.data
    p = g.points()
    n = g.n
    valid = np.ones((n, 18), bool)
    baby = a[:, 34] == 10
    valid[baby, 6:17] = False
    for j in (7, 9, 11):
        valid[baby, j] = True
    sit = g.kind in (0, 2, 3)
    if not sit:
        valid[:, 16] = False
    assert np.isfinite(p).all()
    if save:
        export(g, p, valid)
    vel = np.diff(p, axis=0) * valid[None, :, :, None]
    spd = norm(vel)
    moving = spd.max(2) > 0.0001
    lo, hi = moving.sum(1).min(), moving.sum(1).max()
    strict = (spd.max(2) > 0.0).sum(1).max()
    frozen = longest(~moving.any(1)) / FPS
    still = max(longest(~i) for i in moving.T) / FPS
    assert frozen <= 2 and 0 < lo <= hi <= strict < n and still <= 2, (
        g.key,
        n,
        lo,
        hi,
        strict,
        frozen,
        still,
    )
    excursion = norm(np.ptp(p[:, :, 3, :], axis=0))
    assert np.min(excursion) > 0.09
    speed = spd.max()
    accel = norm(np.diff(vel, axis=0)).max()
    # Detect both implausible velocities and a 1-frame away-and-back.
    span = norm(vel[1:] + vel[:-1])
    path = spd[1:] + spd[:-1]
    snap = (np.minimum(spd[1:], spd[:-1]) > 0.003) & (span < 0.22 * path)
    assert not snap.any() and speed < 0.10 and accel < 0.04, (g.key, g.n, speed, accel, snap.sum())
    # A support interval is bounded by consecutive samples at floor level.
    feet = p[:, ~baby, 14:16]
    z = feet[..., 2] - a[None, ~baby, 39, None]
    planted = z < 0.00001
    assert z.min() >= -0.00001 and planted.any(axis=2).all()
    feet_slip = 0.0
    for i in range(feet.shape[1]):
        for j in range(2):
            contacts = np.flatnonzero(planted[:, i, j])
            runs = np.split(contacts, np.where(np.diff(contacts) > 1)[0] + 1)
            for group in runs:
                if len(group) > 0:
                    feet_slip = max(feet_slip, norm(np.ptp(feet[group, i, j], axis=0)))
    seat_slip = 0.0
    if sit:
        seat_slip = norm(np.ptp(p[:, :, 16], axis=0)).max()
        assert abs(p[:, :, 16, 2] - a[None, :, 39] - a[None, :, 38]).max() < 1.0e-6
    assert max(feet_slip, seat_slip) < 0.0001, (g.key, n, feet_slip, seat_slip)
    # A stable total order resolves ties at one carrying adult's position.
    lag = a[:, 35].astype(float)
    dist = np.array([v["range_m"] for v in g.roster])
    assert lag.min() >= 0.2 and lag.max() <= 1.2 and np.all(np.diff(lag[dist.argsort(kind="stable")]) > 0)
    for c in CUES:
        s = c + lag
        assert np.all(clock(s + 0.0001, a[:, 36].astype(float)) > clock(s, a[:, 36].astype(float)))
        assert np.all(clock(s - 0.0001, a[:, 36].astype(float)) < clock(s, a[:, 36].astype(float)))
    x = norm(a[:, None, :2] - a[None, :, :2])
    # Check the four closest and every seat within the exclusion radius.
    neighbors = x < 1.93
    np.fill_diagonal(neighbors, False)
    nearest = np.argsort(x + np.eye(n) * 1e4, axis=1)[:, :4]
    neighbors[np.arange(n)[:, None], nearest] = True
    same = a[:, 9, None] == a[None, :, 9]
    twins = neighbors & same
    assert not twins.any(), (g.key, n, np.argwhere(twins)[:4])
    used = len(set(a[:, 9]))
    if n >= 80:
        assert used <= 29
    return [
        g.key,
        n,
        g.seed,
        g.mood,
        lo,
        hi,
        strict,
        round(frozen, 6),
        round(still, 6),
        round(float(excursion.min()), 5),
        round(float(feet_slip) * 1000, 6),
        round(float(seat_slip) * 1000, 6),
        round(float(speed) * 1000, 4),
        round(float(accel) * 1000, 4),
        int(snap.sum()),
        used,
        int(neighbors.sum()),
        int(twins.sum()),
        round(lag.min(), 4),
        round(lag.max(), 4),
    ]


def write(file, columns, rows):
    with (ROOT / file).open("w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([columns.split(), *rows])


def run():
    table = []
    actors = []
    movement = []
    (ROOT / "points").mkdir(exist_ok=True)
    for seed in [137, 268]:
        for k in PLACES:
            for n in SIZES:
                g = make(k, n, seed)
                show = seed == 137 and (k, n) in CASES
                result = metrics(g, show)
                print(*result, flush=True)
                table.append(result)
                if show:
                    v = g.points()
                    for i, x in enumerate(g.roster):
                        actors.append(
                            [
                                k,
                                n,
                                i,
                                x["task"],
                                x["template"],
                                round(x["range_m"], 4),
                                round(x["lag_s"], 6),
                                *(CUES + x["lag_s"]).round(6),
                            ]
                        )
                    d = norm(np.diff(v, axis=0)).max(axis=2)
                    movement.extend(
                        [
                            k,
                            n,
                            i + 1,
                            int((row > 0.0001).sum()),
                            int((row > 0).sum()),
                            round(float(row.max()) * 1e3, 4),
                        ]
                        for i, row in enumerate(d)
                    )
    write(
        "checks.csv",
        "scene count seed mood min_active max_active max_any_motion group_pause_s person_pause_s least_nose_box_diagonal_m foot_slip_mm seat_slip_mm max_step_mm max_second_difference_mm returns templates directed_near_pairs neighbor_repeats min_lag_s max_lag_s",
        table,
    )
    write(
        "attention.csv",
        "scene count listener role template distance_m lag_s quiet surprise anger depart",
        actors,
    )
    write("activity.csv", "scene count frame active_over_0.1mm active_any max_step_mm", movement)


if __name__ == "__main__":
    run()
