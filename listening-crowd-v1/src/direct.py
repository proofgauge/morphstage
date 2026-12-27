"""Continuous time score for listeners. Lengths are in m and angles in radians."""

import numpy as np
from math import pi
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
FPS = 24
TICKS = 240
PLACES = ["ground", "stand", "terrace", "hall", "gate"]
SIZES = {8: 4, 30: 6, 80: 10, 200: 20}
CUES = np.array([0.6, 3.0, 5.4, 7.8])
MOODS = ["quiet", "surprise", "anger", "depart"]
PERIOD = 2.4
FIELDS = "x y bearing height bulk age female hair beard variant skinR skinG skinB hairR hairG hairB beardR beardG beardB robeR robeG robeB mantleR mantleG mantleB bandR bandG bandB headWidth bridge chin eyeGap forehead seed role delay bank phase seat floor clothWidth clothDrop sleeve belt hanger hue".split()
KEYS = "travel yaw tilt bow side breath hand open blink eyes footLX footLY footLZ footRX footRY footRZ arms sway lip engaged lean rock twist anger surprise rub look leave".split()
LANDMARKS = "pelvis collar chin nose eyeL eyeR shoulderL shoulderR elbowL elbowR wristL wristR handL handR soleL soleR support crown".split()
TASKS = ["listen", "nod", "rub", "whisper", "reply", "lean", "cradle", "shift", "glance", "exit", "infant"]
CASES = [("ground", 8), ("stand", 30), ("terrace", 200), ("hall", 80), ("gate", 8), ("stand", 200)]


def color(h, f=1.0):
    return (np.clip(np.array(list(bytes.fromhex(h))) / 255, 0, 1) ** 2 * f).clip(0, 1).tolist()


def patterns(r):
    textiles = "B9A37F 9F5A44 B99869 4A7272 E2D5B8 74584B 8D986A 6A7F88 A37D53 B36645 91705A 6C4040 C6A675 E6D7B7 887866 527081 A0987B B6925F D3C6AD 846048 955139 81535C 697554 A98E6D 416269 997A76 6E574E 8A9D97".split()
    hair = "3B261F 57321C 241C17 412A1C 513527 302018 28201B 5F4636".split()
    skin = "AD7653 BC8057 AE714A C8956D 92583E 9D674E D5A17D C38C66".split()
    group = []
    for j, shade in enumerate(textiles):
        u = r.uniform
        f = int(j % 5 in (1, 3))
        old = j % 7 == 3 or j in (13, 17)
        b = int(r.integers(0, 5)) if not f else 0
        hairc = color(hair[j % len(hair)], u(0.85, 1.2))
        if old:
            hairc = color("A09782" if j % 2 else "766D66")
        row = [
            u(1.52, 1.71) if f else u(1.59, 1.868),
            u(0.89, 1.092),
            int(r.integers(60, 83) if old else r.integers(19, 57)),
            f,
            [7, 1, 0, 4][j % 4] if f else j % 7,
            b,
            j,
            *color(skin[(j * 3) % 8], u(0.86, 1.1)),
            *hairc,
            *color("C7BDA3" if old else hair[(j * 3) % 8], 0.84),
            *color(shade, u(0.83, 1.07)),
            *color(textiles[(j * 9 + 5) % len(textiles)], u(0.77, 1.21)),
            *color("85522D" if j % 2 else "B18750"),
            u(0.896, 1.128),
            u(0.89, 1.15),
            u(0.916, 1.114),
            u(0.943, 1.09),
            u(10.0, 32.0),
            u(0, 7),
        ]
        # Clothing and hair parameters shared by all instances of a prototype.
        group.append(
            (row, [u(0.864, 1.047), u(0.64, 0.782), u(0.52, 0.96), u(0.054, 0.117), int(j % 3 != 0)])
        )
    return group


def distance_delays(xyz):
    d = np.linalg.norm(xyz - [0.0, -3.44, 1.53], axis=1)
    ranks = np.argsort(d, kind="stable").argsort()
    return d, 0.201 + 0.998 * ranks / (len(xyz) - 1), ranks


def slots(delay, ranks, roles):
    # Cover the cycle with six resting groups, excluding walkers and the carried child.
    out = np.full(len(delay), -1, int)
    onset = (CUES[0] + delay[:, None] - np.arange(6) * PERIOD / 6) % PERIOD
    ok = (onset > 0.666) & (onset < PERIOD - 0.16)
    eligible = (roles != 9) & (roles != 10)

    def match(groups):
        if not groups:
            return True
        g = min(groups, key=lambda j: np.count_nonzero(ok[:, j] & eligible & (out < 0)))
        for i in np.flatnonzero(ok[:, g] & eligible & (out < 0)):
            out[i] = g
            if match([q for q in groups if q != g]):
                return True
            out[i] = -1
        return False

    if not match(list(range(6))):
        raise ValueError("Cannot distribute holds")
    for i in ranks.argsort():
        if out[i] >= 0:
            continue
        possible = np.flatnonzero(ok[i])
        count = np.bincount(out[out >= 0], minlength=6)
        out[i] = min(possible, key=lambda j: (count[j], abs(onset[i, j] - 1.45)))
    return out


def layout(k, n, seed):
    r = np.random.default_rng(seed)
    u = r.uniform
    pool = patterns(r)
    ncol = SIZES[n]
    kind = PLACES.index(k)
    pitch = [1.13, 1.01, 1.087, 1.264, 1.09][kind]
    seated = kind in (0, 2, 3)
    has_baby = kind in (1, 4)
    N = n - int(has_baby)
    host = ncol // 2 - 1 if has_baby else -1
    row, col = np.divmod(np.arange(N), ncol)
    x = (col - (ncol - 1) / 2) * 1.014
    x += np.where(row % 2, 0.154, -0.154) if k != "gate" else 0
    x += u(-0.076, 0.076, N)
    y = row * pitch + u(-0.027, 0.027, N)
    if kind in (0, 1):
        y += np.minimum(0.41, 0.036 * x**2) + u(-0.089, 0.089, N)
    z = 0.44 * row if kind == 2 else 0.0 * x
    yaw = pi + np.arctan2(x, 6.8 + 0.55 * ncol + y) * 0.68 + u(-0.115, 0.115, N)
    if k in ("terrace", "hall", "gate"):
        yaw = pi + (yaw - pi) * 0.38
    h = 0.44 if k == "terrace" else 0.446 if k == "hall" else 0.0
    if has_baby:
        x, y, z, yaw = (np.append(v, v[host]) for v in (x, y, z, yaw))
    dist, delay, ranks = distance_delays(np.stack([x, y, z + h + (0.745 if seated else 1.564)], axis=1))
    roles = r.choice([0, 1, 2, 5, 7, 8], N, p=[0.27, 0.23, 0.094, 0.122, 0.134, 0.15])
    roles[0:4] = [3, 4, 2, 1]
    for j in range(1, 1 + (N - 1) // ncol):
        i = j * ncol + 2 * ((j * 47 + seed) % (ncol // 2))
        if i + 1 < N and j % 3 != 1:
            roles[i : i + 2] = [3, 4]
    if has_baby:
        roles[host] = 6
        roles = np.append(roles, 10)
        if ncol < 6:
            roles[4:6] = [3, 4]
    if k == "stand":
        roles[ncol - 1] = 9
    rest = slots(delay, ranks, roles)
    roster = []
    profiles = []
    assigned = []
    for i in range(n):
        baby = i == N
        near = (x[:i] - x[i]) ** 2 + (y[:i] - y[i]) ** 2 < 1.93**2
        forbidden = set(np.array(assigned, dtype=int)[near].tolist())
        candidates = [
            j
            for j, (body, _) in enumerate(pool)
            if j not in forbidden and (i != host or body[3] and body[2] < 58)
        ]
        if not candidates:
            raise RuntimeError("prototype pool exhausted")
        tag = int(r.choice(candidates))
        body, cloth = pool[tag]
        if baby:
            body = body.copy()
            body[:7] = [0.671, 0.72, 1, 0, 1, 0, 28]
            tag = 28
        phase = u(-pi, pi)
        assigned.append(tag)
        mate = i + 1 if roles[i] == 3 else i - 1 if roles[i] == 4 else None
        if mate is not None and (mate < 0 or mate >= N or roles[mate] + roles[i] != 7):
            roles[i] = 8
            mate = None
        v = [
            x[i],
            y[i],
            yaw[i],
            *body,
            roles[i],
            delay[i],
            rest[i],
            phase,
            h,
            z[i],
            *cloth,
            u(-0.126, 0.126),
        ]
        profiles.append(v)
        roster.append(
            dict(
                id=i,
                template=tag,
                task=TASKS[roles[i]],
                partner=mate,
                carried_by=host if baby else None,
                row=int(row[host if baby else i]),
                range_m=dist[i],
                lag_s=delay[i],
                phase_group=int(rest[i]),
            )
        )
    # At an end seat some of the four nearest are further away than the normal radius.
    result = np.array(profiles, "f")
    dist = np.linalg.norm(result[:, None, :2] - result[None, :, :2], axis=-1)
    four = (dist + np.eye(n) * 1.0e4).argsort(axis=1)[:, :4]
    near = dist < 1.93
    near[np.arange(n)[:, None], four] = True
    near = near | near.T
    np.fill_diagonal(near, False)
    for i in range(n):
        if not np.any((result[:, 9] == result[i, 9]) & near[i]):
            continue
        j = i if i != host else int(np.flatnonzero((result[:, 9] == result[i, 9]) & near[i])[0])
        used = set(result[near[j], 9])
        tag = next(t for t in range(len(pool)) if t not in used)
        result[j, 3:34] = pool[tag][0]
        result[j, 40:45] = pool[tag][1]
        roster[j]["template"] = tag
    return result, roster


def ease(x):
    v = np.clip(x, 0.0, 1.0)
    return v**3 * (10 + v * (-15 + 6 * v))


def clock(t, group):
    # Hold 0.48 s per cycle, with a C2 speed ramp on both sides.
    tau = t - group * PERIOD / 6
    c = np.floor(tau / PERIOD)
    q = tau - c * PERIOD

    def start(a):
        h = 0.154
        v = np.clip(a / h, 0, 1)
        return np.maximum(a - h, 0.0) + h * (v**3 - 0.5 * v**4)

    return (
        c * PERIOD
        + group * PERIOD / 6
        + (start(q - 0.48) - start(q - PERIOD + 0.154)) * (PERIOD / (PERIOD - 0.48 - 0.154))
    )


def pulse(q, in_s=0.52, hold=0.17, out=0.57):
    return ease(q / in_s) * (1.0 - ease((q - in_s - hold) / out))


def score(profiles, kind, times, mood="sequence"):
    t = np.array(times, dtype=float)[:, None]
    a = profiles.astype(float)
    role, delay, group, phase = a[:, 34:38].T
    sign = np.where(np.sin(phase * 3) > 0, 1, -1)
    dur = 0.74 + 0.23 * np.cos(phase * 5.48)
    age = clock(t, group)
    cues = [age - clock(c + delay, group) for c in CUES]
    if mood != "sequence":
        cues = [cues[0] if i == MOODS.index(mood) else -np.ones_like(age) * 4 for i in range(4)]
    q, s, g, e = cues
    quiet = pulse(q, 0.48, 0.411, 0.644)
    shock = pulse(s, 0.372 * dur + 0.419, 0.31, 0.89)
    anger = pulse(g, 1.047, 0.361, 1.064)
    leave = ease(e / (0.941 + 0.231 * np.cos(phase)))
    wave = age * (1.5 + 0.27 * np.sin(phase)) + phase
    periodic = np.sin(wave)
    incline = np.sin(phase * 1.17 + age * (2.76 + 0.49 * np.cos(phase)))
    # A glance can be reciprocal. Shift small gestures relative to the main response.
    pair = (role == 3) | (role == 4)
    talk = pulse(q - 0.08 - 0.124 * (role == 4), 0.862, 0.251, 0.987) * pair
    glance = pulse(s - 0.27, 0.63, 0.192, 0.731) * np.isin(role, [0, 3, 4, 8])
    turn = np.where(role == 3, -1, np.where(role == 4, 1, sign))
    rub = pulse(q - 0.056, 0.965, 0.278, 0.949) * (role == 2)
    nod = pulse(q - 0.25, 0.44, 0.081, 0.52) * (role == 1)
    brow = shock * (0.83 + 0.12 * np.sin(phase))
    rock = (role == 6) * np.sin(wave * 1.577)
    side = (
        0.037 * periodic + 0.009 * incline + turn * (0.062 * talk + 0.044 * glance) + 0.027 * sign * anger
    )
    if kind == 4:
        side += np.where(np.arange(len(phase)) % 2 == 0, -1.0, 1.0) * (0.036 + 0.041 * periodic)
    yaw = (
        0.147 * np.sin(phase * 1.743 + age * 1.738)
        + turn * (0.75 * talk + 0.502 * glance)
        + sign * (0.133 * anger + 0.052 * brow + 0.49 * leave)
    )
    yaw -= 0.094 * np.sin(phase) * quiet
    tilt = 0.074 * incline + 0.133 * side + 0.105 * turn * talk + 0.093 * sign * shock
    bow = (
        0.059
        + 0.067 * periodic
        + 0.28 * nod
        + 0.139 * quiet
        - 0.274 * brow
        + 0.166 * anger
        - 0.112 * leave
        + 0.149 * rub
    )
    sway = 0.384 * periodic + 0.093 * incline + 0.14 * sign * shock + 0.233 * sign * leave
    breath = 0.0091 * np.sin(wave * 0.86) + 0.0034 * incline + 0.0069 * shock
    hand = (
        anger * (0.56 + 0.425 * np.sin(phase * 6.1))
        + shock * (0.341 + 0.273 * np.cos(phase * 3))
        + quiet * 0.063
    )
    eyes = 0.375 * np.sin(wave * 1.416) + 0.27 * turn * glance
    blink = pulse((age + phase) % (3.106 + 0.437 * np.sin(phase)) - 0.118, 0.096, 0.023, 0.122)
    lip = (0.37 + 0.307 * np.sin(wave * 6.54)) * (talk + 0.58 * anger) + 0.792 * shock
    lean = (
        0.024 * np.sin(wave * 1.63)
        + 0.047 * quiet
        - 0.066 * shock
        + 0.109 * anger
        + 0.059 * leave
        + 0.043 * talk
    )
    # A listener at the open edge starts to walk. Contacts are specified in the floor frame.
    exit_actor = role == 9
    advance = np.maximum(0, t - (CUES[-1] if mood == "sequence" else CUES[0]) - delay)
    if mood not in ("depart", "sequence"):
        advance *= 0
    steps = advance * exit_actor
    travel = 0.513 * ease(steps / 1.39)
    stride = np.sin(2 * np.pi * steps / 1.19) * np.sin(np.pi * np.clip(steps / 1.415, 0, 1)) ** 2
    arms = 0.231 * stride
    sway += 0.207 * stride
    yaw -= sign * 0.457 * leave * exit_actor
    twist = (
        turn * 0.21 * talk + sign * 0.185 * anger + sign * 0.391 * leave * (~exit_actor) + 0.063 * periodic
    )

    def ground_foot(j):
        u = steps - j * 0.457
        sy = (0.257 if not j else 0.513) * ease(u / 0.43)
        if not j:
            sy += 0.256 * ease((u - 0.914) / 0.43)
        h = 0.083 * np.sin(np.pi * np.clip(u / 0.43, 0, 1)) ** 2
        if not j:
            h += 0.072 * np.sin(np.pi * np.clip((u - 0.914) / 0.43, 0, 1)) ** 2
        x = [-0.113, 0.113][j]
        if kind == 0:
            x = -x * 0.84
        y = [0.392, 0, 0.44, 0.448, 0][kind] + 0.036 * np.sin(phase + j * 3.74)
        return (x + np.zeros_like(age), y + sy - travel, h)

    a, b = ground_foot(0), ground_foot(1)
    active = quiet + shock + anger + leave
    values = [
        travel,
        yaw,
        tilt,
        bow,
        side,
        breath,
        hand,
        talk,
        blink,
        eyes,
        *a,
        *b,
        arms,
        sway,
        lip,
        active,
        lean,
        rock,
        twist,
        anger,
        shock,
        rub,
        glance,
        leave,
    ]
    return np.ascontiguousarray(np.stack(values, axis=2), dtype="f")
