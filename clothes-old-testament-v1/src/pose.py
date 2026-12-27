"""Reference figure in metres. World travel is separate from the tracking camera."""

from cut import *
from wardrobe import styles
from types import SimpleNamespace


def rx(a):
    return V([[1.0, 0.0, 0.0], [0.0, cos(a), -sin(a)], [0.0, sin(a), cos(a)]])


def spine(m, y, x=0.0, z=0.0):
    # Three independently rotated vertebral spans, with a blended area at each joint.
    y, x, z = np.broadcast_arrays(y, x, z)

    def hinge(t):
        return 0.5 * (t + np.sqrt(t * t + 0.0036))

    v = m.p[0] + vec(x, y * cos(m.q[0]), y * sin(m.q[0]))
    angle = m.q[0]
    for at, l, r in zip((0.189, 0.374), m.q, m.q[1:]):
        v += hinge(y - at)[..., None] * V([0.0, cos(r) - cos(l), sin(r) - sin(l)])
        angle += (r - l) * soft(at - 0.089, at + 0.089, y)
    return v + vec(0, -z * sin(angle), z * cos(angle))


def stance(name, action="stand", frame=0, shape="mid"):
    d = styles[name]
    m = SimpleNamespace(**vars(d))
    m.name = name
    m.action = action
    m.p = np.zeros((64, 3))
    m.seed = (list(styles).index(name) // 2 * 0.737) % 6.28
    m.width = 1.0
    m.old = False
    m.sit = float(action == "sit")
    m.walk = float(action == "walk")
    m.t = t = frame / 24
    m.a = a = t * 2 * pi * 0.8
    m.breath = sin(t * 2.61)
    m.chair = 0.44 / m.scale
    m.travel = t * 0.8 * 0.699 * m.walk
    m.raise_ = 0.0
    m.kneel = k = 0.0
    m.lean = (
        0.03
        + 0.013 * m.breath
        + 0.163 * m.sit
        + 0.14 * k
        + 0.129 * sin(k * pi)
        + 0.0
        + 0.036 * m.walk
    )
    m.q = V([0.46, 0.94, 1.26]) * m.lean + V([0.025, 0.19, 0.439]) * m.old
    m.p[0] = V(
        [
            -0.013 * m.walk * sin(a),
            0.908
            - 0.016 * m.walk * (1 + cos(2 * a - 0.16))
            - (0.743 - m.chair) * m.sit
            - 0.422 * k,
            -0.069 * k,
        ]
    )
    m.head = spine(m, 0.689, 0, 0.026 + 0.017 * m.old)
    m.rot = rx(0.34 * m.q[-1] + 0.083 * m.sit + 0.015 * m.breath)
    m.hands = {}
    for side, i in ((-1, 57), (1, 61)):
        cycle = (t * 0.8 + (0.5 if side == 1 else 0.0)) % 1.0
        q = np.clip((cycle - 0.536) / 0.464, 0.0, 1.0)
        f = 0.54 * soft(0, 1, q) + 0.46 * (q - sin(2 * pi * q) / (2 * pi))
        z = 0.699 * (0.268 - cycle + f) * m.walk
        h = 0.059 * sin(f * pi) * m.walk
        m.p[i + 1] = [
            side * (0.091 + 0.019 * m.sit),
            0.083 + h + 0.061 * k,
            0.432 * m.sit + z - 0.382 * k,
        ]
        m.p[i] = [
            side * (0.098 + 0.016 * m.sit),
            0.494 - 0.025 * m.sit - 0.363 * k + 0.022 * m.walk * sin(pi * f),
            0.035
            + 0.387 * m.sit
            + z * 0.52
            + 0.068 * m.walk * sin(pi * f)
            + 0.044 * k
            + 0.116 * sin(pi * k),
        ]
        shoulder = spine(m, 0.474, (0.19 * m.width + 0.007) * side)
        swing = 0.255 * cos(a - 0.22) * side * m.walk * 0.835
        lift = m.raise_
        # Shoulder abduction and elbow flexion are continuous. Bend forward when writing.
        angle = 0.372 + 1.884 * lift
        u = unit(V([side * sin(angle), -cos(angle), 0.077 + swing + 0.369 * lift]))
        v = unit(
            V(
                [
                    side * sin(angle * 0.923),
                    -cos(angle + 0.416 * lift + 0.14),
                    0.24 + swing + 0.255 * lift,
                ]
            )
        )
        elbow = shoulder + 0.298 * u
        wrist = elbow + 0.263 * v
        if m.sit:
            elbow = shoulder + [0.139 * side, -0.283, 0.056]
            wrist = V(
                [
                    side * 0.241,
                    m.chair + 0.314 + 0.004 * sin(t * 4),
                    0.384 + 0.005 * cos(t * 4),
                ]
            )
        m.hands[side] = (shoulder, elbow, wrist)
    return m
