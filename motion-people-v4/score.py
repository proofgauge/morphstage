"""A clip owns time, a stance, and a world transform. All distances here are
in reference-body metres. Duration is quantized once on the 24 Hz clock.
"""

from dataclasses import dataclass
from math import cos, sin, pi
import numpy as np
from rig import V, Z, X, ry, ramp, smooth, mix

FPS = 24
SEATS = {"chair": 0.44, "stone": 0.309, "ground": 0.0}
DESK = ("write", "page", "unroll")
TRAVEL = ("walk", "run", "gate", "jar", "cane", "lead", "assist")
GAITS = ("walk", "cane", "load", "hurry", "turn")
PROPS = ("cane", "scroll", "book", "lamp", "jar", "cloth", "bread")
EXCHANGE = ("hold", "give", "receive")
ACTIONS = (
    "wait",
    "stand",
    "jar_rest",
    "stop",
    *GAITS,
    "run",
    "gate",
    "jar",
    "lead",
    "assist",
    "knead",
    "wrap",
    "lift",
    "handshake",
    "hug",
    "shoulder",
    "water",
    "sit",
    "rise",
    "kneel",
    "pray",
    "bow",
    "getup",
    *DESK,
    *EXCHANGE,
    "talk",
    "listen",
    "lookback",
    "distance",
    "lookup",
)


@dataclass
class Step:
    side: int
    start: np.ndarray
    end: np.ndarray
    yaw: float
    finish: float


class Walk:
    """Contact schedule in world coordinates. A planted shoe never follows
    the root. A turn uses alternating footprints on an arc.
    """

    def __init__(self, actor, kind, duration, angle, at, yaw, feet):
        self.kind = kind
        old = max(actor.old, float(kind == "cane"))
        self.old = old
        self.step_time = {"cane": 0.73, "load": 0.64, "hurry": 0.395, "turn": 0.51}.get(
            kind, 0.53
        ) + 0.082 * old
        n = max(2, round((duration - 0.45) / self.step_time))
        if kind == "stop":
            n = max(5, n)
        if abs(angle) > n * 0.49:
            raise ValueError("Allow more time for the turn")
        self.T = duration
        self.dt = (duration - 0.42) / n
        # Indoor stride factor applied equally to the two published means.
        stride = mix(0.706, 0.668, old) * 0.704
        stride *= {"hurry": 1.016, "load": 0.83, "cane": 0.70, "turn": 0.57}.get(
            kind, 1.0
        )
        stride *= 1 - 0.065 * actor.bulk
        self.start = at
        self.first = feet.copy()
        self.yaw = yaw
        self.steps = []
        self.centers = [at]
        self.angles = [yaw]
        self.support = [feet.copy()]
        side = -1 if angle < 0 else 1
        for k in range(n):
            d = (
                0.0
                if kind == "stop"
                else (
                    stride * (0.73 if k == 0 or k == n - 2 else 1.0)
                    if k < n - 1
                    else 0.0
                )
            )
            head = self.yaw + angle * min(1, (k + 1) / (n - 1))
            at = at + d * ry(0.5 * (head + yaw)) @ Z
            target = at + ry(head) @ V([0.121 * side, 0.0, -0.028])
            origin, prev = feet[side]
            self.steps.append(Step(side, origin, target, prev, head))
            feet = {**feet, side: (target, head)}
            self.centers.append(at)
            self.angles.append(head)
            self.support.append(feet)
            yaw, side = head, -side
        self.end, self.final, self.feet = at, yaw, feet

    def sample(self, t):
        n = len(self.steps)
        phase = np.clip((t - 0.19) / self.dt, 0.0, float(n))
        k = min(int(phase), n - 1)
        u = phase - k
        step = self.steps[k]
        side = step.side

        # Cubic Hermite root trajectory through double support midpoints.
        def mid(i):
            return (self.centers[max(0, i - 1)] + self.centers[i]) * 0.5

        a, b = mid(k), mid(k + 1)
        m0 = (b - mid(k - 1)) * 0.5 if k else 0.0
        m1 = (mid(k + 2) - a) * 0.5 if k < n - 1 else 0.0
        center = mix(a, b, smooth(u)) + u * (1 - u) * ((1 - u) * m0 - u * m1)
        head = mix(self.angles[k], self.angles[k + 1], smooth(u))
        planted = self.support[k].copy()
        flight = ramp(0.074, 0.955, u)
        pos = mix(step.start, step.end, flight)
        orient = mix(step.yaw, step.finish, flight)
        lift = sin(pi * u) ** 1.65
        pos = pos + ry(orient) @ X * (side * sin(pi * flight) * 0.018)
        planted[side] = (pos, orient)
        gait = ramp(0, 0.86, phase) * ramp(n, n - 0.86, phase)
        s = side * cos(pi * u)
        travel = (0.062 * mix(1, 57.84 / 67.63, self.old)) * (
            0.8 if self.kind == "cane" else 1.0
        )
        angle = (0.18 * sin(2 * pi * flight) + 0.115 * sin(pi * flight)) * mix(
            1, 0.81, self.old
        )
        foot = {j: (pt, y, 0.0, 0.0) for j, (pt, y) in planted.items()}
        foot[side] = (pos, orient, angle, travel * lift)
        arm = mix(53.4, 35.7, self.old) * pi / 360
        if self.kind == "hurry":
            arm = mix(64.6, 53.9, self.old) * pi / 360
        if self.kind == "stop":
            arm *= 0.19
            gait *= 0.6
        return (
            center,
            head,
            foot,
            gait,
            side * sin(pi * u),
            s * gait * arm,
            s * gait * mix(6.71, 4.44, self.old) * pi / 360,
        )


@dataclass
class Clip:
    name: str
    first: int
    length: int
    position: np.ndarray
    yaw: float
    feet: dict
    before: str
    after: str
    walk: Walk | None = None


class Score:
    def __init__(
        self,
        actor,
        plan,
        seat="chair",
        prop="scroll",
        turn=70,
        target=(0.45, 1.56, 1.6),
        speed=None,
        gesture=None,
    ):
        self.gesture = gesture
        self.stoop = 0.0
        self.hem = False
        self.wait = (actor.seed - 4) % 6
        self.partner = None
        self.actor, self.seat, self.prop = actor, seat, prop
        self.target = V(target) / actor.scale
        self.chair = SEATS[seat] * (1 - 0.151 * actor.young)
        self.clips = []
        self.frames = 0
        self.supports = []
        state = "up"
        yaw = 0.0
        at = np.zeros(3)
        feet = {s: (V([s * 0.121, 0.0, -0.028]), yaw) for s in (-1, 1)}
        for pos, (name, seconds) in enumerate(plan):
            count = round(seconds * FPS)
            if name not in ACTIONS or count < 12:
                raise ValueError(f"Unknown action or too short: {name} {seconds}")
            if not self.frames:
                if name in (*DESK, "rise"):
                    state = "seat"
                if name in ("pray", "getup"):
                    state = "knee"
            end = state
            if name in GAITS and state != "up":
                raise ValueError("Stand before walking")
            if name in DESK and state != "seat":
                raise ValueError("Sit before using the desk")
            if name == "sit":
                end = "seat"
            if name == "kneel":
                end = "knee"
            if name in ("rise", "getup", "stand"):
                end = "up"
            if state != end and count < 32:
                raise ValueError("Allow at least 32 frames for a support change")
            clip = Clip(name, self.frames, count, at, yaw, feet, state, end)
            if (
                "seat" in (state, end)
                and self.chair
                and (not self.supports or not np.array_equal(self.supports[-1][0], at))
            ):
                self.supports.append((at, yaw))
            pivot = (
                name == "stop"
                and pos > 0
                and plan[pos - 1][0] in GAITS
                and pos + 1 < len(plan)
                and plan[pos + 1][0] == "sit"
            )
            if pivot and seconds < 2.2:
                raise ValueError("Allow 2.2 s to turn alongside the chair")
            if name in TRAVEL and len(plan) == 1:
                from stride import Travel

                clip.walk = Travel(actor, name, speed)
            elif name in TRAVEL and name not in GAITS:
                raise ValueError("Use one travelling action per track")
            elif name in GAITS or pivot:
                angle = pi / 2 if pivot else turn * pi / 180 if name == "turn" else 0.0
                clip.walk = Walk(actor, name, (count - 1) / FPS, angle, at, yaw, feet)
                at, yaw, feet = clip.walk.end, clip.walk.final, clip.walk.feet
            self.clips.append(clip)
            state = end
            self.frames += count

    def __iter__(self):
        from pose import pose

        for clip in self.clips:
            for j in range(clip.length):
                yield pose(self, clip, j)

    @property
    def furniture(self):
        # Two seat corners and the local yaw, in output metres.
        return [
            (p * self.actor.scale, angle, self.chair * self.actor.scale)
            for p, angle in self.supports
        ]
