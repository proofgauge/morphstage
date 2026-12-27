from dataclasses import dataclass

import numpy as np
from numpy import pi, sin

from kin import B, I, V, parents, unit


@dataclass(frozen=True)
class Person:
    height: float = 1.708
    coat: str = "305867"
    profile: str = "man"
    bones: tuple | None = None


@dataclass(frozen=True)
class Place:
    desk: float = 0.766
    seat: float = 0.441
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    heading: float = 0.0


PEOPLE = {
    "man": Person(),
    "tall": Person(1.886, "344762", "tall"),
    "woman": Person(1.575, "864838", "woman"),
    "elder": Person(1.64, "785338", "elder"),
}
ACTIONS = {
    "rise": ("杖で立つ", "cane"),
    "read": ("本を持ち上げて顔を上げる", "book"),
    "drape": ("椅子に外套をかける", "cloak"),
    "underline": ("下線を引く", "pen"),
    "write": ("字を書く", "pen"),
    "dip": ("インクをつける", "pen"),
    "mend": ("膝の網を繕う", "net"),
    "wake": ("横向きになって起きる", "bed"),
    "bow": ("立ってから深く伏せて戻る", "floor"),
    "walk": ("歩く", "none"),
    "welcome": ("戸を開けて招く", "door"),
    "choose": ("果実をつまむ", "fruit"),
    "sort": ("金貨を見せる", "coin"),
    "bring": ("杯を掲げる", "cup"),
}


PERSON = Person()
ROOM = Place()


class Action:
    def __init__(
        self,
        key,
        person=PERSON,
        prop=None,
        place=ROOM,
        speed=1.0,
        mood="plain",
        fps=24,
        seconds=5,
    ):
        self.key = key
        self.actor = person
        self.place = place
        self.mood = mood
        self.scale = person.height / 1.708
        if not 1.4 <= person.height <= 2.06:
            raise ValueError("height")
        self.prop = ACTIONS[key][1]
        if prop and prop != self.prop:
            raise ValueError("expected " + self.prop)
        if fps != 24 or not 3 <= seconds <= 8 or not 0.65 <= speed <= 1.38:
            raise ValueError("clock")
        self.fps = fps
        self.speed = speed
        self.n = round(seconds * fps / speed)
        self.sec = np.arange(self.n) / fps
        t = np.linspace(0, 1, self.n)
        self.u = (
            t
            + {
                "plain": 0,
                "quick": 0.032 * sin(t * pi),
                "hesitant": 0.024 * sin(2 * t * pi),
                "weary": -0.045 * sin(t * pi),
            }[mood]
        )
        self.seat = place.seat / self.scale
        self.desk = place.desk / self.scale
        self.objects = {}
        self.fabric = {}
        self.shapes = {}
        self.b = B.copy()
        if person.bones is not None:
            lengths = V(person.bones) / self.scale
            if lengths.shape == (64, 3):
                self.b = lengths
            elif lengths.shape == (64,):
                if np.any(lengths[1:] <= 0):
                    raise ValueError("positive lengths in metres")
                for i in range(1, 64):
                    a = parents[i]
                    self.b[i] = self.b[a] + unit(B[i] - B[a]) * lengths[i]
            else:
                raise ValueError("64 lengths or 64x3 bind positions")
            if not np.isfinite(self.b).all():
                raise ValueError("nonfinite bones")

    def vec(self, v):
        return np.broadcast_to(v, (self.n, 3)).copy().astype(float)

    def mat(self, v):
        return np.broadcast_to(v, (self.n, 3, 3)).copy().astype(float)

    def add(self, key, v, r=I):
        self.objects[key] = (self.vec(v), self.mat(r))
