"""Place footsteps in world space, keep a stance target through the entire loaded interval."""

import numpy as np
from .traffic import FPS, ease


def side(a):
    return np.stack([np.cos(a), -np.sin(a), a * 0], axis=-1)


def forward(a):
    return np.stack([np.sin(a), np.cos(a), a * 0], axis=-1)


def norm(v):
    return np.linalg.norm(v, axis=-1)


Z = np.array([0.0, 0.0, 1.0])
SIGNS = np.array([-1, 1])


def keys(values, every):
    if every == 1:
        return values
    axis = np.arange(len(values))
    knots = np.unique(np.r_[axis[::every], axis[-1]])
    return np.interp(axis, knots, values[knots])


def contacts(r, a, x, y, face, step, grade, tight):
    h = a["height_m"]
    scale = h / 1.72
    travel = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    stride = a["step"] * (1 - 0.224 * tight - 0.19 * np.minimum(1, np.abs(grade) * 10))
    stride = stride * (1 - step) + step * 0.55
    phase = np.r_[0, np.cumsum(np.diff(travel) / (0.5 * (stride[1:] + stride[:-1])))]
    # Anchor each tread at its centre. Between flights interpolate cadence in travel space.
    knots = []
    for start, p, rise, n in r.stairs:
        for k in range(-1, int(n)):
            s = start + p * (k + 0.5)
            if min(y) <= s <= max(y) and np.ptp(y) > 0:
                knots.append(
                    float(np.interp(s, y, phase) if y[-1] > y[0] else np.interp(s, y[::-1], phase[::-1]))
                )
    seed = a["phase"] % 1
    if knots:
        knots = np.sort(knots)
        phase += np.interp(phase, knots, np.arange(len(knots)) - knots)
    else:
        phase += seed
    # Rest in double support. Never leave a leg frozen halfway through a swing.
    flat = np.where(np.diff(travel) < 1e-5)[0]
    groups = np.split(flat, np.nonzero(np.diff(flat) > 1)[0] + 1)
    if travel[-1] < 0.01:
        phase[:] = 0.5
    else:
        for g in groups:
            if g.size < 4 or step[g[0]] > 0.01:
                continue
            centre = phase[g[0]]
            phase += (np.floor(centre) + 0.5 - centre) * ease(1 - abs(phase - centre) / 1.95)
    phase -= 2 * np.floor(phase[0] * 0.5)
    last = int(np.ceil(phase[-1])) + 4
    stations = np.arange(-5, last + 1)
    xy = np.arange(len(phase))
    base = np.interp(stations, phase, xy)
    cx, cy, yaw = [np.interp(base, xy, arr) for arr in (x, y, face)]
    stance = (0.101 + 0.012 * np.sin(a["phase"])) * scale
    offset = stance * ((stations % 2) * 2 - 1)
    ax = cx + np.cos(yaw) * offset
    ay = cy - np.sin(yaw) * offset
    # Keep all four corners on one tread. Includes first/last partial strides.
    bends = set(r.ramps[:, :2].ravel())
    for idx in range(1, len(r.s) - 1):
        if abs(np.diff(r.z[idx - 1 : idx + 2]) / np.diff(r.s[idx - 1 : idx + 2]) @ [1, -1]) > 1.0e-8:
            bends.add(r.s[idx])
    for edge in [*sorted(bends), *r.edges[:, 0]]:
        limit = 0.177 if edge in bends else min(0.277, 0.498 * np.min(r.stairs[:, 1]))
        ay = np.where(np.abs(ay - edge) < limit, edge + np.where(ay >= edge, limit, -limit), ay)
    az = r.ground(ay)
    tilt = (r.ground(ay + 0.104) - r.ground(ay - 0.104)) / 0.208
    A = np.stack([ax, ay, az, yaw, tilt], axis=1)
    foot = []
    held = []
    for j in range(2):
        index = 2 * np.floor((phase - j) / 2).astype(int) + j
        q = phase - index
        left, right = A[index + 5], A[index + 7]
        u = np.clip((q - 0.516) / 0.968, 0, 1)
        progress = np.where(u < 0.5, 2 * u * u, 1 - 2 * (1 - u) ** 2)
        arc = np.sin(np.pi * u) ** 2.0
        target = left + (right - left) * progress[:, None]
        crossing = np.zeros_like(step)
        for edge, rise in r.edges:
            crossing = np.maximum(crossing, ((left[:, 1] - edge) * (right[:, 1] - edge) < 0) * abs(rise))
        target[:, 2] += (a["lift"] * scale + 0.11 * step) * arc
        target[:, 2] += crossing * 0.477 * ease(u / 0.27) * ease((1 - u) / 0.27)
        foot.append(target)
        held.append((q <= 0.516) | (q >= 1.484))
    return np.stack(foot, axis=1), np.stack(held, axis=1), phase


def legs(P, h, hipYaw, feet, still):
    """Knees of a two-link chain with minuscule extension margin."""
    scale = h / 1.72
    root = P[:, None, :] + (SIGNS * 0.094 * scale)[None, :, None] * side(hipYaw)[:, None, :]
    ankles = feet[:, :, :3] + Z * 0.064 * scale
    maxlen = 0.505 * h
    cap = ankles[:, :, 2] + np.sqrt(
        np.maximum(0.001, maxlen**2 - norm((ankles - root)[:, :, :2]) ** 2 - 0.00085)
    )
    # Anticipate full extension. At any frame the pelvis must fit the height
    # envelope of both legs. Rounded parabolas distribute the lowering over time.
    z = np.minimum(P[:, 2], cap.min(1) - (0.0025 if still else 0.023) * scale)
    span = 7
    offsets = np.arange(-span, span + 1)
    target = np.lib.stride_tricks.sliding_window_view(np.pad(z, span, mode="edge"), len(offsets))
    z0 = np.min(target + (0.003 * scale * offsets**2), axis=1)
    path = np.convolve(np.pad(z0, 2, mode="edge"), [0.098, 0.236, 0.332, 0.236, 0.098], mode="valid")
    drop = path - P[:, 2]
    P[:, 2] += drop
    root[:, :, 2] += drop[:, None]
    delta = ankles - root
    reach = norm(delta)
    if reach.max() > maxlen + 1e-5:
        raise ValueError(f"leg reach {reach.max():.4f} m exceeds {maxlen:.4f} m")
    axis = delta / reach[:, :, None]
    tangent = forward(feet[:, :, 3]) + side(feet[:, :, 3]) * (SIGNS[None, :, None] * 0.08)
    bend = tangent - axis * (axis * tangent).sum(-1)[:, :, None]
    return (root + ankles) * 0.5 + bend * (np.sqrt(np.maximum(0, maxlen**2 - reach**2)) * 0.5 / norm(bend))[
        :, :, None
    ]


def generate(r, people, paths, t, far_stride):
    xs, ys, speed, events = paths
    nf = len(t)
    n = len(people)
    features = r.features(ys)
    pose = np.zeros((nf, n, 33), "f")
    held = np.zeros((nf, n, 2), bool)
    for i, a in enumerate(people):
        lane = a["lane"]
        role = a["role"]
        h = a["height_m"]
        ph = a["phase"]
        # Keep the level fixed over a take. Near: full. Far: guide samples at 3 Hz.
        near = np.min(abs(ys[: min(nf, 240), i] - (r.mid - 4.7)))
        a["detail"] = 2 if near < 4.06 else 1 if near < 12.4 else 0
        interval = 1 if a["detail"] else far_stride
        a["interval"] = interval
        x, y = keys(xs[:, i], interval), keys(ys[:, i], interval)
        step, grade, tight = (k[:, i] for k in features)
        live = ease(keys(speed[:, i], interval) / 0.48)
        if lane:
            bearing = np.pi if lane < 0 else 0
            dx = np.gradient(x) * FPS * np.sign(lane)
            dy = abs(np.gradient(y) * FPS)
            angle = np.arctan2(dx, 0.34 + dy)
            angle = np.convolve(np.pad(angle, (6, 6), mode="edge"), np.ones(13) / 13, mode="valid")
            angle *= 0.8
            if role in ("escort", "child"):
                angle *= 0
            face = bearing + angle
        else:
            sign = -a["side"] * (1 if a["peer"] < 0 or a["peer"] > i else -1)
            face = np.full(nf, sign * np.pi / 2)
            if role == "door":
                live = ease(abs(np.gradient(x) * FPS) / 0.5)
        f, held[:, i], phase = contacts(r, a, x, y, face, step, grade, tight)
        roll = np.sin(phase * np.pi) * live
        cycle = np.cos(phase * np.pi) * live
        hipyaw = face + 0.067 * roll + 0.34 * tight * np.sign(lane)
        sway = (0.032 * cycle + 0.007 * np.sin(ph + 1.55 * t)) * h / 1.72
        pelvis = side(hipyaw) * sway[:, None]
        pelvis[:, 0] += x
        pelvis[:, 1] += y
        floor = r.ground(y)
        for edge, rise in r.edges:
            floor += rise * (ease((y - edge + 0.47) / 0.94) - (y >= edge))
        pelvis[:, 2] = floor + h * (0.532 - 0.025 * roll**2 - 0.03 * step - 0.014 * abs(grade) * 8)
        still = lane == 0 and role != "door"
        if still:
            pelvis[:, 2] = floor + 0.54 * h
        knee = legs(pelvis, h, hipyaw, f, still)
        gesture = np.sin(t * (1.81 + 0.173 * ph) + ph)
        voice = ease(np.cos(t * (1.03 + 0.103 * ph) + ph) * 1.12 + 0.55)
        head = 0.21 * np.sin(0.823 * t + ph) + 0.06 * np.cos(1.325 * t + 1.2 * ph)
        bow = 0.036 * np.sin(2.4 * t + ph) + 0.138 * step + np.maximum(-grade, 0)
        lean = 0.024 + 0.11 * grade + 0.02 * live
        torso = face - 0.09 * roll + tight * 1.09 * np.sign(lane)
        if role in ("water", "wood", "fruit", "palm", "drum"):
            torso += 0.044 * roll
        if role == "wait":
            look = ease((t - 0.37) * 1.4) * ease((5.72 - t) * 1.1)
            torso += look * 1.12
            head += look * 1.03
        if role == "elder":
            lean += 0.089
            bow += 0.157
        if role == "escort":
            head += 0.574 * voice
            bow += 0.27 * voice
        if role == "child":
            head -= 0.52 * voice
            bow -= 0.218 * voice
        if role in ("talk", "sell", "buy"):
            bow += 0.217 * voice
            head *= 0.63
        if role == "door":
            head += 0.642 * np.sin(1.1 * t + ph)
        if role == "water":
            bow *= 0.09
            lean *= 0.32
            head *= 0.37
        if role == "wood":
            lean += 0.08
        if a["action"] == "brake":
            head += ease((t - 2.28) * 2) * ease((6.19 - t) * 2) * 0.739
        blink = ease(1 - np.abs((t + ph + 0.083) % (3.12 + ph * 0.16) - 0.083) / 0.084)
        pose[:, i, :3] = pelvis
        pose[:, i, 3:6] = np.c_[hipyaw, torso, head]
        pose[:, i, 6:16] = f.reshape(nf, 10)
        pose[:, i, 16:22] = knee.reshape(nf, 6)
        pose[:, i, 22:30] = np.c_[bow, lean, roll, gesture, voice, blink, 0.0036 * np.sin(t * 2 + ph), cycle]
    for a in people:
        if a["role"] != "escort":
            continue
        i, j = a["id"], a["peer"]
        # Both hand surfaces meet a single vertical plane. No shared geometry.
        contact = 0.5 * (pose[:, i, :3] + pose[:, j, :3])
        contact[:, 0] -= 0.037
        contact[:, 1] -= 0.184
        contact[:, 2] += 0.173
        pose[:, i, 30:] = pose[:, j, 30:] = contact
    if not held.any(axis=-1).all():
        raise RuntimeError("lost support")
    return pose, held
