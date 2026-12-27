import numpy as np
from numpy import cos, pi, sin, sqrt

from digits import axis, fingers, grip
from kin import (
    SIDES,
    I,
    T,
    V,
    Y,
    Z,
    alignv,
    angle,
    apply,
    armreach,
    frame,
    mag,
    mix,
    parents,
    pitch,
    ramp,
    roll,
    solve,
    unit,
    xyz,
    yaw,
)

SITTERS = ("rise", "mend", "underline", "write", "dip")
WRITING = ("underline", "write", "dip")
SMALL = ("sort", "bring", "choose")


def phase(t, a, b, c, d):
    return ramp(t, a, b) - ramp(t, c, d)


def lean(m):
    t = m.u
    if m.key == "rise":
        lift = ramp(t, 0.425, 0.644)
        rock = 0.385 * phase(t, 0.0, 0.061, 0.079, 0.139) + 0.521 * phase(
            t, 0.157, 0.219, 0.239, 0.301
        )
        return 1 - lift, 0.209 + rock + 0.780 * ramp(t, 0.32, 0.397) - 0.861 * ramp(
            t, 0.43, 0.644
        )
    if m.key == "mend":
        return 1 + 0 * t, 0.404 + 0.054 * cos(t * pi * 3)
    if m.key in WRITING:
        return 1 + 0 * t, 0.361 + 0.019 * cos(t * pi)
    if m.key in ["read", "drape"]:
        return 0 * t, 0.109 + 0.145 * (1 - ramp(t, 0.09, 0.392)) + 0.042 * (
            m.key == "drape"
        )
    return 0 * t, 0.068 + 0.06 * (m.actor.profile == "elder") + 0 * t


def stand_height(m):
    b = m.b
    return min(
        0.078
        - (b[k] - b[0])[1]
        + sqrt(
            armreach(*mag(np.diff(b[k : k + 3], axis=0)), 6.6) ** 2
            - (0.119 - abs(b[k, 0])) ** 2
            - 0.031**2
        )
        for k in (56, 60)
    )


class Motion:
    def __init__(self, m):
        self.m = m
        self.partner = None
        self.support = {}
        self.errors = {}
        self.idle = {}
        self.curl = {}
        self.clav = {}
        self.centres = {}
        self.grasps = []
        self.p = np.zeros((m.n, 64, 3))
        self.r = np.broadcast_to(I, (m.n, 64, 3, 3)).copy()
        self.body()
        self.upper()
        if m.key == "wake":
            # Swing both legs over the long edge around the supported pelvis.
            self.pivot = yaw(1.571 * (1 - ramp(m.u, 0.174, 0.45)))
            root = self.p[:, 0:1].copy()
            self.p[:] = root + apply(self.pivot[:, None], self.p - root)
            self.r[:] = self.pivot[:, None] @ self.r
            self.brow = self.p[:, 5] + apply(self.r[:, 5], [0, 0.093, 0.094])
        self.objects()

    def body(self):
        m, p, r = self.m, self.p, self.r
        b, t, k = m.b, m.u, m.key
        sit, bend = lean(m)
        breath = sin(2 * pi * (m.sec * 0.257 + 0.07))
        live = sin(2 * pi * (t * 0.91 + 0.09))
        self.breath = breath
        step = k == "walk"
        tilt = bend + 0.009 * breath
        if k == "rise":
            tilt += 0.014 * phase(t, 0.346, 0.395, 0.396, 0.433)
        shift = 0.009 * live
        to = 0.0 * t
        neck = 0.073 + 0.017 * live
        pan = 0.026 * sin(6 * t)
        if k == "read":
            self.raise_head = ramp(t, 0.484, 0.628)
            neck = 0.471 - 0.536 * self.raise_head
            pan += 0.125 * self.raise_head
        if k in WRITING + ("mend",):
            neck += 0.383
        if k == "rise":
            neck = 0.108 - 0.179 * bend
        if k == "welcome":
            pan -= 0.264 * ramp(t, 0.28, 0.51)
        if k in SMALL:
            pan += 0.19 * (1 - ramp(t, 0.31, 0.52))
            neck += 0.281 - 0.327 * ramp(t, 0.33, 0.58)
        z = -0.309 * sit - 0.029 + 0.054 * sin(pi * sit)
        y = stand_height(m) * (1 - sit) + (m.seat + 0.131) * sit
        self.fold = 0 * t
        if k == "bow":
            q = phase(t, 0, 0.166, 0.834, 1)
            self.fold = D = phase(t, 0.121, 0.319, 0.681, 0.879)
            # Rotate the spine around the heels. Keep a clear forehead landing.
            y = y * (1 - q) + 0.456 * q - 0.244 * D
            z += 0.292 * q - 0.189 * D
            tilt = tilt * (1 - D) + 0.341 * (q - D) + 1.821 * D
            neck = neck * (1 - D)
            pan *= 1 - D
        if k == "wake":
            self.side = phase(t, 0.048, 0.225, 0.289, 0.615)
            self.asc = u = ramp(t, 0.27, 0.61)
            z = -0.19 + 0 * t
            y = m.seat + 0.13 + 0 * t
            # Lie back. Lower the rear of the cranium into the pillow by 20 mm.
            tilt = -1.614 + 1.796 * u + 0.008 * breath
            neck = 0.106 + 0.023 * live
            pan = -0.195 * self.side + 0.075
            shift -= 0.077 * self.side
        feet = {}
        if step:
            for s, j, _ in SIDES:
                forward = 0 * t
                clearance = 0 * t
                for i in range(int(s > 0), 6, 2):
                    c = ramp(t, (i + 0.05) / 6, (i + 0.96) / 6)
                    forward += c * (0.239 if i in (0, 5) else 0.478)
                    clearance += 0.064 * sin(pi * c)
                feet[j] = (forward, clearance)
            to = 0.5 * (feet[56][0] + feet[60][0])
            z += to
            shift += 0.022 * sin(6 * pi * t)
        self.travel = to
        p[:, 0] = xyz(shift, y, z)
        r[:, 0] = pitch(0.105 * tilt)
        if k == "wake":
            r[:, 0] = pitch(0.72 * tilt) @ yaw(-0.47 * self.side)
        if k == "bow":
            r[:, 0] = pitch(0.105 * tilt + 0.36 * self.fold)
        if k == "bow":
            lengths = mag(np.diff(b[56:59], axis=0))
            off = apply(r[:, 0], b[56] - b[0])
            kz = -0.019 + sqrt(lengths[1] ** 2 - 0.013**2)
            hz = (
                kz
                - off[:, 2]
                - sqrt(
                    np.maximum(
                        0.0002,
                        lengths[0] ** 2
                        - (0.456 - 0.244 * D + off[:, 1] - 0.065) ** 2
                        - 0.022**2,
                    )
                )
            )
            p[:, 0, 2] += (hz - z) * q
        targets = {}
        for s, j, _ in SIDES:
            off = apply(r[:, 0], b[j] - b[0])
            f, h = feet.get(j, (t * 0, t * 0))
            pos = xyz(0.119 * s, 0.078 + h, f - 0.019)
            self.support[j + 2] = h < 1.0e-10
            if k == "wake":
                q = ramp(t, 0.301 + 0.101 * (s > 0), 0.534 + 0.063 * (s > 0))
                pos = xyz(
                    s * 0.133 - 0.107 * self.side * (1 - q),
                    m.seat + 0.078 - m.seat * q + 0.053 * sin(pi * q),
                    0.612 - 0.535 * q,
                )
                self.support[j + 2] = q >= 1
            l1, l2 = mag(np.diff(b[j : j + 3], axis=0))
            delta = pos - off - p[:, 0]
            cap = (
                pos[:, 1]
                - off[:, 1]
                + sqrt(
                    np.maximum(
                        0,
                        armreach(l1, l2, 6.1) ** 2
                        - delta[:, 0] ** 2
                        - delta[:, 2] ** 2,
                    )
                )
            )
            # Rise can lower the pelvis before extension but cannot pull the feet up.
            if k != "wake":
                p[:, 0, 1] = np.minimum(cap, p[:, 0, 1])
            targets[j] = pos, off
        for s, j, _ in SIDES:
            end, offset = targets[j]
            p[:, j] = p[:, 0] + offset
            pole = xyz(0.095 * s, 0 * t, 1.0)
            if k == "wake":
                pole = xyz(
                    0.081 * s - 0.374 * self.side, 1.0 - self.asc, self.asc + 0.07
                )
            self.errors[j] = solve(b, p, r, j, end, pole)
            r[:, j + 2] = I
            if k == "wake":
                r[:, j + 2] = pitch(
                    -1.075 * (1 - ramp(t, 0.336, 0.534 + 0.063 * (s > 0)))
                )
            r[:, j + 3] = r[:, j + 2]
            p[:, j + 3] = p[:, j + 2] + apply(r[:, j + 2], b[j + 3] - b[j + 2])
        self.tilt = tilt
        for j in range(1, 6):
            spin = 0 * t
            if k == "wake":
                spin = -1.15 * self.side
            n = 0 if j < 4 else neck * (0.35 if j == 4 else 1.0)
            R = pitch(tilt + n) @ yaw(
                spin + pan * (0.159 if j < 4 else 0.5 if j == 4 else 1.0)
            )
            if k == "bow":
                R = pitch(tilt + n) @ yaw(pan)
            r[:, j] = R
        r[:, 6:8] = r[:, 5, None]
        for j in range(1, 8):
            a = parents[j]
            p[:, j] = p[:, a] + apply(r[:, a], b[j] - b[a])
        self.brow = p[:, 5] + apply(r[:, 5], [0, 0.093, 0.094])
        for s, j, l in SIDES:
            p[:, l] = p[:, 3] + apply(r[:, 3], b[l] - b[3])
        self.idle_pose = {}
        for s, k0, l in SIDES:
            axis0 = unit(xyz(0.114 * s, -1.0, 0.04 + 0 * t))
            if step:
                q = feet[k0][0] - to
                axis0 = unit(xyz(0.103 * s, -1.0, -0.051 - q * 1.68))
            wrist = (
                p[:, l]
                + apply(r[:, 3], b[l + 1] - b[l])
                + axis0 * armreach(*mag(np.diff(b[l + 1 : l + 4], axis=0)), 14.5)
            )
            self.idle_pose[s] = wrist

    def arm(
        self,
        s,
        target=None,
        orient=None,
        style="loose",
        tool=None,
        close=None,
        held=None,
        pole=None,
    ):
        m, p, r = self.m, self.p, self.r
        t, b = m.u, m.b
        j = 8 if s < 0 else 32
        a = j + 1
        h = j + 3
        if target is None:
            self.idle[s] = np.ones(m.n, dtype=bool)
            target = self.idle_pose[s]
        axis0 = apply(r[:, 3], b[a] - b[j])
        base = p[:, j]
        if pole is None:
            pole = V([s * 0.63, -0.62, -1.0])
        # Solve the clavicle and the arm as a pair. The neutral clavicle is the reference.
        phi = t * 0
        for _ in range(8):
            local = roll(s * phi) @ yaw(-s * 0.21 * phi)
            r[:, j] = r[:, 3] @ local
            p[:, a] = base + apply(r[:, j], b[a] - b[j])
            if s in self.idle:
                target = self.idle_pose[s] + p[:, a] - base - axis0
            self.errors[h] = solve(
                b, p, r, a, target, pole, r[:, 3], s not in self.idle
            )
            theta = angle(apply(r[:, 3], -Y), p[:, a + 1] - p[:, a])
            phi = 0.6 * (0.335 * theta) + 0.4 * phi
        self.clav[s] = theta
        u = unit(p[:, h] - p[:, h - 1])
        frame(u, xyz(0.084 * s, 1 + 0 * t, 0.489))
        if orient is None:
            W = frame(u, xyz(0 * t, 0.496, 1))
        else:
            # Explicit radial deviation in the palm plane. Flexion is measured
            # around the other axis, after removing deviation.
            R = m.mat(orient)
            diff = apply(T(R), u)
            lateral = np.arcsin(np.clip(diff[:, 1], -1, 1))
            forward = np.arctan2(diff[:, 0], diff[:, 2])
            adj = pitch(-np.clip(lateral, -0.406, 0.406))
            goal = apply(yaw(np.clip(forward, -1.005, 1.005)) @ adj, Z)
            W = alignv(apply(R, goal), u) @ R
        fingers(self, s, W, style, tool, close)
        if tool:
            center = p[:, h] + apply(W, grip(s, tool))
            self.centres[s] = (center, W)
            self.grasps.append(
                (s, tool, held if held is not None else np.ones(m.n, bool))
            )
        return W

    def upper(self):
        m, _p, _r = self.m, self.p, self.r
        k, t = m.key, m.u
        a = ramp(t, 0.053, 0.405)
        for s, j, l in SIDES:
            idle = self.idle_pose[s]
            l + 3
            if k == "rise" and s < 0:
                knee = ramp(t, 0.364, 0.637)
                target = xyz(-0.312, 0.945 + 0.008 * sin(pi * t), 0.063 + 0.037 * knee)
                self.arm(
                    s,
                    target,
                    pitch(0.15 + 0.163 * knee),
                    tool="cane",
                    pole=[-0.63, -0.81, -0.63],
                )
            elif k == "rise":
                self.arm(s)
            elif k == "read":
                self.arm(
                    s,
                    xyz(0.193 * s, 1.003 + 0.182 * a, 0.273 + 0.04 * a),
                    pitch(0.263 - 0.49 * a),
                    tool="book",
                )
            elif k == "drape":
                u = ramp(t, 0.494, 0.643)
                target = xyz(
                    s * (0.221 + 0.109 * a),
                    0.978 + 0.169 * sin(a * pi) + 0.021 * a,
                    0.213 + 0.094 * a,
                )
                self.arm(
                    s,
                    mix(target, idle, u),
                    pitch(0.13 + 0.72 * u),
                    tool="pinch",
                    close=1 - ramp(t, 0.431, 0.51),
                    held=t <= 0.431,
                )
            elif k in WRITING:
                self.script(s)
            elif k == "mend":
                if s < 0:
                    a0 = phase(t, 0.03, 0.177, 0.248, 0.423) + phase(
                        t, 0.467, 0.577, 0.62, 0.80
                    )
                    v = ramp(t, 0.59, 0.85)
                    q = xyz(
                        -0.105 + 0.098 * a0 - 0.085 * v,
                        0.817 - 0.149 * a0 + 0.024 * v,
                        -0.058 + 0.064 * a0 - 0.092 * v,
                    )
                    self.arm(
                        s,
                        q,
                        pitch(0.582 + 0.153 * a0),
                        tool="needle",
                        pole=[-0.72, -0.37, -1.0],
                    )
                else:
                    self.arm(
                        s,
                        xyz(0.135 + 0.103 * a, 0.719 + 0.031 * a, -0.061),
                        pitch(0.273 + t * 0),
                        tool="cord",
                    )
            elif k == "bow":
                on = phase(t, 0.02, 0.305, 0.698, 0.98)
                target = mix(idle, xyz(s * 0.246, 0.021, 0.818), on)
                slow = ramp(on, 0.2, 1)
                self.arm(
                    s,
                    target,
                    roll(s * 1.571 * slow) @ pitch(1.13 * (1 - slow)),
                    style="flat",
                    pole=[s * 1.9, 0.22, -0.55],
                )
            elif k == "wake":
                f = self.asc
                lean = self.side
                q = xyz(
                    0.228 * s - 0.146 * lean,
                    m.seat + 0.050 + (0.281 * lean if s > 0 else 0.131 * lean),
                    -0.094 - 0.156 * lean,
                )
                goal = (
                    xyz(0.269 * s, m.seat + 0.114, -0.167)
                    if s < 0
                    else xyz(0.169, m.seat + 0.228, -0.027)
                )
                self.arm(
                    s, mix(q, goal, f), style="flat", pole=V([s * 0.56, -1, -0.84])
                )
            elif k == "welcome" and s > 0:
                # The knob swings aside. The opened palm is held from 55% to the end.
                reach = ramp(t, 0.019, 0.139)
                ext = ramp(t, 0.29, 0.534)
                angle = ramp(t, 0.157, 0.421) * 1.425
                door = xyz(
                    0.712 * cos(angle) - 0.454 + 0.084 * sin(angle),
                    1.212,
                    0.426 + 0.712 * sin(angle) - 0.084 * cos(angle),
                )
                m.add("door", [-0.454, 0, 0.426], yaw(-angle))
                touch = ramp(t, 0.201, 0.352)
                latch = door - grip(s, "cup")
                target = mix(
                    idle,
                    mix(
                        xyz(latch[:, 0], latch[:, 1], np.minimum(latch[:, 2], 0.346)),
                        xyz(0.332, 1.219, 0.328),
                        touch,
                    ),
                    reach,
                )
                target = mix(target, xyz(0.499, 1.338, 0.198), ext)
                W = yaw(0.664 * ext) @ roll(-1.51 * ext) @ pitch(1.31 * (1 - reach))
                self.arm(
                    s,
                    target,
                    W,
                    style="flat",
                    tool="cup",
                    close=phase(t, 0.069, 0.138, 0.20, 0.274),
                    held=(t >= 0.139) & (t <= 0.2),
                )
                m.add("latch", door)
            elif k in SMALL and s < 0:
                target = xyz(-0.304 + 0.034 * a, 1.02 + 0.287 * a, 0.29 + 0.098 * a)
                self.arm(
                    s,
                    target,
                    pitch(0.285 - (0.986 if k == "sort" else 0.465) * a)
                    @ yaw(0.302 + 0.419 * a),
                    tool="cup" if k == "bring" else "coin" if k == "sort" else "pinch",
                )
            else:
                self.arm(s)

    def script(self, s):
        m = self.m
        t = m.u
        d = m.desk
        u = ramp(t, 0.085, 0.592)
        if s > 0:
            self.arm(
                s,
                xyz(0.167, d + 0.021, -0.04 + 0 * t),
                roll(s * 1.571 + 0 * t),
                style="flat",
            )
            return
        dip = phase(t, 0.09, 0.365, 0.72, 0.982) if m.key == "dip" else 0 * t
        line = 0 if m.key == "dip" else 0.115 * u
        trace = ramp(t, 0.14, 0.59)
        write = (1 - cos(10 * pi * trace)) * 0.0065 if m.key == "write" else 0 * t
        tip = xyz(
            -0.161 + line - 0.134 * dip,
            d + 0.00018 + write * 0.044 + 0.066 * sin(pi * dip) + 0.031 * dip,
            0.088 + write + 0.057 * dip,
        )
        W = pitch(0.188 + 0 * t) @ yaw(0.238 + 0 * t)
        # Solve for the writing edge on the page. Use the same contact geometry as the renderer.
        self.arm(
            s, tip - apply(W, grip(s, "pen") - axis(s, "pen") * 0.052), W, tool="pen"
        )
        self.pen_tip = tip

    def objects(self):
        m, p, r = self.m, self.p, self.r
        t = m.u
        k = m.key
        m.view = (26, 0.863, 0.002, 1.983, 0.106, 0)
        if k in SITTERS:
            m.add("chair", [0, m.seat, -0.324])
        if k == "read":
            v = (self.centres[1][0] + self.centres[-1][0]) * 0.5
            m.add("book", v, pitch(0.263 - 0.49 * ramp(t, 0.053, 0.405)))
            m.view = (-28, 1.229, 0.136, 1.293, 0.125, 0)
        if k == "rise":
            m.view = (-79, 0.866, 0.041, 2.02, 0.097, 0)
            m.add("foot", [-0.379, 0, 0.511])
        if k == "drape":
            m.add("chair", [0, m.seat, 0.596])
            m.view = (-59, 0.873, 0.334, 2.05, 0.172, 0)
        if k == "walk":
            m.view = (69, 0.889, 0.536, 2.03, 0.126, 0)
        if k in WRITING:
            m.add("desk", [0, m.desk, 0.17])
            m.view = (-17, m.desk + 0.106, 0.033, 0.655, 0.86, -0.041)
        if k == "mend":
            m.view = (-26, 0.748, -0.016, 1.548, 0.367, 0)
        if k == "wake":
            m.add("bed", [0, m.seat, -0.371])
            center = p[:, 5] + apply(r[:, 5], [0, 0.047, -0.021])
            back = center[:, 1] - mag(r[:, 5, 1, :] * [0.091, 0.126, 0.112])
            self.pad_rest = back[0] - m.seat + 0.02 / m.scale
            self.pad_height = np.minimum(back - m.seat, self.pad_rest)
            self.pillow = xyz(
                center[0, 0], m.seat + self.pad_height * 0.5, center[0, 2]
            )
            m.view = (-23, 0.772, -0.207, 1.992, 0.271, 0)
        if k == "bow":
            m.view = (-69, 0.823, 0.278, 1.915, 0.05, 0)
        if k == "welcome":
            m.view = (12, 1.002, 0.32, 2.266, 0.081, 0)
        if k in SMALL:
            m.view = (-15, 1.31, 0.21, 0.946, -0.02 if k == "sort" else 0.18, -0.084)
        from weft import cloth, net

        if k == "mend":
            net(self)
        if k == "drape":
            cloth(self)
