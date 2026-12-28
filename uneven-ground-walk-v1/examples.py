"""Single and paired takes. All times are integer frame indices."""

from dataclasses import dataclass
import numpy as np
from walk import Walk, Person, walk
from ground import Course
from rig import V, UP, ry, rx, Z

CASES = ("climb", "cane", "rock", "help", "trace", "mud")


@dataclass
class Take:
    name: str
    actors: tuple
    offsets: tuple
    count: int
    angle: float
    pitch: float

    def sample(self, f, skin=False):
        if not 0 <= f < self.count:
            raise IndexError(f)
        frames = [actor.pose(f + d) for actor, d in zip(self.actors, self.offsets)]
        if self.name == "help":
            a, b = frames
            joint = (a.p[33] + b.p[9]) * 0.5 + V([0.0, -0.328, 0.254])
            for actor, frame, s in zip(self.actors, frames, (1, -1)):
                grip = ry(s * 0.124) @ rx(-1.22)
                wrist = joint - grip @ V([s * 0.003, -0.078, 0.0]) * actor.w.scale
                actor.arm(frame, s, wrist, grip, (0.48, 0.4))
        if skin:
            for actor, frame, d in zip(self.actors, frames, self.offsets):
                actor.finish(frame, f + d)
            if self.name == "help":
                # Two soft palms meet at a common plane. Only the web of
                # the hand is compressed; arm lengths stay unchanged.
                for actor, frame, s in zip(self.actors, frames, (1, -1)):
                    ix = actor.w.hands[s].dst
                    dx = (frame.skin[ix, 0] - joint[0]) * s
                    frame.skin[ix, 0] -= (
                        s * np.logaddexp(0.0, (dx + 0.0002) * 900) / 900
                    )
        return frames


def take(name):
    lane = Course.pitch
    if name == "climb":
        g = Course("up")
        at = lane * 4
        gate = (Z * at, Z, g(0, at) + 1.604)
        actor = Walk(
            g, [(0, 0), (0, lane * 7)], Person(23, 1.77, 71, "man", 6), gate=gate
        )
        camera = (0.691, 0.217)
    elif name == "cane":
        actor = walk("down", 5, Person(76, 1.56, 58, "woman", 0, True))
        camera = (-1.06, 0.194)
    elif name == "rock":
        actor = walk("rock", 5, Person(38, 1.72, 68, "man"))
        camera = (0.346, 0.261)
    elif name == "help":
        g = Course("stone")

        def line(x):
            return [(x, 0), (x + 0.082, 1.37), (x, 3.16)]

        b = Walk(g, line(0.387), Person(65, 1.587, 55, "woman"))
        a = Walk(
            g,
            line(-0.387),
            Person(35, 1.784, 77, "man"),
            marks=b.marks,
            schedule=b.schedule,
        )
        return Take(name, (a, b), (0, 0), a.frames, -0.573, 0.204)
    elif name == "trace":
        g = Course("sand")
        line = [(0, 0), (0.109, 2.11), (-0.065, 4.27)]
        a = Walk(g, line, Person(34, 1.717, 73, "man", 5))
        b = Walk(
            g, line, Person(45, 1.717, 64, "woman"), marks=a.marks, schedule=a.schedule
        )
        delay = a.ends[3]
        return Take(name, (a, b), (delay, 0), a.frames - delay, 1.223, 0.283)
    elif name == "mud":
        actor = Walk(
            Course("mud"),
            [(0, 0), (0.18, 1.41), (0.092, 2.98)],
            Person(49, 1.84, 91, "man", 14),
        )
        camera = (0.994, 0.202)
    else:
        raise KeyError(name)
    return Take(name, (actor,), (0,), actor.frames, *camera)
