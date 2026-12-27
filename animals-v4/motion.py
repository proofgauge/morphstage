"""Analytic stance and swing, clamped anatomical joints in withers-height units."""

from shapes import *
from dataclasses import dataclass


@dataclass
class Spec:
    name: str
    height: float
    stride: float
    front: float
    rear: float
    span: float
    hip: float
    shoulder: float
    neck: tuple
    poll: tuple
    pitch: float
    toe: float
    vertebrae: tuple
    duty: tuple = (0.589, 0.619)
    young: bool = False
    sink: float = 0.386
    feed: float = 2.056
    rate: float = 0.241
    condition: float = 1.0
    old: bool = False
    ram: bool = False

    @property
    def tip(self):
        return 0.064 if self.name == "lion" else 0.0415 * (1.215 if self.young else 1)


def stride(s, speed):
    # Empirical effective hip heights, calibrated separately from the visible joints.
    h = (
        s.height
        * dict(
            sheep=0.805,
            donkey=0.816,
            lion=0.785,
            goat=0.8,
            camel=0.849,
            cow=0.778,
            horse=0.825,
        )[s.name]
    )
    if s.name == "sheep":
        # Reference distance in metres, scaled by the same speed and height powers.
        return (
            0.690
            * (speed / 0.9) ** (1 / 1.67)
            * (s.height / 0.65) ** (1.17 / 1.67)
            / s.height
        )
    return (
        (0.80 if getattr(s, "pack", False) else 1.0)
        * (speed * h**1.17 / (0.25 * 9.81**0.5)) ** (1 / 1.67)
        / s.height
    )


def chain(root, ankle, s, fo, lift, fold, lead=0):
    # Two analytic triangles. The hock can fold further than the carpus.
    line = root - ankle
    dist = np.linalg.norm(line)
    leg = (s.shoulder if fo else s.hip) - s.toe - 0.035
    total = leg + (0.069 if fo else 0.121)
    a, b, c = V([0.301, 0.381, 0.318] if fo else [0.321, 0.364, 0.315]) * total
    assert 0.01 < dist < total, (s.name, dist, total)
    unitv = line / dist
    cross = unit(np.cross([0, 1, 0], unitv))
    angle = (
        (-0.018 if fo else -0.385)
        + (lift * (4 if fo else -4.1))
        + fold * (1.52 if fo else -1.5)
    )
    angle += lead * (0.36 if fo else 0.061) if s.name in ("sheep", "donkey") else lead
    angle -= fold * np.arctan2(line[0], line[2])
    # Limit shin angle to the annulus reachable by the two proximal bones.
    cap = np.arccos(
        np.clip((dist**2 + c * c - ((a + b) * 0.9999) ** 2) / (2 * c * dist), -1.0, 1.0)
    )
    angle = (
        (cap * np.tanh(angle / max(0.001, cap)))
        if s.name in ("sheep", "donkey") and not fold
        else np.clip(angle, -cap, cap)
    )
    joint = ankle + c * (cos(angle) * unitv + sin(angle) * cross)
    delta = joint - root
    size = np.linalg.norm(delta)
    along = (size * size + a * a - b * b) / (2 * size)
    assert abs(along) <= a, (s.name, along, a)
    perp = unit(np.cross([0, 1, 0], delta))
    elbow = (
        root
        + along / size * delta
        + (1 if fo else -1) * np.sqrt(a * a - along**2) * perp
    )
    return elbow, joint


def sheep(age, weight):
    lamb = age < 1
    h = (0.449 if lamb else 0.65) * (weight / (19 if lamb else 55)) ** 0.26
    return Spec(
        "sheep",
        h,
        1.287,
        0.394,
        -0.414,
        0.128,
        0.762,
        0.744,
        (0.386, 0, 0.757),
        (0.691, 0, 1.099),
        0.646,
        0.063,
        (7, 13, 6, 4, 17),
        young=lamb,
        condition=1 if lamb else np.clip((weight / 55) ** 0.57, 0.72, 1.26),
        old=age >= 8,
        sink=0.437 if lamb else 0.386,
    )


def ramp(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def progression(s, t, gait, speed, seconds):
    if gait not in ("walk", "low", "stop"):
        return 0.0, 0.0
    if gait == "stop":
        start = seconds * 0.355
        period = seconds * 0.46
        u = max(0, min(1, (t - start) / period))
        return (min(t, start) + period * (u - 0.5 * u * u)) * speed / s.height, 1 - u
    return t * speed / s.height, 1.0


def pose(s, t, gait="walk", speed=1.1, seconds=4, offset=0, launch=1.0):
    x, velocity = progression(s, t, gait, speed, seconds)
    step_length = stride(s, speed)
    phase = x / step_length + offset
    ph = phase * 2 * pi
    active = gait in ("walk", "low", "stop")
    u = t / max(0.001, seconds)
    fold = (
        ramp((u - 0.067) * 1.37)
        if gait in ("lie", "sit")
        else (1 - ramp((u - 0.096) * 1.36) if gait == "rise" else 0.0)
    )
    sit = gait == "sit"
    graze = (
        (ramp(u * 4.4) * (1 - 0.73 * ramp((u - 0.81) * 5))) if gait == "graze" else 0.0
    )
    look = sin(pi * ramp(u)) if gait == "turn" else 0.0
    roar = sin(pi * ramp(u)) if gait == "roar" else 0.0
    low = 0.121 if gait == "low" else 0.0
    bob = (0.013 * sin(2 * ph - 0.65) * velocity if active else 0) + 0.003 * sin(
        2.88 * t
    )
    lower = (0.299 if sit else s.sink) * fold + low
    center = V([x, velocity * 0.019 * sin(ph + 0.44), bob - lower])
    tilt = ry(-0.393 * fold if sit else 0.024 * cos(2 * ph + 0.23) * velocity)

    refined = s.name in ("sheep", "donkey")
    beat = 2 * (ph - 2 * pi * s.rate)
    lag = 2 * pi * 0.10 * speed / (step_length * s.height)
    sway = 0.0087 * sin(ph - 0.41) * velocity
    if refined and active:
        # Two vertical pulses and one lateral weight transfer per stride.
        center[1] = sway
        center[2] = -0.0081 * cos(beat - 0.28) * velocity - lower
        tilt = ry(0.0051 * sin(beat - 0.3) * velocity)
    cargo = center.copy()
    roll = 0.0
    if refined and active:
        cargo[1] = 0.0127 * sin(ph - 0.41 - lag) * velocity
        cargo[2] = -0.0094 * cos(beat - 0.28 - 2 * lag) * velocity - lower
        roll = 0.036 * sin(ph - 0.41 - lag) * velocity

    # Pack movement follows the back after 80 ms. The height of the
    # attachment point is reduced by twelve millimetres under load.
    pulse = 0.0
    compression = 0.0
    if getattr(s, "pack", False):
        compression = 0.012 / s.height
        center[2] -= compression * 0.35
        cargo = center.copy()
        cargo[2] -= compression
        if active:
            delay = 0.080
            delay_angle = 4 * pi * delay * speed / (step_length * s.height)
            center[2] = -0.0098 * cos(beat - 0.28) * velocity - compression * 0.35
            tilt = ry(0.012 * sin(beat - 0.3) * velocity)
            pulse = -0.010 * cos(beat - 0.28 - delay_angle) * velocity / s.height
            cargo[2] = center[2] - compression + pulse
            cargo[1] = 0.0127 * sin(ph - 0.41 - lag) * velocity
            roll = 0.019 * sin(ph - 0.41 - delay_angle / 2) * velocity

    def trunk(q):
        return tilt @ V(q) + center

    legs = {}
    rolls = {}
    toe_points = {}
    # Sequential lateral walk: hind, fore on same side, opposite hind, opposite fore.
    for fo, side, touch, label in [
        (0, 1, 0, "LH"),
        (1, 1, s.rate, "LF"),
        (0, -1, 0.5, "RH"),
        (1, -1, s.rate + 0.5, "RF"),
    ]:
        duty = s.duty[0 if fo else 1]
        cx = s.front if fo else s.rear
        cycle = (phase - touch) % 1
        angle = 0
        lead = 0.0
        if active:
            if cycle < duty:
                angle = 0.41 * ramp((cycle - duty + 0.125) / 0.125)
                fx = step_length * (0.5 * duty - cycle)
                lift = 0.0
            else:
                q = (cycle - duty) / (1 - duty)
                # The departing forefoot clears the track before the hind foot advances.
                timing = {
                    "donkey": 0.084,
                    "sheep": 0.103,
                    "lion": 0.096,
                    "camel": 0.008,
                }.get(s.name, 0.08)
                w = q + (timing if fo else -timing) * sin(q * pi)
                fx = step_length * (0.5 * duty - cycle + w - sin(w * 2 * pi) / (2 * pi))
                lift = (
                    (0.065 if s.name == "lion" else 0.055)
                    * sin(q * pi) ** 2
                    * ramp(velocity * 2.7)
                )
                angle = 0.41 * (1 - ramp(q * 1.65))
                if refined and fo:
                    # Start folding while the toe is still trailing.
                    lead = 0.56 * sin(pi * min(1, q / 0.493)) ** 2
                    angle += 0.22 * sin(pi * min(1, q / 0.56)) ** 2
        if launch < 1:
            lift *= launch
            angle *= launch
            lead *= launch
        if active and refined and not fo:
            push = ramp((cycle - duty + 0.24) / 0.22) * (
                1 - ramp((cycle - duty) / 0.117)
            )
            lead = 0.456 * push
        if not active:
            fx = (0.036 if fo else -0.02) * side
            lift = 0
        tuck = fold * (1 - int(fo and sit))
        # Fold a pair in sequence. The hoof lifts before changing position.
        start = (0.012 if fo else 0.467) + (0.152 if side < 0 else 0)
        step = ramp((tuck - start) / 0.365)
        fx += (0.208 if not fo else -0.168) * step
        if 0 < step < 1:
            lift = 0.053 * sin(pi * step) ** 2
        spacing = (
            (0.064 if fo else -0.064)
            if s.name in ("donkey", "horse") and active
            else 0.0
        )
        base = V([x + cx + fx + spacing, s.span * side, lift])
        rot = ry(angle)
        rolls[label] = rot
        toe_points[label] = base + [s.tip, 0, 0]
        glide = (
            fx * (0.268 if fo else 0.111)
            if s.name == "donkey"
            else fx * (0.299 if fo else 0.174)
        )
        load = 0.016 * max(0, sin(pi * cycle / duty)) if cycle < duty and active else 0
        if s.name == "lion" and not fo:
            glide *= 0.396
        root = trunk(
            (
                cx + glide + (0.023 if fo else 0),
                side * s.span * 0.761,
                (s.shoulder if fo else s.hip) - load,
            )
        )
        if fo and s.name == "lion" and active:
            root[2] += 0.034 * sin(2 * pi * cycle - 0.44)
        if s.name == "donkey" and not fo:
            root[0] += 0.011
        # Sliding scapulae and pelvic rotation let the trunk follow a long stride.
        # Shift the shoulder/hip in its socket, never resize the bones.
        if active:
            reach = base[0] - 0.035 - root[0]
            if refined:
                if fo:
                    root[0] = (
                        trunk([cx + 0.014, 0, 0])[0] + 0.289 * fx + 0.105 * spacing
                    )
                else:
                    root[0] += 0.151 * reach
            else:
                root[0] += 0.214 * reach
        blade = root + tilt @ [
            -0.111 if fo else -0.035,
            -side * 0.015,
            0.218 if fo else 0.16,
        ]
        if refined and active:
            # Rotate about the shoulder instead of translating the top of the blade.
            blade = root + tilt @ ry(-0.84 * fx) @ [
                -0.111 if fo else -0.035,
                -side * 0.015,
                0.218 if fo else 0.16,
            ]
        ankle = toe_points[label] + rot @ [-0.035 - s.tip, 0, s.toe + 0.035]
        elbow, joint = chain(root, ankle, s, fo, lift, tuck, lead)
        legs[label] = (base, blade, root, elbow, joint, ankle, lift == 0)
    neck = trunk(s.neck)
    rel = V(s.poll) - s.neck
    yaw = 1.26 * look + 0.029 * sin(3.7 * t)
    theta = (
        s.feed * graze
        + 0.48 * low
        - 0.464 * roar
        + 0.019 * sin(2 * ph + 0.3) * velocity
    )
    if refined and active:
        theta = (
            (
                0.034
                if s.name == "sheep"
                else 0.116 if getattr(s, "pack", False) else 0.081
            )
            * cos(beat)
            * velocity
        )
    up = ramp(2 * u) if gait == "headup" else 0.0
    theta += 0.202 * s.old * (1 - graze) - 0.32 * up
    poll = neck + rz(yaw) @ ry(theta) @ rel
    if graze > 0:
        poll[2] -= graze * (0.022 + 0.004 * sin(11 * t))
    angle = (
        s.pitch
        - 0.35 * up
        + 0.082 * s.old
        + 0.723 * graze
        + 0.137 * low
        - 0.747 * roar
        + 0.039 * cos(2 * ph) * velocity
        + 0.011 * sin(5 * t)
    )
    if refined and active:
        angle -= 0.039 * cos(2 * ph) * velocity
        angle += (0.022 if s.name == "sheep" else 0.051) * cos(beat - 0.073) * velocity
    return dict(
        cargo=cargo,
        cargo_roll=roll,
        compression=compression,
        pulse=pulse,
        stride=step_length,
        rolls=rolls,
        tips=toe_points,
        center=center,
        tilt=tilt,
        legs=legs,
        neck=neck,
        poll=poll,
        head=rz(yaw) @ ry(angle),
        pitch=angle,
        yaw=yaw,
        roar=roar,
        graze=graze,
        phase=ph,
        fold=fold,
        travel=x,
    )


SEAT = V([0.027, 0, 1.046])


def donkey(age, weight):
    h = 1.152 * (weight / 185) ** 0.26
    return Spec(
        "donkey",
        h,
        1.095,
        0.357,
        -0.377,
        0.105,
        0.795,
        0.749,
        (0.328, 0, 0.783),
        (0.625, 0, 1.137),
        0.828,
        0.062,
        (7, 18, 5, 5, 18),
        duty=(0.641, 0.635),
        sink=0.456,
        feed=1.773,
        rate=0.237,
    )


def lion(age, weight, female):
    h = (1.009 if female else 1.106) * (weight / (125 if female else 184)) ** 0.269
    return Spec(
        "lion",
        h,
        1.438,
        0.423,
        -0.492,
        0.137,
        0.746,
        0.694,
        (0.367, 0, 0.804),
        (0.796, 0, 1.005),
        0.244,
        0.078,
        (7, 13, 7, 3, 25),
        duty=(0.641, 0.616),
        sink=0.408,
        rate=0.178,
    )
