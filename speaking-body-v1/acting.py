"""Dialogue skeleton. Z up, +Y forward in actor space, basic unit one metre."""

from cue import *
import ctypes as C
import json

LABELS = "pelvis collar chin nose eyeL eyeR shoulderL shoulderR elbowL elbowR wristL wristR palmL palmR soleL soleR base crown hipL hipR kneeL kneeR ankleL ankleR".split()
LABELS += [
    f"{d}{n}{s}" for s in "LR" for d in ("thumb", "index", "middle", "ring", "little") for n in range(4)
]
LABELS += ["objectL", "objectR", "normalL", "normalR"]
BODY = {
    "elder": (
        1.687,
        1.01,
        72,
        0,
        4,
        2,
        2,
        "b87550",
        "a5a092",
        "d1c2a7",
        "b98b63",
        "6d3542",
        "c88648",
        1.03,
    ),
    "woman": (
        1.621,
        0.916,
        35,
        1,
        7,
        0,
        5,
        "bc7e56",
        "281915",
        "271919",
        "e0c89b",
        "2d666e",
        "b58139",
        0.92,
    ),
    "man": (
        1.776,
        1.076,
        42,
        0,
        0,
        1,
        6,
        "9b603f",
        "352319",
        "291f19",
        "b8ab82",
        "8c4930",
        "48261e",
        1.064,
    ),
    "young": (
        1.688,
        0.927,
        20,
        0,
        4,
        0,
        7,
        "c38861",
        "473127",
        "402c1e",
        "d4ba82",
        "375570",
        "b27743",
        0.967,
    ),
}
POSES = {"stand": 1, "floor": 0, "chair": 3}
THINGS = {"none": 0, "book": 1, "cup": 2}
# Forward reach, abduction, elevation, outward turn, pronation, curl, index curl, wrist flexion, spread.
SHAPES = {
    "trace": [32, 13, 16, -22, 143, 19, 5, 1, 0.064],
    "show": [19, 23, 33, 16, 12, 14, 8, 3, 0.089],
    "wonder": [12, 21, 39, -17, 7, 15, 9, 0, 0.116],
    "spread": [22, 43, 26, 23, 6, 9, 6, -3, 0.138],
    "index": [16, 12, 67, -11, 92, 61, 1, 3, 0.056],
    "count": [32, 18, 44, -22, 52, 46, 2, 6, 0.14],
    "implore": [18, 11, 52, -37, 81, 7, 6, 3, 0.03],
    "lift": [27, 29, 58, 2, 28, 6, 7, 1, 0.082],
    "check": [56, 13, 47, -17, 163, 6, 4, -23, 0.111],
    "direct": [68, 11, 8, -29, 112, 68, 1, 0, 0.057],
    "heart": [32, 13, 42, -62, 135, 7, 7, 12, 0.038],
    "reach": [42, 12, 15, -32, 17, 19, 11, 3, 0.051],
    "turn": [24, 27, 18, 11, 103, 17, 5, 5, 0.067],
    "frame": [11, 19, 53, -21, 90, 6, 6, 1, 0.083],
    "outward": [29, 32, 23, 32, 76, 24, 13, 5, 0.064],
    "offer": [14, 17, 7, -11, 17, 15, 15, 3, 0.061],
    "explain": [24, 13, 37, -37, 44, 15, 0, 2, 0.087],
    "raise": [24, 17, 77, 7, 73, 15, 5, 7, 0.059],
    "lower": [19, 22, -15, -17, 154, 4, 4, -2, 0.042],
    "gather": [12, 19, 17, -19, 36, 16, 12, 5, 0.064],
    "compare": [32, 24, 23, 2, 127, 26, 10, 1, 0.071],
    "listen": [18, 21, 58, -42, 85, 19, 12, 4, 0.075],
    "separate": [7, 36, 23, 17, 51, 11, 10, 6, 0.047],
}
BOTH = {"wonder", "spread", "implore", "lift", "frame", "gather", "separate"}


def color(x):
    return (np.frombuffer(bytes.fromhex(x), np.uint8) / 255.0) ** 2


def actor(spec, i):
    name = spec["body"]
    mode = POSES[spec["posture"]]
    h, w, age, f, hair, beard, id, *style = BODY[name]
    seat = 0.438 if mode == 3 else 0
    # Speakers address one another on a slight diagonal, with room between hands.
    root = [-0.612 if i == 0 else 0.612, 0.142 if i == 0 else -0.142, 2.228 if i == 0 else -1.589]
    shade = [color(v) for v in style[:6]]
    if i:
        shade[4] = color("816344" if f else "44514a")
    return np.array(
        [
            *root,
            h,
            w,
            age,
            f,
            hair,
            beard,
            id,
            *np.ravel(shade),
            style[-1],
            1,
            1,
            1,
            21,
            3.91 + 2 * i,
            0,
            0,
            0,
            0.79 * i,
            seat,
            0,
            0.992,
            0.743,
            0.74,
            0.085,
            1,
            0,
        ],
        "f",
    )


def envelope(t, q, d):
    z = np.clip((t - q) / max(0.0001, d), 0, 1)
    return z * z * (3 - 2 * z)


def activity(t, q, d, a=0.34, b=0.58):
    return envelope(t, q, a * d) * (1 - envelope(t, q + b * d, (1 - b) * d))


def bump(t, q, d):
    return np.exp(-(((t - q) / d) ** 2))


def voice(t, wav, fs, words, who):
    # Amplitude at 100 Hz with short co-articulation at both ends.
    k = np.rint(np.arange(0, len(wav), fs / 100)).astype(int)
    power = np.sqrt(np.add.reduceat(wav * wav, k) / (fs / 100))
    x = np.interp(t, k / fs, power)
    x = np.convolve(np.pad(x, 2, mode="edge"), [0.074, 0.211, 0.43, 0.211, 0.074], mode="valid")
    mask = np.zeros(len(t))
    for w in words:
        if w["who"] == who:
            mask = np.maximum(
                mask, envelope(t, w["start"] - 0.046, 0.083) * (1 - envelope(t, w["end"] - 0.062, 0.113))
            )
    return np.clip((x / (np.percentile(x, 94) + 1.0e-6)) ** 0.69, 0, 1) * mask


def arms(t, side, i, mode, carry, marks):
    item = THINGS[carry] if side == 0 else 0
    if item:
        # Palm supports the bottom, the cup stays level through the torso turn.
        return np.tile([16, 12, 6, -12, 0, 5, 4, -6, 0.066, item], (len(t), 1))
    rest = [4, 14, -59, -7, 83, 32, 29, 4, 0.035] if mode == 1 else [8, 12, -18, -20, 171, 8, 5, 1, 0.028]
    if mode == 0:
        rest = [16, 15, -3, -17, 151, 12, 10, 2, 0.042]
    y = np.tile(np.array([*rest, 0.0]), (len(t), 1))
    for j, m in enumerate(marks):
        if m["who"] != i:
            continue
        key = m["motif"]
        if not side and key not in BOTH:
            continue
        idx = MOTIFS_ORDER.index(key)
        pose = np.array(SHAPES[key] if key in SHAPES else list(SHAPES.values())[idx % len(SHAPES)], float)
        if key not in SHAPES:
            pose[:4] += [idx % 11 - 4, 2 * (idx % 6), idx % 14 - 6, idx % 12 - 5]
        if not side and key in ("spread", "wonder"):
            pose[0:4] += [2, 3, 7, -3]
        q = m["start"]
        span = m["span"]
        v = activity(t, q, span, min(0.444, 0.837 / span), 0.58)
        phase = envelope(t, q + span * 0.33, span * 0.39)
        y[:, :9] += (pose - rest)[None, :] * v[:, None]
        y[:, 2] += (-5 - idx % 6) * phase * v
        y[:, 3] += (18 if key == "trace" else (idx % 3 - 1) * 6) * phase * v
    return y


MOTIFS_ORDER = list(dict.fromkeys(k for values in MOTIFS.values() for k in values.split()))


def control(t, spec, who, wav, fs, words, marks, turns, cast):
    body = spec["actors"][who]
    kind = spec["intent"]
    mode = POSES[body["posture"]]
    scale = cast[who, 3] / 1.72
    p = np.zeros((len(t), 48), "f")
    root = cast[who]

    # Quiet interval between a response and the next look.
    def eyeheight(i):
        post = POSES[spec["actors"][i]["posture"]]
        h = cast[i, 3] / 1.72
        return (0.91 * h if post == 1 else cast[i, 38] + 0.107 * h) + 0.51 * h + 0.162

    dy = eyeheight(who) - eyeheight(1 - who)
    home = -0.426 if not who else 0.246
    p[:, 1] = home + 0.019 * np.sin(2.18 * t + who * 4)
    p[:, 2] = 0.022 * np.sin(t * 1.34 + who)
    p[:, 3] = (
        np.arctan2(dy, 1.2) + 0.024 * np.sin(2.65 * t + who) + (0.069 if body["body"] == "elder" else 0.0)
    )
    p[:, 5] = 0.0037 * np.sin(t * 1.71 + who * 2.5)
    p[:, 9] = home * 0.37 + 0.09 * np.sin(t * 3 + who)
    p[:, 18] = voice(t, wav, fs, words, who)
    p[:, 17] = (0.489 * np.sin(0.942 * t + who * 2) + 0.197 * np.sin(1.97 * t + 4)) * (
        1 if mode == 1 else 0.325
    )
    p[:, 20] = 0.0041 * np.sin(1.47 * t + who) + (0.033 if body["body"] == "elder" else 0.0)
    p[:, 22] = home * 0.26 + 0.029 * np.cos(1.58 * t + who)
    p[:, 21] = 0.38 if kind == "comfort" else 0
    for q, person in turns:
        if person == who:
            p[:, 5] += 0.012 * activity(t, q - 0.444, 0.84, 0.413, 0.537)
            p[:, 3] -= 0.067 * bump(t, q - 0.139, 0.219)
            p[:, 1] += 0.062 * bump(t, q - 0.107, 0.258)
        else:
            p[:, 3] += 0.14 * activity(t, q + 0.89, 1.29) + 0.129 * bump(t, q + 2.72, 0.159)
            p[:, 26] += activity(t, q + 0.739, 1.39)
            p[:, 1] += 0.088 * activity(t, q + 0.81, 1.19)
            p[:, 22] += 0.048 * bump(t, q + 2.79, 0.49)
    for offset in np.arange(1.16 + who * 1.83, t[-1] + 0.32, 3.34 + who * 0.61):
        p[:, 8] = np.maximum(p[:, 8], bump(t, offset, 0.059))
    for j, m in enumerate(marks):
        q = m["accent"]
        if m["who"] != who:
            p[:, 3] += 0.127 * bump(t, q + 0.657, 0.215)
            p[:, 2] += (0.06 if j % 2 else -0.061) * bump(t, q + 0.42, 0.53)
            if kind == "scold":
                p[:, 20] -= 0.037 * bump(t, q + 0.37, 0.645)
            continue
        u = activity(t, q - 0.24, m["span"])
        p[:, 3] += 0.083 * bump(t, q + 0.227, 0.169)
        p[:, 17] += 0.274 * (-1) ** j * u
        p[:, 22] += (0.168 if j % 2 else -0.122) * u
        p[:, 1] += (0.19 if j % 2 == 0 else -0.061) * u
        if kind == "ask":
            p[:, 2] += (0.247 if j % 2 else -0.226) * u
            p[:, 3] -= 0.147 * u
            p[:, 24] += 0.88 * u
            p[:, 20] += 0.06 * u
        if kind == "scold":
            p[:, 23] += 0.94 * u
            p[:, 20] += 0.097 * u
            p[:, 3] += 0.091 * u
        if kind == "pray":
            p[:, 3] += (0.31 if j % 2 == 0 else -0.27) * u
            p[:, 8] = np.maximum(p[:, 8], u)
        if kind == "teach":
            p[:, 20] += 0.047 * u
            p[:, 3] += 0.089 * u
            p[:, 23] += 0.38 * u
        if kind == "comfort":
            p[:, 20] += 0.07 * u
            p[:, 2] -= 0.16 * u
            p[:, 21] += 0.59 * u
        if kind == "tell":
            p[:, 1] += 0.111 * u
    if who == 0 and kind == "pray":
        quiet = activity(t, 0.03, 8.12, 0.12, 0.84)
        p[:, 3] += 0.22 * quiet
        p[:, 1] += 0.31 * quiet
        p[:, 22] += 0.14 * quiet
        p[:, 8] = np.maximum(p[:, 8], 0.889 * quiet)
    if mode == 1:
        x, y = 0.121, 0.0
        # Bound the lateral pelvis excursion using the longer of the two leg chords.
        height = float(scale) * 0.85 * np.cos(0.07156) - 0.00093
        limit = float(scale) * 0.85 * np.cos(np.deg2rad(5.6 / 2))
        width = np.clip(0.88 * root[4] + 0.12 * scale, 0.824, 1.127)
        travel = np.sqrt(limit**2 - height**2) - abs(x - 0.095 * width)
        if travel <= 0:
            raise ValueError("stance too wide for these legs")
        p[:, 17] = np.clip(p[:, 17], -travel / 0.033, travel / 0.033)
    elif mode == 3:
        x, y = 0.128, 0.431
    else:
        x, y = 0.092, 0.336
    for side in (0, 1):
        p[:, 10 + 3 * side : 13 + 3 * side] = [(1 if side else -1) * x, y, 0]
        p[:, 28 + 10 * side : 38 + 10 * side] = arms(t, side, who, mode, body["carry"], marks)
    return p


def ptr(a):
    assert a.flags["C_CONTIGUOUS"]
    return C.c_void_p(a.ctypes.data)


def loadlib():
    return C.CDLL(str(ROOT / "work/speech.so"))


class Pair:
    def __init__(self, path, metadata, random_seed=None):
        self.spec = spec = (
            metadata if isinstance(metadata, dict) else json.loads(Path(metadata).read_text())
        )
        if len(spec["actors"]) != 2:
            raise ValueError("two actor slots required")
        x, fs = readvoice(path)
        self.duration = len(x) / fs
        self.words = analyze(x, fs, spec)
        self.marks, self.turns = schedule(self.words, spec["intent"], self.duration, random_seed)
        self.t = t = np.arange(round(FPS * self.duration)) / FPS
        if not len(t):
            raise ValueError("too short")
        self.cast = np.stack([actor(a, i) for i, a in enumerate(spec["actors"])])
        self.modes = np.array([POSES[a["posture"]] for a in spec["actors"]], "i")
        self.fold = np.empty((2, 17, 64), "f")
        for i in range(2):
            phi = np.arange(64) * np.pi / 32
            z = np.arange(17)[:, None] / 16
            self.fold[i] = 0.011 * np.sin(13 * phi + z * 3.2 + i * 4) + 0.006 * np.sin(19 * phi - 5 * z + i)
        self.state = np.ascontiguousarray(
            np.stack(
                [
                    control(t, spec, i, x, fs, self.words, self.marks, self.turns, self.cast)
                    for i in range(2)
                ],
                axis=1,
            ),
            "f",
        )
        self.points = np.zeros((len(t), 2, len(LABELS), 3), "f")
        assert self.cast.shape == (2, 46) and self.state.shape == (len(t), 2, 48) and len(LABELS) == 68
        self.lib = loadlib()
        self.lib.gather(
            ptr(self.cast), ptr(self.state), ptr(self.fold), ptr(self.modes), ptr(self.points), len(t)
        )

    def camera(self, full=False):
        h = np.max(self.points[:, :, 17, 2])
        z = h * (0.52 if full else 1) - (0.0 if full else 0.517)
        span = max(2.58, h * 2.094) if full else 2.336
        eye = [0.82, -3.282, z + 0.244]
        target = [-0.019, 0, z]
        return [*eye, *target, span / np.linalg.norm(np.subtract(target, eye)), 0]

    def frame(self, index, width=768, aa=1, full=False, threads=3):
        image = np.empty((width * 9 // 16, width, 3), "B")
        camera = np.array(self.camera(full), "f")
        self.lib.paint(
            ptr(self.cast),
            ptr(self.state[index]),
            ptr(self.fold),
            ptr(self.modes),
            ptr(camera),
            width,
            len(image),
            aa,
            threads,
            ptr(image),
        )
        return image

    def export(self, name):
        np.savez_compressed(
            name,
            points=self.points,
            seconds=self.t,
            labels=LABELS,
            state=self.state,
            cast=self.cast,
            modes=self.modes,
            marks=json.dumps(self.marks, ensure_ascii=False),
            turns=json.dumps(self.turns),
            words=json.dumps(self.words, ensure_ascii=False),
        )


def make(kind="tell", random_seed=None):
    return Pair(ROOT / "examples" / (kind + ".wav"), ROOT / "examples" / (kind + ".json"), random_seed)


if __name__ == "__main__":
    import sys

    Pair(sys.argv[1], sys.argv[2]).export(sys.argv[3])


def ground(x, y):
    return 0.0
