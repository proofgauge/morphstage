"""World-space feet, two-link solves, gaze leads, independent hand targets."""

from dataclasses import dataclass
from math import cos, sin, sqrt, pi, atan2
import numpy as np
from rig import SIDES, UP, X, Z, V, align, unit, rx, ry, rz, mix, ramp, curve
from grips import fit, GRIP
from cues import arms, supports, ink, shift, phrase
from stride import Travel
from score import DESK, EXCHANGE, FPS


@dataclass
class Frame:
    body: np.ndarray
    joints: np.ndarray
    feet: np.ndarray
    origin: np.ndarray
    yaw: float
    name: str
    prop: str
    object_pos: np.ndarray
    object_rot: np.ndarray
    time: float
    progress: float
    activity: float
    hem: bool = False


def solve(w, p, r, j, target, pole, base):
    a, b = np.diff(w.b[j : j + 3], axis=0)
    d = target - p[j]
    L = np.linalg.norm(d)
    n = d / L
    c = min(L, np.linalg.norm(a) + np.linalg.norm(b) - 0.0006)
    s = (a @ a - b @ b + c * c) / (2 * c)
    h = sqrt(max(0.0, a @ a - s * s))
    p[j + 1] = p[j] + s * n + h * unit(pole - n * (pole @ n))
    p[j + 2] = p[j] + c * n
    for k, v in ((j, a), (j + 1, b)):
        r[k] = align(base @ v, p[k + 1] - p[k]) @ base


def support(w, clip, t, score, foot):
    """Move feet in two separate unloaded intervals, then settle on support."""

    def amount(key, progress):
        return mix(float(clip.before == key), float(clip.after == key), progress)

    q = ramp(0.075, 0.88, t)
    sit, knee = amount("seat", q), amount("knee", q)
    if clip.name in ("sit", "rise") and score.seat == "chair":
        sit = ramp(0.283, 0.758, t if clip.name == "sit" else 1 - t)
    floor = sit if score.seat == "ground" else 0.0
    for side in (-1, 1):
        delay = 0.405 if side > 0 else 0
        v, heading, tilt, lift = foot[side]

        def timing(key):
            h = ramp(0.028 + delay, 0.42 + delay, t if clip.after == key else 1 - t)
            if clip.before == clip.after:
                return float(clip.before == key)
            return h if key in (clip.before, clip.after) else 0.0

        a = timing("knee")
        b = timing("seat") if score.seat == "ground" else 0.0
        offset = V([side * (0.041 * a + 0.045 * b), 0.0, -0.404 * a + 0.22 * b])
        foot[side] = (
            v + ry(heading) @ offset,
            heading,
            tilt + 2.26 * a - 0.24 * b,
            lift + 0.046 * sin(pi * a) ** 0.72 + 0.037 * sin(pi * b) ** 0.77,
        )
    return sit, knee, floor


def hand_task(name, side, prop, t, u, h, seat_y, old, seed):
    """Wrist target, palm pitch/yaw/roll, finger flexion and thumb opposition."""
    s = side
    wrist = V([s * 0.271, 0.234, 0.302])
    pitch, yaw, roll, curl, opp = 1.34, 0.0, 0.0, 0.23, 0.18
    if name in ("pray", "bow"):
        wrist = V([s * 0.050, 0.211, 0.361])
        pitch, yaw, roll, curl, opp = 2.205, -s * 0.26, 0.0, 0.028, 0.25
    elif name in DESK:
        y = seat_y
        if name == "write":
            k = t % 2.38
            sweep = ramp(0.0, 1.97, k) - ramp(1.97, 2.38, k)
            if s < 0:
                wrist = V(
                    [
                        -0.196 + 0.145 * sweep + 0.007 * sin(19 * t),
                        y
                        + 0.278
                        + 0.004 * cos(18 * t)
                        + 0.024 * sin(pi * ramp(1.97, 2.38, k)),
                        0.339
                        + 0.009 * sin(12 * t)
                        - 0.014 * (t - k + 2.38 * ramp(1.97, 2.38, k)) / 2.38,
                    ]
                )
                pitch, yaw, roll, curl, opp = 1.36, 0.49, -0.42, 0.67, 0.88
            else:
                wrist = V([0.175, y + 0.254, 0.355])
                pitch, yaw, roll, curl = 1.47, -0.30, 1.04, 0.14
        elif name == "page":
            a = ramp(0.12, 0.90, u)
            if s > 0:
                wrist = V(
                    [
                        0.207 - 0.192 * a,
                        y + 0.281 + 0.144 * sin(pi * a),
                        0.415 + 0.045 * sin(pi * a),
                    ]
                )
                pitch, yaw, roll, curl, opp = 1.3, -0.64, 0.94 - 1.43 * a, 0.51, 0.72
            else:
                wrist = V([-0.21, y + 0.263, 0.33])
                pitch, yaw, roll, curl = 1.39, 0.13, 0.54, 0.14
        else:
            wrist = V([s * (0.124 + 0.123 * ramp(0.04, 0.89, u)), y + 0.30, 0.353])
            pitch, yaw, roll, curl, opp = 1.41, -s * 0.09, 0.47, 0.79, 0.67
    elif name in EXCHANGE or name == "load":
        offer = (
            ramp(0.12, 0.83, u)
            if name == "give"
            else ramp(0.91, 0.12, u) if name == "receive" else 0.0
        )
        if prop in ("scroll", "cane", "lamp"):
            if s < 0:
                wrist = V(
                    [
                        -0.212 + 0.081 * offer,
                        0.17 + 0.107 * offer,
                        0.315 + 0.105 * offer,
                    ]
                )
                pitch, yaw, roll, curl, opp = 1.48, 0.08, 0.025, 0.94, 0.74
            else:
                wrist = V([0.25, 0.094, 0.168])
                pitch, yaw, roll, curl = 0.72, -0.1, 0.18, 0.23
        else:
            span, pitch, ang, twist, _, _, curl, opp = GRIP[prop]
            yaw, roll = -s * ang, -twist
            wrist = V([s * span, 0.155 + 0.103 * offer, 0.286 + 0.123 * offer])
    elif name == "cane":
        wrist = V([-0.305, 0.081, 0.169])
        pitch, yaw, roll, curl, opp = 1.42, 0.0, 0.0, 0.95, 0.77
    elif name in ("talk", "listen"):
        pulse = sin(3.8 * t + seed + side) * 0.45 + 0.55 * sin(2.4 * t + 0.3)
        a = (0.83 if s < 0 else 0.48) if name == "talk" else 0.075
        wrist = V(
            [
                s * (0.234 + 0.055 * pulse * a),
                0.054 + a * (0.184 + 0.063 * pulse),
                0.219 + a * (0.134 + 0.05 * cos(4 * t)),
            ]
        )
        pitch, yaw, roll, curl, opp = (
            0.79 + a * (0.87 + 0.37 * pulse),
            -s * 0.36,
            -0.58 * a,
            0.27 - 0.15 * pulse * a,
            0.19,
        )
    else:
        wrist = V([s * 0.246, 0.153, 0.297])
        pitch, yaw, curl = 1.29, -s * 0.115, 0.24
    return wrist, pitch, yaw, roll, curl, opp


def pose(score, clip, index):
    w = score.actor
    name = clip.name
    if name == "jar_rest":
        name = "jar"
    t = (clip.first + index) / FPS
    local = index / FPS
    u = index / (clip.length - 1)
    T = (clip.length - 1) / FPS
    driver = getattr(score, "driver", None)
    if driver:
        u = driver.sample(index)
        # Secondary motion uses a closed phase clock independent of travel.
        t = driver.clock
    phase = w.phase
    old = max(w.old, float(name == "cane"))
    breath = sin(1.47 * t + phase[0] + 0.32 * sin(0.83 * t + phase[1]))
    drift = 0.67 * sin(1.23 * t + phase[2]) + 0.33 * sin(0.731 * t + phase[3])

    def gaze(t):
        return (
            0.29 * sin(0.92 * t + phase[4])
            + 0.154 * sin(1.74 * t + phase[5])
            + 0.106 * sin(2.27 * t + phase[6])
        )

    active = ramp(0, min(0.79, T * 0.32), local) * ramp(
        T, T - min(0.80, T * 0.3), local
    )
    if clip.walk:
        center, yaw, foot, gait, sway, swing, twist = clip.walk.sample(local)
    else:
        center, yaw = clip.position, clip.yaw
        foot = {s: (v, a, 0.0, 0.0) for s, (v, a) in clip.feet.items()}
        gait = sway = swing = twist = 0.0
    sit, knee, floor = support(w, clip, u, score, foot)
    lowering = sit + knee
    base = ry(yaw)
    bow = active * float(name == "bow")
    task = active * float(name in DESK)
    pray = active * float(name in ("pray", "bow"))
    turn = active * float(name == "lookback")
    nod = (
        active * (0.061 * sin(5.3 * t) + 0.04 * sin(2.82 * t))
        if name in ("talk", "listen")
        else 0.0
    )
    lean = 0.025 + 0.142 * old + 0.026 * gait + 0.14 * float(name == "load") * active
    lean += (
        0.26 * sin(pi * lowering)
        + 0.058 * sit
        - 0.21 * floor
        + 0.213 * task
        + 0.358 * bow
        + 0.069 * pray
    )
    lean += 0.006 * breath + 0.39 * score.stoop
    hunt = gaze(t)
    if name == "wait":
        if score.wait == 4:
            lean += 0.13
        if score.wait == 5:
            hunt += 0.31 * sin(t * 2.19 + phase[3])
            lean += 0.033 * sin(4.2 * t + phase[1])
    if name == "gate":
        turn = ramp(0.34, 0.64, u) * ramp(0.992, 0.834, u)
        hunt += 1.014 * turn
        hunt -= 0.61 * turn
        turn *= 0.125
    if name in ("sit", "rise") and score.seat == "chair":
        a = u if name == "sit" else 1 - u
        lean = (
            0.03
            + 0.574 * ramp(0.023, 0.271, a) * ramp(0.978, 0.717, a)
            + 0.119 * sit
            + 0.004 * breath
        )
    if name == "lift":
        from partners import lift as carrying

        lean += (0.077 if score is score.partner.a else 0.095) * carrying(u)
    if name in ("run", "gate"):
        lean += 0.143
    if name in ("knead", "wrap"):
        lean += 0.154 - 0.068 * cos(4.28 * t)
    if name == "lookback":
        hunt = mix(hunt, 1.35, ramp(0, 0.235, u) * ramp(1, 0.81, u))
    if name == "distance":
        hunt = mix(hunt, 0.37 + 0.18 * sin(1.42 * t), active)
    if name in DESK:
        hunt = mix(hunt, -0.10 + 0.06 * sin(2.4 * t), task)
    if name == "write":
        hunt = ink(t + 0.116)[0][0] * 1.63
    if name == "listen":
        d = base.T @ (score.target - center)
        hunt = mix(hunt, atan2(d[0], d[2]), active)
    tilt = 0.06 + 0.068 * old + 0.064 * sin(1.78 * t + phase[7]) + 0.012 * breath
    tilt += 0.64 * task + 0.60 * bow + 0.28 * pray + nod
    if name == "lookup":
        tilt -= 0.65 * active
    if name == "distance":
        tilt -= 0.165 * active
    root_yaw = twist + 0.261 * turn
    pelvis = base @ ry(root_yaw) @ rz(-0.027 * sway)
    trunk = (
        base
        @ ry(
            -twist + 0.86 * turn + (0.012 if name == "wait" else 0.077) * gaze(t - 0.35)
        )
        @ rx(lean)
        @ rz((0.006 if name == "wait" else 0.028) * drift - 0.026 * sway)
    )
    root = V(
        [
            0.036 * drift * (1 - 0.85 * lowering) * (1 - gait) - 0.043 * sway,
            0.0,
            -0.005 + 0.011 * breath - 0.402 * sit - 0.077 * knee - 0.084 * floor,
        ]
    )
    if name in ("wrap", "knead", "sit", "rise", "jar"):
        root[0] *= 0.37
    y = 0.889 - 0.014 * old - 0.016 * gait + 0.021 * sway * sway + 0.0018 * breath
    y = mix(y, score.chair + 0.113 - 0.008 * floor, sit)
    y = mix(y, 0.492, knee)
    route = hasattr(clip.walk, "terrain")
    travel = isinstance(clip.walk, Travel)
    if travel:
        y = clip.walk.level
        root = V([clip.walk.lateral, 0.0, 0.0])
        pelvis = clip.walk.angles_now
    elif name == "wait":
        weight = shift(t + phase[2])
        root[0] = 0.022 * weight + (
            0.02 * sin(2.71 * t)
            if score.wait == 5
            else -0.011 if score.wait == 4 else 0
        )
        pelvis = base @ rz(0.006 * weight)
    elif name == "talk":
        root[0] = 0.033 * phrase(t)
    if score.partner is not None:
        y, root, trunk = score.partner.posture(score, y, root, trunk, t, u)
    if driver:
        root, trunk, pelvis, lean, tilt, hunt = driver.spine(root, trunk, pelvis, lean, tilt, hunt)
    p = np.zeros_like(w.b)
    r = np.tile(np.eye(3), (64, 1, 1))
    p[0] = center + base @ root
    r[0] = pelvis @ rx(-0.18 * sin(pi * lowering) - 0.43 * sit)
    goals = {}
    standing = []
    for side, j, arm in SIDES:
        pos, heading, a, lift = foot[side]
        rot = ry(heading) @ rx(a)
        sole = w.v[w.soles[side]] - w.b[j + 2]
        goal = pos + UP * (0.00025 + lift - (sole @ rot[1]).min())
        if route:
            goal = pos + UP * (lift + clip.walk.height(w, side, j, rot))
        hip = r[0] @ (w.b[j] - w.b[0])
        d = goal - p[0] - hip
        reach = (
            np.linalg.norm(np.diff(w.b[j : j + 3], axis=0), axis=1).sum()
            - 0.002
            - 0.003 * old
            - 0.006 * gait
        )
        cap = goal[1] - hip[1] + sqrt(max(0.001, reach * reach - d[0] ** 2 - d[2] ** 2))
        if (
            name
            in ("wait", "talk", "sit", "rise", "knead", "wrap", "jar", "stand", "stop")
            and not clip.walk
        ):
            a, b = np.linalg.norm(np.diff(w.b[j : j + 3], axis=0), axis=1)
            angle = np.deg2rad(6.7 + old * 0.63)
            cap = (
                goal[1]
                - hip[1]
                + sqrt(a * a + b * b + 2 * a * b * cos(angle) - d[0] ** 2 - d[2] ** 2)
            )
            standing.append(cap)
            if side > 0:
                top = min(standing)
                y = mix(
                    top, 0.5 * (top + y - np.hypot(top - y, 0.006)), ramp(0, 0.27, sit)
                )
        elif not travel:
            y = 0.5 * (y + cap - sqrt((cap - y) ** 2 + 0.012**2))
        goals[side] = (hip, goal, rot, heading)
    if driver:
        y = driver.height(y, p[0], goals)
    p[0, 1] = y
    for side, j, arm in SIDES:
        hip, goal, rot, heading = goals[side]
        p[j] = p[0] + hip
        # Cross the leg axis with the anatomical hinge; the pole stays
        # continuous even when a foot passes below and behind the pelvis.
        lateral = ry(heading + side * (0.086 + 0.195 * sit + 0.43 * floor)) @ X
        pole = np.cross(goal - p[j], lateral)
        if name == "lift" and score is score.partner.b:

            a = ramp(0.328, 0.583, u)
            carried = p[0] + V([side * 0.472, -0.424, 0.383])
            goal = mix(goal, carried, a)
            pole = mix(pole, V([side * 1.35, 0.41, 0.35]), a)
            rot = ry(side * 0.36 * a) @ rx(0.684 * a)
        solve(w, p, r, j, goal, pole, ry(heading))
        r[j + 2] = r[j + 3] = rot
        p[j + 3] = p[j + 2] + rot @ (w.b[j + 3] - w.b[j + 2])
    r[1] = base @ ry(root_yaw * 0.4 + 0.32 * turn) @ rx(lean * 0.62)
    r[2] = base @ ry(0.62 * turn - 0.46 * twist) @ rx(lean * 0.85)
    r[3] = trunk @ rx(0.143 * w.old + 0.22 * score.stoop)
    if name == "lift":
        bend = (0.278 if score is score.partner.b else 0.129) * ramp(0.29, 0.593, u)
        r[1] = r[1] @ rz(bend)
        r[2] = r[2] @ rz(bend)
        r[3] = r[3] @ rz(0.47 * bend)
    if driver:
        driver.back(r, trunk)
    r[4] = (
        base
        @ ry(0.68 * hunt + 0.53 * turn)
        @ rx(0.51 * tilt + 0.49 * lean + 0.213 * w.old)
    )
    r[5] = base @ ry(hunt + 0.666 * turn) @ rx(tilt) @ rz(0.039 * drift)
    if name == "lift" and score is score.partner.a:
        # Taller carriers need extra lateral clearance at the cheek
        # when looking back toward the supported child.
        tilt_away = ramp(
            0.48, 0.54, w.height - score.partner.b.actor.height
        ) * carrying(u)
        r[4] = r[4] @ rz(0.1 * tilt_away)
        r[5] = r[5] @ rz(0.125 * tilt_away)
    eyes = (gaze(t + 0.16) - gaze(t)) * 0.88
    focus = r[5] @ ry(eyes) @ rx(0.024 * cos(3.18 * t))
    for j in range(1, 8):
        parent = w.asset["joint_parent"][j]
        p[j] = p[parent] + r[parent] @ (w.b[j] - w.b[parent])
        if j == 3:
            p[j] += UP * 0.003 * breath
        if j in (6, 7):
            d = unit(score.target - p[j])
            if name == "listen":
                focus_eye = align(focus @ Z, unit(mix(focus @ Z, d, active))) @ focus
            else:
                focus_eye = focus
            r[j] = focus_eye
    hands = {}
    prop = (
        score.prop
        if name in EXCHANGE
        else name if name in (*DESK, "cane", "load") else ""
    )
    if name == "wait" and score.wait == 4:
        prop = "cane"
    if driver:
        local = t
    for side, j, arm in SIDES:
        h = arm + 3
        b = w.b
        p[arm] = p[3] + trunk @ (b[arm] - b[3])
        r[arm] = trunk
        p[arm + 1] = p[arm] + trunk @ (b[arm + 1] - b[arm]) + trunk @ X * (0.030 * side)
        sc = side * swing + 0.044 * sin(1.74 * t + phase[8 + side]) + 0.012 * breath
        upper = unit(V([side * 0.285, -cos(sc), sin(sc) - 0.118]))
        lower = unit(V([side * 0.068, -cos(sc + 0.243), sin(sc + 0.243)]))
        reach1, reach2 = np.linalg.norm(np.diff(b[arm + 1 : h + 1], axis=0), axis=1)
        idle = trunk @ (reach1 * upper + reach2 * lower)
        desired = p[arm + 1] + idle
        hand_pitch = sc + 0.23 + lean
        act = (
            active
            if name in (*DESK, *EXCHANGE, "pray", "bow", "load", "talk", "listen")
            else 0.0
        )
        if name == "cane" and side < 0:
            act = 1.0
        if name in (*EXCHANGE, "load") and len(score.clips) == 1:
            act = 1.0
        if name in DESK and len(score.clips) == 1:
            act = 1.0
        wrist, pitch, angle, roll, curl, opp = hand_task(
            name, side, prop, local, u, h, 0.0, old, phase[9]
        )
        rest = V([side * (0.253 + 0.05 * floor), 0.161 + 0.06 * floor, 0.293])
        blend = lowering * (1 - act)
        target = mix(desired, p[0] + base @ rest, blend)
        hand_pitch = mix(hand_pitch, 1.24, blend)
        if name == "cane" and side < 0:
            wrist[2] += 0.31 * swing
            wrist[1] += 0.019 * sway
        motif = arms(score, name, side, p, w, local, u, swing)
        if motif is not None:
            wrist, pitch, angle, roll, curl, opp, act = motif
        elif name == "talk":
            act = 0.0
        if name in DESK:
            wrist[1] += score.chair - y + 0.112
        if name == "bow":
            wrist[2] += 0.046 * bow
            pitch -= 0.21 * bow
        ref = trunk if name in ("run", "gate") else base
        target = mix(target, p[0] + ref @ wrist, act)
        # Bring elbows clear of the waist before advancing either hand.
        target += base @ X * (side * 0.067 * sin(pi * max(blend, act)))
        pole = base @ V([side * (1.13 + 1.2 * act), -0.93, -0.73])
        cross = ramp(0.19, 0.04, (target - p[0]) @ base[:, 0] * side)
        p[arm + 1] += trunk @ V([side * 0.016, 0.0, 0.058]) * cross
        if name in ("run", "gate"):
            # Construct a radial wrist goal around each live shoulder.
            f = side * swing
            heading = 0.71 + f
            if score.hem and side > 0:
                heading = 0.22 + 0.16 * f
            reach = sqrt(
                reach1**2 + reach2**2 + 2 * reach1 * reach2 * cos(1.54 - 0.08 * f)
            )
            direction = unit(
                V([side * (0.215 - 0.113 * f), -cos(heading), sin(heading)])
            )
            target = p[arm + 1] + reach * direction
            pole = V([side * 0.36, -sin(heading), -cos(heading)])
            pitch = heading + 0.814 + lean
        if name == "assist" and side < 0 and score is score.partner.b:
            pole = V([0.95, -1.07, -0.46])
        if name == "shoulder" and side > 0:
            pole = V([0.44, -1.28, -0.4])
        if name == "lift":
            if score is score.partner.b:
                pole = V([side * 1.28, -0.63, -0.57])
                start = p[0] + V([side * 0.258, 0.835, 0.266])
                pole = mix(V([side * 0.986, -0.55, 0.245]), pole, ramp(0, 0.36, u))
                target = mix(start, p[0] + wrist, act)
                hand_pitch = 2.46
            else:
                pole = V([side * 1.68, -0.53, 0.75])
        if name == "hug":
            from cues import approach

            pole = V([side * 0.91, 2.29 if side < 0 else -1.22, 0.47])
            pole[1] = mix(-1.0, pole[1], approach(u))
        if name == "wait":
            pole = V([side * 1.49, -1.10, -0.46])
            if score.wait == 5:
                pole = V([side * 1.37, -0.87, -1.4])
        if name == "lead" and side > 0 and score is score.partner.a:
            pole = V([0.47, -0.96, -1.29])
        if name == "lead" and side < 0 and score is score.partner.b:
            pole = V([0.18, -1.0, -0.49])
        if driver:
            target, pole, pitch, act, angle, roll, curl = driver.arm(
                side, p, arm+1, reach1, reach2, target, pole, pitch, act, angle, roll, curl
            )
        solve(w, p, r, arm + 1, target, pole, trunk)
        handrot = (
            (trunk if name in ("run", "gate") else base)
            @ ry(angle * act + 0.56 * turn)
            @ rx(-mix(hand_pitch, pitch, act))
            @ (ry(-roll * side * act) if motif is not None else rz(roll * side * act))
        )
        r[h] = handrot @ w.hands[side].axes.T
        for k in range(h + 1, h + 21):
            p[k] = p[h] + r[h] @ (b[k] - b[h])
            r[k] = r[h]
        hands[side] = (mix(0.201 + 0.02 * breath, curl, act), mix(0.14, opp, act))
        if (
            name == "talk"
            and (score.gesture if score.gesture is not None else int(local / 1.55) % 6)
            == 1
        ):
            hands[side] = (*hands[side], act)
    skin = w.deform(
        p,
        r,
        hands,
        sit,
        knee,
        "steps" if route and (clip.walk.riser or clip.walk.grade) else name,
    )
    supports(score, name, w, skin, p, t if driver else local, u)
    if driver:
        driver.finish(w,skin,p)
    if pray:
        for s in (-1, 1):
            ix = w.arms[s]
            x = (skin[ix] - p[0]) @ base[:, 0] * s
            skin[ix] += base[:, 0] * (
                s * pray * np.logaddexp(0.0, (0.0006 - x) * 385)[:, None] / 385
            )
    # Compression of soft tissue against fixed horizontal supports.
    if not route:
        skin[:, 1] = 0.00005 + np.logaddexp(0.0, (skin[:, 1] - 0.00005) * 1700) / 1700
    for at, heading in score.supports:
        q = (skin - at) @ ry(heading)
        influence = (
            curve(-0.224, -0.288, q[:, 2])
            * curve(-0.774, -0.70, q[:, 2])
            * curve(0.322, 0.26, abs(q[:, 0]))
        )
        delta = np.logaddexp(0.0, (score.chair + 0.00042 - skin[:, 1]) * 370) / 370
        skin[:, 1] += delta * influence
    grip = 1.0 if name == "cane" or len(score.clips) == 1 else active
    obj, obj_rot = fit(w, skin, p, r, prop, base, grip)
    return Frame(
        (skin * w.scale).astype("f"),
        p * w.scale,
        V([foot[s][3] for s in (-1, 1)]) * w.scale,
        center * w.scale,
        yaw,
        name,
        prop,
        obj * w.scale,
        obj_rot,
        index/FPS if driver else t,
        u,
        active,
        score.hem and name in ("run", "gate"),
    )
