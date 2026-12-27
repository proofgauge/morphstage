"""Object choreography in metres, +Z up. Camera side is -Y."""

import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FPS = 24
# layout, cast size, length, nearest guest at the table, representative frames
SCENES = {
    "dip": ("couch", 13, 6.5, "パンをひたす", [0.1, 1.7, 3.08, 4.21]),
    "split": ("floor", 5, 6.5, "パンをさく", [0.17, 1.96, 3.12, 5.31]),
    "offer": ("hall", 6, 7.0, "パンをわたす", [0.01, 2.75, 3.45, 5.67]),
    "decant": ("today", 4, 6.5, "つぼから杯へ", [0.12, 1.99, 3.32, 5.6]),
    "drink": ("hall", 7, 9.0, "飲んで杯を回す", [0.15, 2.46, 5.35, 7.44]),
    "wash": ("bench", 3, 10.0, "足と手の水、ふき取り", [0.05, 2.11, 4.7, 7.71]),
}
SETTINGS = ["couch", "floor", "hall", "today", "bench"]
# small-end hold locations, decorations are added downstream
PARTS = ["loafL", "loafR", "cup", "jug", "towel", "bowl", "plate", "basin", "dish", "olives", "pitcher"]
X, Y, Z = np.eye(3)


def unit(p):
    return p / np.maximum(1.0e-10, np.linalg.norm(p, axis=-1, keepdims=True))


def vec(a, b, c):
    return np.stack(np.broadcast_arrays(a, b, c), axis=-1)


def value(t, *keys):
    x = np.zeros((len(t), *np.shape(keys[0][1])), float) + keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        r = np.clip((t - a) / (b - a), 0, 1)
        r = r * r * r * (10 + r * (6 * r - 15))
        if x.ndim > 1:
            r = r[:, None]
        x += r * (np.array(v) - np.array(u))
    return x


def gate(t, a, b, c, d):
    return value(t, (a, 0), (b, 1), (c, 1), (d, 0))


def rot(a, x):
    s, c = np.sin(a), np.cos(a)
    return vec(c * x[..., 0] - s * x[..., 1], s * x[..., 0] + c * x[..., 1], x[..., 2])


def pitch(a):
    s, c = np.sin(a), np.cos(a)
    return vec(0, c, s), vec(0, -s, c)


class Plan:
    def __init__(self, action="dip", count=None, seed=4861, fps=FPS):
        self.action = action
        style, n, seconds, self.ja, self.keys = SCENES[action]
        self.style = style
        self.mode = SETTINGS.index(style)
        self.n = n if count is None else count
        if not isinstance(self.n, int) or not 3 <= self.n <= 13:
            raise ValueError("3 to 13 guests")
        ratio = 4 / 3 if action == "wash" else 1
        self.fps = fps * ratio
        self.seed = seed
        self.t = t = np.arange(round(self.fps * seconds)) / self.fps
        self.h = [0.23, 0.265, 0.746, 0.754, 0][self.mode]
        self.seat = [0, 0, 0.437, 0.443, 0.453][self.mode]
        self.d = [0.97, 0.879, 0.838, 0.85, 0.80][self.mode]
        self.people()
        self.prop = {}
        self.catches = []
        self.sockets = []
        getattr(self, "plan_" + action)()
        self.guests()
        self.hands()
        self.bones()
        self.carpus()
        self.j = self.j[:, :, :66].copy()
        self.limits = []
        self.bones()
        self.t = t * ratio
        self.fps = fps
        self.keys = [v * ratio for v in self.keys]
        self.catches = [
            (person, hand, key, side, a * ratio, b * ratio, offset, duration * ratio)
            for person, hand, key, side, a, b, offset, duration in self.catches
        ]
        self.sockets = [(k, a * ratio, b * ratio, p, q) for k, a, b, p, q in self.sockets]
        self.e[:, :, 9] *= ratio

    def people(self):
        self.places = []
        d = self.d
        if self.mode == 4:
            self.places = [(-0.489, -0.353, 1.294), (0.401, 0, -0.36), (1.213, -0.226, -0.815)]
            self.places += [
                (-1.28 - 0.86 * (k // 2), 0.21, 0.59)
                if k % 2 == 0
                else (1.68 + 0.86 * (k // 2), 0.651, -0.6)
                for k in range(self.n - 3)
            ]
            self.width = 0
        else:
            self.width = (min(6, max(2, self.n - 2)) // 2) * d + 0.18
            self.places = [(-0.5 * d, 0, 0), (0.5 * d, 0, 0)]
            if self.n >= 6:
                self.places += [(-1.5 * d, 0, 0), (1.5 * d, 0, 0)]
            if self.n >= 8:
                self.places += [(-2.5 * d, 0, 0), (2.5 * d, 0, 0)]
            for i in range(self.n - len(self.places)):
                s = 1 if i % 2 == 0 else -1
                self.places.append((s * (self.width + 0.39), -0.826 - (i // 2) * d, -s * np.pi / 2))
        self.places = np.array(self.places)
        self.lead = -self.d / 2
        self.table_depth = 1.194
        self.ends = [
            max([0] + [abs(y) + self.d * 0.5 for x, y, turn in self.places if x * s > 0 and abs(turn) > 1])
            for s in (-1, 1)
        ]
        self.ends = np.maximum(self.ends, self.table_depth)

    def add(self, label, kind, path, a=0):
        if label in self.prop:
            raise KeyError(label)
        p = np.zeros((len(self.t), 3)) + path
        b, u = pitch(a)
        self.prop[label] = np.column_stack([np.full(len(p), PARTS.index(kind)), p, p * 0 + b, p * 0 + u])
        return p

    def take(self, i, side, key, sign, start, end, offset=0, open_s=0.53):
        # Start and end are the interval of full grip, in seconds.
        self.catches.append((i, int(side == "L"), key, sign, start, end, offset, open_s))

    def port(self, k, start, end, emit, target):
        self.sockets.append((k, start, end, emit, target))

    def plan_dip(self):
        a = self.lead
        z = self.h
        t = self.t
        start = [a - 0.182, -0.383, z + 0.049]
        target = [a + 0.068, -0.588, z + 0.103]
        p = value(
            t,
            (0, start),
            (1.15, start),
            (1.97, [a - 0.131, -0.386, z + 0.247]),
            (2.7, [a + 0.068, -0.588, z + 0.174]),
            (3.16, target),
            (3.41, target),
            (4.24, [a - 0.101, -0.431, z + 0.262]),
            (4.81, [a - 0.144, -0.378, z + 0.23]),
            (5.67, start),
        )
        self.add("plate_a", "plate", [start[0] + 0.044, start[1], z])
        self.add("herbs", "bowl", [target[0] + 0.024, target[1], z])
        self.add("piece", "loafL", p)
        self.take(0, "R", "piece", -1, 1.04, 5.77)
        tip = 0.588 * gate(t, 2.071, 2.927, 3.544, 4.293)
        up = vec(np.sin(tip), 0, np.cos(tip))
        self.prop["piece"][:, 7:] = up
        self.port(
            "dip",
            3.094,
            3.51,
            p - 0.037 * up + 0.058 * np.cross(Y, up),
            p * 0 + [target[0] + 0.024, target[1], z + 0.058],
        )

    def plan_split(self):
        x = self.lead
        t = self.t
        z = self.h
        self.add("board", "plate", [x, -0.429, z])
        for s, key, hand in [(-1, "loafL", "R"), (1, "loafR", "L")]:
            p = value(
                t,
                (0.93, [x, -0.429, z + 0.049]),
                (2.03, [x, -0.319, z + 0.243]),
                (2.51, [x, -0.326, z + 0.222]),
                (2.85, [x + s * 0.014, -0.327, z + 0.246 + s * 0.006]),
                (3.37, [x + s * 0.079, -0.309, z + 0.251 + s * 0.026]),
                (3.97, [x + s * 0.087, -0.315, z + 0.218 + s * 0.023]),
                (5.12 + (s + 1) * 0.183, [x + s * 0.068, -0.429, z + 0.052]),
                (5.36 + (s + 1) * 0.183, [x + s * 0.068, -0.429, z + 0.049]),
            )
            self.add(key, key, p + X * (s * 0.068))
            self.take(0, hand, key, s, 0.866, 5.41 + (s + 1) * 0.185)

    def plan_offer(self):
        x = self.lead
        t = self.t
        z = self.h
        a = [x + 0.069, -0.431, z + 0.049]
        b = [-x - 0.071, -0.428, z + 0.049]
        self.add("plate_a", "plate", a - Z * 0.049)
        self.add("plate_b", "plate", b - Z * 0.049)
        p = value(
            t,
            (1.0, a),
            (1.68, [x + 0.093, -0.415, z + 0.156]),
            (2.89, [-0.009, -0.538, z + 0.245]),
            (3.65, [0.003, -0.537, z + 0.236]),
            (4.98, [-x - 0.076, -0.42, z + 0.183]),
            (5.88, b),
        )
        for key in ("loafL", "loafR"):
            self.add(key, key, p + X * (-0.068 if key == "loafL" else 0.068))
        self.take(0, "R", "loafL", -1, 0.925, 3.61)
        self.take(1, "L", "loafR", 1, 2.959, 5.976)

    def plan_decant(self):
        x = self.lead
        z = self.h
        t = self.t
        cup = self.add("goblet", "cup", [x, -0.645, z + 0.057])
        a = value(t, (1.807, 0), (3.02, 1.49), (3.9, 1.708), (4.82, 0))
        b, u = pitch(a)
        rest = [x, -0.398, z + 0.180]
        pour = [x, -0.536, z + 0.287]
        p = value(
            t,
            (1.034, rest),
            (1.83, [x, -0.394, z + 0.344]),
            (3.08, pour),
            (3.84, [x, -0.553, z + 0.296]),
            (4.85, [x, -0.41, z + 0.323]),
            (5.72, rest),
        )
        self.add("ewer", "jug", p, a)
        self.take(0, "R", "ewer", -1, 0.956, 5.845)
        self.take(0, "L", "ewer", 1, 0.86, 5.80)
        self.port("wine", 3.0, 4.01, p + 0.104 * u - 0.061 * b, cup + Z * 0.057)

    def plan_drink(self):
        x = self.lead
        z = self.h
        t = self.t
        self.sip = gate(t, 1.049, 2.07, 2.96, 3.915)
        a = value(t, (1.5, 0), (2.04, -0.56), (2.82, -1.183), (3.11, -1.076), (3.93, 0))
        rest = [x + 0.084, -0.398, z + 0.057]
        end = [-x - 0.029, -0.4, z + 0.057]
        p = value(
            t,
            (1.0, rest),
            (2.07, [x + 0.014, -0.241, z + 0.307]),
            (3.0, [x + 0.012, -0.24, z + 0.42]),
            (4.045, [x + 0.046, -0.336, z + 0.284]),
            (5.07, [-0.014, -0.483, z + 0.176]),
            (5.66, [0.018, -0.488, z + 0.17]),
            (6.873, [-x - 0.064, -0.368, z + 0.265]),
            (7.879, end),
        )
        self.add("goblet", "cup", p, a)
        self.take(0, "R", "goblet", -1, 0.909, 5.62)
        self.take(1, "L", "goblet", 1, 5.082, 7.98)

    def plan_wash(self):
        t = self.t
        self.add("catch", "basin", [0.034, -0.538, 0])
        self.foot = np.array([0.036, -0.498, 0.207])
        a = value(
            t,
            (0.74, 0),
            (1.88, 1.489),
            (2.366, 1.674),
            (3.185, 0),
            (6.449, 0),
            (7.52, 1.469),
            (8.198, 1.671),
            (9.32, 0),
        )
        b, u = pitch(a)
        pause = [-0.075, -0.108, 0.407]
        p = value(
            t,
            (0.33, pause),
            (1.713, [0.034, -0.457, 0.478]),
            (2.417, [0.034, -0.477, 0.467]),
            (3.44, pause),
            (5.32, pause),
            (6.694, [0.012, -0.295, 0.869]),
            (7.536, [0.03, -0.407, 0.854]),
            (8.26, [0.03, -0.418, 0.842]),
            (9.31, [0.012, -0.295, 0.864]),
            (10.0, [0.006, -0.281, 0.838]),
        )
        self.add("water", "pitcher", p, a)
        self.take(0, "L", "water", -1, 0, 10)
        self.port("foot", 1.831, 2.511, p + 0.104 * u - 0.061 * b, p * 0 + self.foot - Y * 0.072 + Z * 0.06)
        self.open = gate(t, 6.645, 7.441, 8.512, 9.33)
        self.receive = np.array([0.03, -0.512, 0.641])
        self.port("hand", 7.47, 8.371, p + 0.104 * u - 0.061 * b, p * 0 + self.receive + Z * 0.02)
        rest = [-0.181, -0.688, 0.415]
        at = self.foot + Z * 0.105
        w = value(
            t,
            (2.99, rest),
            (3.84, at - Y * 0.128 + Z * 0.11),
            (4.143, at - Y * 0.127),
            (4.72, at - Y * 0.015),
            (5.311, at - Y * 0.124),
            (5.666, at - Y * 0.121 + Z * 0.095),
            (6.478, rest),
        )
        self.add("cloth", "towel", w)
        self.take(0, "R", "cloth", -1, 0, 10)

    def guests(self):
        t = self.t
        self.j = np.zeros((len(t), self.n, 66, 3))
        self.e = np.zeros((len(t), self.n, 10))
        self.origin = self.places[:, :2]
        self.all = []
        self.limits = []
        rng = np.random.default_rng(self.seed)
        for i, (x, y, turn) in enumerate(self.places):
            I = self.j[:, i]
            o = vec(x, y, 0)
            phase = rng.uniform(0.05, 6.0)
            peak = 0.43 + 0.33 * i + rng.uniform(-0.12, 0.122)
            length = rng.uniform(0.88, 1.6)
            h0 = gate(t, peak, peak + length, peak + length + 1.86, peak + length + 3.9)
            talk = gate(t, 0.31, 1.108, t[-1] - 0.921, t[-1] - 0.117) if i == 0 else 0 * t
            if i:
                v = rot(-turn, vec(self.lead - x, -y, 0))
                angle = np.clip(np.arctan2(v[0], -v[1]), -1.24, 1.24)
            else:
                angle = 0.54
            response = angle * h0
            if i < 2 and (i == 0 or self.action in ["offer", "drink", "wash"]):
                response *= 0.39
            event = gate(t, 0.34, 0.949, t[-1] - 0.96, t[-1] - 0.23) if i < 2 else 0 * t
            breathing = np.sin(t * 1.911 + phase)
            blink = np.exp(-(((t - 1.65 - (phase - 3) * 0.47) / 0.073) ** 2)) + np.exp(
                -(((t - 5.67 - (phase - 3) * 0.41) / 0.071) ** 2)
            )
            bow = 0.099 + 0.227 * event + 0.061 * breathing + 0.145 * talk * np.sin(3.55 * t + 0.7)
            if self.mode == 0:
                bow += 0.16
            yaw = response * 0.708 + 0.049 * np.sin(1.56 * t + phase) + 0.016 * np.sin(4.1 * t + phase)
            lean = 0.042 + 0.009 * np.sin(2.069 * t + phase) + (0.049 if self.mode < 2 else 0.039) * event
            if i == 0 and self.mode == 4:
                bow += 0.21
            if self.action == "drink" and not i:
                yaw *= 1 - self.sip
                bow = bow * (1 - self.sip) - self.sip * 0.078
                talk *= 1 - self.sip
            twist = 0.232 * response + 0.03 * np.sin(t * 1.776 + phase)
            side = 0.012 * np.sin(t * 1.982 + phase) + 0.026 * response
            if i < 2 and self.action in ("offer", "drink"):
                crossing = (
                    gate(t, 1.81, 2.813, 3.94, 4.949)
                    if self.action == "offer"
                    else gate(t, 4.0, 4.944, 5.94, 7.0)
                )
                k = 1 - 2 * i
                side += k * 0.059 * crossing
                twist += k * 0.178 * crossing
                yaw += k * 0.313 * crossing
            if self.mode == 4 and i == 1:
                side -= 0.077 * self.open
                lean += 0.068 * self.open
                yaw -= 0.21

            def at(a, b, c):
                return o + rot(turn, vec(a, b, c))

            height = [0.45, 0.612, 1.047, 1.056, 1.064][self.mode]
            hip = at(0, 0, self.seat + 0.108)
            collar = at(side, -lean, height + breathing * 0.004 + (0.01 * np.sin(phase) if i else 0))
            roll = t * 0
            if self.mode == 0:
                hip = at(-0.164, 0.396, 0.116)
                collar = at(0.004 + side * 0.6, -lean + 0.072, height + breathing * 0.004)
                roll += 0.367
            if self.mode == 4 and i == 0:
                hip = at(0.0, 0.096, 0.359)
                tilt = gate(t, 2.757, 3.911, 5.521, 6.628)
                collar = at(side + 0.048, -0.141 - 0.067 * tilt, 0.839 - 0.231 * tilt + 0.017 * breathing)
            if self.mode == 0:
                support = at(0.301, -0.075, 0.074)
                collar = (
                    support
                    + unit(
                        collar
                        + rot(turn + twist, vec(0.174 * np.cos(roll), 0.004, -0.070 - 0.174 * np.sin(roll)))
                        - support
                    )
                    * 0.310
                    - rot(turn + twist, vec(0.174 * np.cos(roll), 0.004, -0.070 - 0.174 * np.sin(roll)))
                )
            I[:, 0] = hip
            I[:, 1] = collar
            I[:, 2] = collar + rot(turn + twist, vec(0, -0.022, 0.025))
            lip = talk * (0.25 + 0.35 * np.sin(14.5 * t) ** 2 + 0.242 * np.sin(22.37 * t + 0.35))
            for j, (u, v, w) in enumerate(
                [(0, -0.099, 0.053), (-0.031, -0.095, 0.11), (0.031, -0.095, 0.11), (0, 0, 0.226)]
            ):
                I[:, 3 + j] = I[:, 2] + rot(
                    turn + yaw, vec(u, v * np.cos(bow) - w * np.sin(bow), w * np.cos(bow) + v * np.sin(bow))
                )
            for f, s in enumerate([-1, 1]):
                knee = at(s * 0.113, -0.393, self.seat + 0.113)
                ankle = at(s * 0.127, -0.432, 0.064)
                toe = at(s * 0.127, -0.593, 0.038)
                if self.mode == 0:
                    knee = at(-0.143 + s * 0.073, 0.784, 0.14 - 0.067 * s)
                    ankle = at(-0.09 + s * 0.086, 1.184, 0.116 - 0.051 * s)
                    toe = at(-0.097 + s * 0.094, 1.334, 0.072 - 0.028 * s)
                if self.mode == 1:
                    knee = at(0.257 * s, -0.198, 0.126)
                    ankle = at(0.108 * s, -0.354, 0.063)
                    toe = at(-s * 0.031, -0.373, 0.041)
                if self.mode == 4 and i == 0:
                    knee = at(s * 0.135, -0.18, 0.094)
                    ankle = at(s * 0.145, 0.234, 0.065)
                    toe = at(s * 0.158, 0.362, 0.042)
                if self.mode == 4 and i == 1 and f == 0:
                    knee = vec(0.183, -0.329, 0.534)
                    ankle = self.foot
                    toe = ankle - Y * 0.161 - 0.023 * Z
                I[:, 7 + f] = collar + rot(
                    turn + twist, vec(s * 0.174 * np.cos(roll), 0.004, -0.070 - s * 0.174 * np.sin(roll))
                )
                I[:, 9 + f] = knee
                I[:, 11 + f] = ankle
                I[:, 13 + f] = toe
            I[:, 15] = rot(turn + twist, X)
            self.e[:, i] = np.column_stack(
                [yaw, bow, lip, blink, 0.41 * response, 0.44 * event, twist, h0, talk, t * 0 + peak]
            )
            if self.mode != 4 and (i >= 2 or (i == 1 and self.action not in ("drink", "offer"))):
                self.add("dish_" + str(i), "dish", at(0, -0.511, self.h))
                self.add("cup_" + str(i), "cup", at(-0.241, -0.529, self.h + 0.057))
        if self.mode != 4:
            self.add("centre", "olives", [0.106 if self.action == "decant" else 0.047, -0.837, self.h])
        if self.action == "drink":
            a = self.prop["goblet"]
            C = self.j[:, 0, 3] - 0.057 * a[:, 7:10] - 0.044 * a[:, 4:7]
            a[:, 1:4] += (C - a[:, 1:4]) * self.sip[:, None]
            self.port(
                "mouth", 2.07, 2.96, a[:, 1:4] + 0.057 * a[:, 7:10] + 0.044 * a[:, 4:7], self.j[:, 0, 3]
            )

    def hands(self):
        t = self.t
        self.hold = np.full((len(t), self.n, 2), -1, dtype=int)
        for i, (x, y, turn) in enumerate(self.places):
            for f, s in enumerate((-1, 1)):
                I = self.j[:, i, 16 + 25 * f : 41 + 25 * f]
                active = next((catch for catch in self.catches if catch[:2] == (i, f)), None)
                # A staggered gesture, the head and shoulders start separately.
                start = self.e[0, i, 9] + 0.518 + f * 0.84
                wig = gate(t, start, start + 0.71, start + 0.855, start + 1.933) if f == i % 2 else t * 0
                if i < 2:
                    wig = t * 0
                phase = 1.71 * i + 3 * f
                h = self.h + 0.092 + 0.007 * np.cos(t * 2.073 + phase) + 0.084 * wig
                d = -0.321 - 0.026 * np.sin(t * 1.511 + phase) - 0.042 * wig
                l = s * (0.125 + 0.011 * np.sin(t * 2.144 + phase))
                if self.mode == 4:
                    h = h + 0.55
                    d += 0.04
                    if i == 1 and f == 0:
                        l += 0.143
                        d -= 0.031
                if self.mode == 0 and f == 1:
                    h = t * 0 + 0.191
                    d = t * 0 - 0.226
                    l = t * 0 - 0.0643
                if self.action in ("offer", "drink") and i < 2 and not active:
                    h = 0.166 + t * 0 + self.seat
                    d = t * 0 - 0.209
                    l = t * 0 + s * 0.054
                C = vec(x, y, 0) + rot(turn, vec(l, d, h))
                if i == 0 and f == 0 and self.action == "dip":
                    C = vec(x - 0.241, -0.436, t * 0 + self.h + 0.117)
                if i < 2 and active and self.action in ("offer", "drink"):
                    C = vec(x + s * 0.074, -0.432, t * 0 + self.h + 0.161)
                    if self.action == "drink":
                        C = vec(x - s * 0.052, -0.429, t * 0 + self.h + 0.135)
                A = rot(turn, X * s) + 0 * C
                B = rot(turn, Y) + 0 * C
                U = Z + 0 * C
                if self.mode == 0 and f == 1:
                    # Forearm extends sideways from a fixed elbow. The hand curls along the edge.
                    A = rot(turn - 0.32, X * s) + 0 * C
                    B = rot(turn - 0.32, Y) + 0 * C
                    e = vec(x, y, 0) + rot(turn, vec(0.301, -0.075, 0.074))
                    wrist = e + rot(turn, unit(vec(-0.251, -0.019, 0.102)) * 0.271)
                    C = wrist - A * 0.12 - B * 0.068 - U * 0.020
                op = t * 0 + 0.69
                if active:
                    _, _, key, sign, a, b, offset, fade = active
                    part = self.prop[key]
                    control = gate(t, a - fade, a, b, b + fade)
                    approach = gate(t, a - fade - 0.76, a - 0.08, b + 0.08, b + fade + 0.73)
                    release = 1 - control
                    M = approach[:, None]
                    A = unit(A * (1 - M) + np.cross(part[:, 4:7], part[:, 7:10]) * sign * M)
                    B = unit(B * (1 - M) + part[:, 4:7] * M)
                    U = unit(U * (1 - M) + part[:, 7:10] * M)
                    target = (
                        part[:, 1:4]
                        + A * (release * 0.062 + offset)[:, None]
                        + U * (release * 0.031)[:, None]
                    )
                    C = C * (1 - M) + M * target
                    op = np.minimum(1, release * 3) * (0.69 + 0.31 * approach)
                    self.hold[(t >= a) & (t <= b), i, f] = list(self.prop).index(key)

                def pt(x, y, z):
                    return (
                        C
                        + A * np.asarray(x)[..., None]
                        + B * np.asarray(y)[..., None]
                        + U * np.asarray(z)[..., None]
                    )

                I[:, 0] = pt(0.120, 0.068, 0.020 if self.action not in ("offer", "drink") else 0.035)
                I[:, 1] = pt(0.083, 0.018, 0.001)
                I[:, 2] = A
                I[:, 3] = B
                I[:, 4] = U
                for k in range(5):
                    if k == 0:
                        seq = [
                            (0.092, 0.041, 0.011),
                            (0.067, 0.055, 0.021),
                            (0.04, 0.055, 0.02),
                            (0.017, 0.05265, 0.014),
                        ]
                    else:
                        z = (2.5 - k) * 0.0156
                        diff = [0, 0, -0.001, 0.002, 0.008][k]
                        seq = [
                            (0.068, -0.011, z),
                            (0.055 + diff, -0.024, z),
                            (0.036 + diff, -0.044, z),
                            (0.014 + 0.128 * diff, -0.05275, z - 0.001),
                        ]
                    for r, (u, v, w) in enumerate(seq):
                        I[:, 5 + 4 * k + r] = pt(
                            u + op * (r * 0.012 + 0.002),
                            v + op * r * (0.005 if k == 0 else -0.006),
                            w * (1 + 0.31 * op),
                        )
                if self.mode == 4 and i == 1 and f == 0:
                    M = self.open[:, None, None]
                    dst = I.copy()
                    dst[:, 0] = self.receive + [0.108, 0.045, 0]
                    dst[:, 1] = self.receive + [0.029, 0.009, 0]
                    dst[:, 2:5] = [X, -Z, Y]
                    for k in range(5):
                        for r in range(4):
                            dst[:, 5 + 4 * k + r] = self.receive + (
                                [0.04 - 0.029 * r, -0.034 - 0.018 * r, 0.007 * r]
                                if k == 0
                                else [-0.009 - 0.024 * r, 0.019 * (k - 2.5) - 0.007 * r, 0.003 * r]
                            )
                    I[:, :2] = I[:, :2] * (1 - M) + dst[:, :2] * M
                    I[:, 5:] = I[:, 5:] * (1 - M) + dst[:, 5:] * M
                    I[:, 2] = unit(I[:, 2] * (1 - M[:, 0]) + dst[:, 2] * M[:, 0])
                    I[:, 3] = unit(I[:, 3] * (1 - M[:, 0]) + dst[:, 3] * M[:, 0])
                    I[:, 4] = unit(np.cross(I[:, 2], I[:, 3]))

    def bones(self):
        t = self.t
        self.elbows = np.empty((len(t), self.n, 2, 3))
        for i, (x, y, turn) in enumerate(self.places):
            for f, s in enumerate((-1, 1)):
                shoulder = self.j[:, i, 7 + f]
                wrist = self.j[:, i, 16 + 25 * f]
                v = wrist - shoulder
                d = np.linalg.norm(v, axis=1)[:, None]
                a, b = 0.31, 0.271
                n = unit(v)
                cut = (a * a - b * b + d * d) / (2 * d)
                mid = shoulder + n * cut
                radius = np.sqrt(np.maximum(a * a - cut * cut, 0))
                elbow = self.swivel(i, f, turn, mid, n, radius)
                if self.mode == 0 and f == 1:
                    elbow = vec(x, y, 0) + rot(turn, vec(0.301, -0.075, 0.074)) + t[:, None] * 0
                else:
                    self.limits.append((i, "RL"[f], d.max(), t[d.argmax()], d.min()))
                self.elbows[:, i, f] = elbow
        self.j = np.concatenate([self.j, self.elbows], axis=2)
        self.obj = np.stack(list(self.prop.values()), axis=1)

    def contacts(self):
        for i, s, k, sign, a, b, *etc in self.catches:
            yield i, "RL"[s], k, int(np.ceil(a * self.fps)), min(len(self.t) - 1, int(b * self.fps))

    def swivel(self, i, f, turn, mid, n, radius):
        # Choose a reachable elbow on each circle. Penalize crossing the table, the
        # garment or the neighbour's place. Transport the swivel between poses.
        s = 2 * f - 1
        org = np.r_[self.places[i, :2], 0]
        target = vec(0.281 * s, -0.038, self.h + 0.022)
        if self.mode == 4:
            target = vec(0.292 * s, -0.11, 0.452 if i == 0 else 0.791)
        aim = org + rot(turn, target)
        e1 = np.empty_like(n)
        e1[0] = unit(np.cross(n[0], X if abs(n[0, 0]) < 0.84 else Z))
        for j in range(1, len(n)):
            v = e1[j - 1]
            e1[j] = unit(v - np.dot(v, n[j]) * (n[j] + n[j - 1]) / (1 + np.dot(n[j - 1], n[j])))
        e2 = np.cross(n, e1)
        ang = np.arange(120) * (np.pi / 60)
        pos = mid[:, None, :] + radius[:, None, :] * (
            e1[:, None, :] * np.cos(ang)[None, :, None] + e2[:, None, :] * np.sin(ang)[None, :, None]
        )
        P = rot(-turn, pos - org)
        x, y, z = P.transpose(2, 0, 1)
        cost = np.sum((pos - aim) ** 2, axis=2)

        def bad(d, weight):
            nonlocal cost
            cost += weight * np.maximum(0, d) ** 2

        bad(np.abs(x) - (0.354 if self.mode != 0 else 0.414), 18)
        # Ellipse around the moving chest.
        c = rot(-turn, self.j[:, i, 1] - org)
        bad(0.231 - np.hypot(x - c[:, 0, None] * 0.54, 1.24 * (y - c[:, 1, None] * 0.61)), 30)
        bad(-x * s + 0.042, 1.85)
        if self.mode != 4:
            bad(np.minimum(-0.188 - y, self.h + 0.113 - z), 655)
        if self.mode == 4 and i == 0 and f == 1:
            bad(z - (self.j[:, 0, 7, 2, None] + 0.026), 24)
            bad(0.149 - x, 12)
            bad(pos[:, :, 0] + 0.159, 62)
            jug = self.prop["water"]
            v = self.j[:, 0, 41, None, :] - pos
            for offset in [-0.076, 0.008, 0.077]:
                c = jug[:, 1:4] + jug[:, 7:10] * offset
                fraction = np.clip(np.sum((c[:, None] - pos) * v, axis=-1) / (0.271**2), 0, 1)
                bad(0.110 - np.linalg.norm(pos + v * fraction[:, :, None] - c[:, None], axis=2), 166)
            bad(-pos[:, :, 1] - 0.146, 2.7)

            bad(0.196 - np.linalg.norm(pos - self.j[:, 0, 2, None, :], axis=2), 11)
        if self.mode == 4 and i == 1 and f == 0:
            bad(0.15 - pos[:, :, 0], 22)
            bad(0.734 - z, 0.3)
        bad(0.055 - z, 80)
        # Time continuity. Wrap angular index at zero.
        K = 10
        q = np.arange(-K, K + 1)
        near = (np.arange(len(ang))[:, None] + q) % len(ang)
        penalty = (0.155 if i == 0 and self.mode == 4 else 0.032) * q * q * (self.fps / 24) ** 2
        prev = cost[0]
        indices = []
        for row in cost[1:]:
            a = prev[near] + penalty
            choice = a.argmin(1)
            indices.append(q[choice])
            prev = row + a.min(1)
        track = [prev.argmin()]
        for I in reversed(indices):
            track.append((track[-1] + I[track[-1]]) % len(ang))
        angle = np.unwrap(ang[track[::-1]])
        r = round((0.514 if i == 0 and self.mode == 4 else 0.37) * self.fps)
        kernel = np.hanning(2 * r + 1)
        theta = np.convolve(np.pad(angle, r, mode="edge"), kernel / kernel.sum(), mode="valid")[:, None]
        return mid + radius * (np.cos(theta) * e1 + np.sin(theta) * e2)

    def carpus(self):
        # Use the first solution as a pole for the wrist. Bend the base of the
        # palm towards the forearm while leaving the grasping fingers fixed.
        for i, f, key, side, a, b, *_ in self.catches:
            hand = self.j[:, i, 16 + 25 * f : 41 + 25 * f]
            wrist = hand[:, 0]
            palm = hand[:, 1]
            e = self.elbows[:, i, f]
            old = wrist - palm
            u = unit(old)
            v = unit(e - palm)
            d = np.sum(u * v, axis=-1)
            theta = np.arccos(np.clip(d, -1, 1))
            bend = np.minimum(np.maximum(theta - 0.698, 0) * 0.937, 1.336)
            w = unit(v - u * d[:, None])
            z = u * np.cos(bend[:, None]) + w * np.sin(bend[:, None])
            wrist[:] = palm + z * np.linalg.norm(old, axis=1)[:, None]


def ground(x, y):
    return 0.0
