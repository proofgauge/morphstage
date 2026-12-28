"""Road coordinates, errands and pedestrian trajectories. Distances in metres, time in seconds."""

from pathlib import Path
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FPS = 24
MODES = ("draw", "market", "home", "feast")
ROLES = "walk water wood fruit sell buy talk escort child elder wait door palm drum dance".split()


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class Road:
    def __init__(self, source):
        if not isinstance(source, dict):
            source = json.loads(Path(source or ROOT / "avenue.json").read_text())
        self.data = source
        self.x, self.s, self.z, self.w = np.asarray(source["line"], float).T
        self.ramps = np.array(source.get("ramps", []), float).reshape(-1, 3)
        self.stairs = np.array(source.get("stairs", []), float).reshape(-1, 4)
        if len(self.s) < 2:
            raise ValueError("expected two or more centre points")
        self.mid = 0.5 * (self.s[-1] + self.s[0])
        self.length = self.s[-1] - self.s[0]
        if not all(np.isfinite(v).all() for v in (self.x, self.s, self.z, self.w, self.ramps, self.stairs)):
            raise ValueError("nonfinite road")
        dy = np.diff(self.s)
        if (
            self.length < 48
            or np.any(dy <= 0)
            or min(self.w) < 4.55
            or max(self.w) > 16
            or (abs(np.diff(self.x)) / dy > 0.24).any()
            or (abs(np.diff(self.w)) / dy > 0.65).any()
            or (abs(np.diff(self.z)) / dy > 0.13).any()
            or any(
                a < self.s[0] or b > self.s[-1] or b <= a or abs(h / (b - a)) > 0.13 for a, b, h in self.ramps
            )
            or any(
                p < 0.5
                or p > 0.59
                or abs(h) > 0.145
                or n != int(n)
                or n < 1
                or start <= self.s[0]
                or start + (n - 1) * p >= self.s[-1]
                for start, p, h, n in self.stairs
            )
        ):
            raise ValueError("unsupported road, refer to README")

        self.edges = np.array(
            sorted((start + i * run, h) for start, run, h, n in self.stairs for i in range(int(n)))
        ).reshape(-1, 2)
        if (np.diff(self.edges[:, 0]) < 0.5).any():
            raise ValueError("treads too close")

    def center(self, s):
        return np.interp(s, self.s, self.x)

    def width(self, s):
        return np.interp(s, self.s, self.w)

    def ground(self, s):
        z = np.interp(s, self.s, self.z)
        for a, b, h in self.ramps:
            z = z + h * np.clip((s - a) / (b - a), 0, 1)
        for e, h in self.edges:
            z = z + h * (s >= e)
        return z

    def features(self, s):
        s = np.asarray(s)
        steps = np.zeros_like(s, dtype=float)
        for a, p, h, n in self.stairs:
            steps = np.maximum(steps, ease((s - a + 1.84)) * ease((a + (n - 1) * p + 1.84 - s)))
        out = np.interp(s + 1, self.s, self.z) - np.interp(s - 1, self.s, self.z)
        for a, b, h in self.ramps:
            out += h * (np.clip(s + 1 - a, 0, b - a) - np.clip(s - 1 - a, 0, b - a)) / (b - a)
        return steps, out * 0.5, ease((6.28 - self.width(s)) / 1.46)

    def table(self):
        # One repeated station per vertical riser.
        knots = sorted(set(self.s) | set(self.ramps[:, :2].ravel()) | set(self.edges[:, 0]))
        rows = []
        for k in knots:
            c, w, z = self.center(k), self.width(k), self.ground(k)
            for e, h in self.edges:
                if e == k:
                    rows.append([c, k, z - h, w])
            rows.append([c, k, z, w])
        return np.array(rows, "f")


def period(when, festival):
    if festival:
        return "feast"
    if isinstance(when, str):
        if when not in MODES:
            raise ValueError("unknown activity")
        return when
    if not 0 <= when < 24:
        raise ValueError("expected an hour in [0,24)")
    return "draw" if when < 10 else "market" if when < 16 else "home"


def population(road, mode):
    area = np.trapezoid(road.w, road.s)
    return max(16, min(100, int(round(area * [0.073, 0.098, 0.085, 0.125][MODES.index(mode)]))))


def cast(road, mode, count, seed):
    rng = np.random.default_rng(seed)
    k = MODES.index(mode)
    n = population(road, mode) if count is None else count
    if not isinstance(n, int) or not 16 <= n <= 100:
        raise ValueError("expected 16 to 100")
    people = []

    def new(role, lane, s, side=0, peer=-1):
        i = len(people)
        child = role == "child"
        h = rng.uniform(1.105, 1.21) if child else rng.uniform(1.55, 1.837)
        if role in ("water", "escort"):
            h = rng.uniform(1.584, 1.713)
        if role == "elder":
            h = 1.606
        pace = rng.uniform(0.855, 1.32) * dict(
            water=0.875, wood=0.896, elder=0.64, drum=0.88, palm=0.961
        ).get(role, 1)
        clothing = (int(i * 7 % 13), int((i * 3 + i // 13) % 9), int(i % 4))
        gait = (int(i % 5), int((i // 5) % 4), int(i // 20))
        people.append(
            dict(
                id=i,
                role=role,
                lamp=mode == "home" and role in ("escort", "door"),
                lane=lane,
                s0=round(float(s), 5),
                side=side,
                peer=peer,
                height_m=h,
                speed=pace,
                step=h * (0.293 + 0.012 * gait[0]),
                lift=0.054 + gait[1] * 0.009,
                swing=0.107 + gait[2] * 0.017,
                cloth=clothing,
                gait=gait,
                phase=rng.uniform(0, np.pi * 2),
                bulk=rng.uniform(0.91, 1.09),
                action="",
            )
        )
        return people[-1]

    y = road.mid
    # Keep space at door openings. No stalls on a slope, in the alley or on a step.
    stops = [
        (1, -0.8, "sell"),
        (-1, 1.4, "door"),
        (1, 3.3, "talk"),
        (-1, 5.2, "sell"),
        (1, 7.4, "door"),
        (-1, -2.3, "talk"),
        (1, -4.6, "sell"),
        (-1, 9.3, "sell"),
    ]
    for side, offset, task in stops:
        s = y + offset
        if (
            min(road.width(np.array([s - 1, s + 1]))) < 10.68
            or np.ptp(road.ground(np.array([s - 1, s + 1]))) > 0.001
        ):
            continue
        if len(people) >= n * 0.23:
            break
        if task == "sell" and k != 1:
            if offset in (5.2, -4.6):
                continue
            task = ["water", "sell", "talk", "palm"][k]
        if task == "talk" and k == 1 and side == 1:
            task = "sell"
        a = new(task, 0, s, side)
        if task in ("sell", "talk"):
            b = new("buy" if task == "sell" else "talk", 0, s, side, a["id"])
            a["peer"] = b["id"]
    choices = [
        "water water water fruit water walk water wood",
        "fruit walk fruit wood walk fruit walk",
        "wood fruit wood walk fruit wood walk",
        "palm dance palm drum palm dance palm",
    ].copy()
    families = [1, 1, 3, 1][k] if min(road.width(np.linspace(y - 23, y + 8, 60))) >= 7.4 and n >= 50 else 0
    extra = n - len(people) - families
    for j, lane in enumerate((-1, -2, 1, 2)):
        total = (extra + 3 - j) // 4
        direction = np.sign(lane)
        lo, hi = road.s[0], road.s[-1]
        start, end = (
            (lo + min(26, road.length * 0.37), hi - 2)
            if direction < 0
            else (lo + 2, hi - min(26, road.length * 0.37))
        )
        if (end - start) / (total - 1) < 1.85:
            raise ValueError("density too high, lower count or increase length")
        s = np.linspace(start, end, total)
        # Preserve enough room ahead and behind the sudden stop for a visible overtake.
        if n >= 50:
            pins = (
                [y + 2.27, y + 4.66]
                if lane == -1
                else [y - 5.7, y - 2.0, y + 1.6, y + 5.2]
                if lane == -2
                else [y - 2.12, y + 1.28]
                if lane == 1
                else [y - 6.74, y - 3.03, y + 0.07]
            )
            first = np.argmin(abs(s - pins[0]))
            if (
                first > 0
                and first + len(pins) < total
                and (pins[0] - start) / first > 1.81
                and (end - pins[-1]) / (total - first - len(pins)) > 1.81
            ):
                s = np.r_[
                    np.linspace(start, pins[0], first + 1)[:-1],
                    pins,
                    np.linspace(pins[-1], end, total - first - len(pins) + 1)[1:],
                ]
        for idx in range(total):
            if abs(s[idx] - y) > 8:
                s[idx] += rng.uniform(-0.18, 0.18) * min(3, min(np.diff(s)))
        center = int(np.argmin(abs(s - (y + (2.27 if lane == -1 else 1.6 if lane == -2 else -2)))))
        for idx, pos in enumerate(s):
            role = rng.choice(choices[k].split()).item()
            if lane == -2 and center - (families - 1) <= idx <= center and families:
                role = "escort"
            if lane == 2 and idx in (center, center - 1) and total >= 6:
                role = "wait" if idx == center else "elder"
            if lane == -1 and idx == center:
                role = ["water", "fruit", "wood", "drum"][k]
            if lane == -1 and idx == center + 1:
                role = ["water", "fruit", "fruit", "palm"][k]
            if lane == 1 and idx == center:
                role = ["water", "fruit", "wood", "dance"][k]
            a = new(role, lane, pos)
            if role == "escort":
                a.update(peer=len(people), speed=0.867 + 0.04 * rng.random(), action="lead")
                b = new("child", lane, pos, peer=a["id"])
                b["speed"] = a["speed"]
            if role == "elder":
                a.update(speed=0.666, action="follow")
            if role == "wait":
                b = people[-2]
                a.update(speed=1.03, peer=b["id"], action="wait")
                b.update(peer=a["id"])
            if lane == -1 and idx == center:
                a.update(action="brake", speed=1.024)
            if lane == -1 and idx == center + 1:
                a.update(action="pass", speed=1.182)
    assert len(people) == n
    return people


def tracks(road, people, t):
    """Advance in street station order. Never advance through the person ahead."""
    n = len(people)

    def attr(key):
        return np.array([p[key] for p in people])

    lane = attr("lane")
    way = np.sign(lane)
    target = attr("speed")
    cadence = attr("step") * 1.56
    s = attr("s0")
    phase = attr("phase")
    peer = attr("peer")
    role, action = attr("role"), attr("action")
    kids = role == "child"
    brake = action == "brake"
    waiter = action == "wait"
    static = lane == 0
    side = attr("side")
    outer = (peer < 0) | (np.arange(n) < peer)
    eligible = (~static) & (~kids)
    pilot = np.where(kids, peer, np.arange(n))
    same = (lane[:, None] == lane[None, :]) & eligible[None, :] & eligible[:, None]
    speed = np.zeros((len(t), n))
    x, samples = np.empty_like(speed), np.empty_like(speed)
    events = np.zeros((*speed.shape, 3), bool)
    bypass = np.zeros(n)
    committed = np.zeros(n, bool)
    front = np.zeros(n, int)
    pause = np.zeros(n, bool)
    v = np.where(eligible, np.minimum(target, cadence), 0)
    v[kids] = v[peer[kids]]
    for i, now in enumerate(t):
        width = road.width(s)
        step, ramp, tight = road.features(s)
        wish = target * (1 + 0.043 * np.sin(phase + now * 0.909) + 0.032 * np.cos(now * 1.6 + 1.6 * phase))
        wish *= (1 - 0.395 * step) * (1 - np.minimum(0.39, 2.48 * np.abs(ramp))) * (1 - 0.42 * tight)
        wish = np.minimum(wish, cadence * (1 - 0.153 * tight - 0.16 * np.minimum(1, np.abs(ramp) * 9)))
        wish = np.minimum(wish, 0.455 + 0.659 * (1 - step))
        wish[role == "escort"] = np.minimum(wish[role == "escort"], 0.627)
        wish[static] = 0
        wish[brake] *= 1 - ease((now - 1.73) / 0.32) * ease((9.62 - now) / 0.64)
        # A companion looks back, lets the older walker catch up, then matches pace.
        gap = s[waiter] - s[peer[waiter]]
        pause[waiter] = (now < 13) & (gap > 1.82)
        wish[waiter] = np.where(
            pause[waiter], 0, np.minimum(wish[waiter], v[peer[waiter]] + 0.83 * np.maximum(0, 1.86 - gap))
        )
        dist = (s[None, :] - s[:, None]) * way[:, None]
        if np.any(brake):
            # Only use the extra space while it remains open for the next few metres.
            j = np.argmax(brake)
            room = (width > 10.52) & (road.width(s + way * 3) > 10.43)
            begin = (
                (action == "pass")
                & same[:, j]
                & room
                & (dist[:, j] < 3.7)
                & (dist[:, j] > 1.5)
                & (v[j] < 0.63)
                & (now < 5.2)
            )
            committed |= begin
            front[begin] = j
        lag = dist[np.arange(n), front]
        goal = committed * (lag > -1.66)
        committed &= goal | (bypass > 0.002)
        bypass += np.clip(goal - bypass, -0.0163, 0.022)
        wish *= 1 - 0.43 * np.sin(bypass * np.pi) ** 2
        free = np.abs(bypass[:, None] - bypass[None, :]) > 0.88
        gap = np.min(np.where(same & (dist > 0) & ~free, dist, np.inf), axis=1)
        bound = np.maximum(0, (gap - 1.39) * 1.33)
        wish = np.minimum(wish, bound)
        events[i, :, 0] = bypass > 0.02
        events[i, :, 1] = bound < target - 0.08
        events[i, :, 2] = pause
        if i == 0:
            v = wish.copy()
        v += np.clip(wish - v, -np.where(brake, 0.22, 0.119), 0.053)
        v = np.minimum(v, np.maximum(0, (gap - 1.355) * FPS))
        risk = ease((0.18 + np.minimum(s - road.s[0], road.s[-1] - s) - 0.97) / 1.19)
        v *= risk
        v = v[pilot]
        # Nominal lanes separate at the square. Carriers leave extra room for their loads.
        broad = ease((width - 4.55) / 6.39)
        offset = np.where(abs(lane) == 1, 0.534 + 0.187 * broad, 1.565 + 1.242 * broad)
        lateral = (0.154 * np.sin(phase + 0.222 * s) + 0.071 * np.sin(phase + s * 0.551)) * broad
        lateral *= np.where(abs(lane) == 1, 0.68, 1) * np.where((action == "pass") | brake, 0.18, 1)
        x[i] = road.center(s) + way * (offset + 1.075 * ease(bypass) + lateral)
        family = role == "escort"
        x[i, family] = road.center(s[family]) - 2.361 + 0.037 * np.sin(phase[family] + s[family] * 0.36)
        x[i, kids] = x[i, peer[kids]] - 0.711
        x[i, static] = (road.center(s) + side * (width * 0.5 - np.where(outer, 0.451, 1.575)))[static]
        door = role == "door"
        x[i, door] += side[door] * (0.131 - 0.766 * ease((now - 1.04 - phase[door] * 0.68) / 1.63))
        speed[i] = v
        samples[i] = s
        s = s + way * v / FPS
    return x, samples, speed, events
