from audit import *
import ctypes as C, subprocess
from PIL import Image

lib = C.CDLL(str(ROOT / "work/light.so"))


def ptr(a):
    return C.c_void_p(a.ctypes.data)


def box(o, d):
    points = []
    for i in range(3):
        a, b, c = np.roll(np.eye(3), i, axis=0)
        for k in (-1, 1):
            u, v = np.meshgrid([-1, 1], [-1, 1])
            p = V(o) + V(d) * 0.5 * (u[..., None] * a + v[..., None] * b * k + c * k)
            points.append(p)
    return points


def layout(k, show_guides=True):
    sc = frame(k)
    arrays = []
    faces = []
    st = []
    color = []
    mats = []
    off = 0

    def put(p, uv, c, kind):
        nonlocal off
        f = cloth_grid(k, *p.shape[:2]) if kind in (1, 2) else grid(*p.shape[:2])
        faces.append(f + off)
        mats.append(np.full(len(f), kind))
        st.append(np.broadcast_to(uv, p.shape).reshape(-1, 3))
        color.append(np.broadcast_to(c, p.shape).reshape(-1, 3))
        off += p.size // 3

    for p, uv, j in sc.sheet:
        put(p, uv, ([0.877, 0.791, 0.63] if j == 1 else [0.889, 0.826, 0.697]), j)
    if show_guides or k not in ("roll", "spread", "fold"):
        for p, tint in sc.hand:
            put(p, 0, tint, 0)
    if k in KEYS[:3]:
        mid, w = (1.236, 2.83) if k == "roll" else (2.2, 4.716)
        blocks = [([mid, 0, -0.053], [w, 1.106, 0.106])]
        for x in [mid - w * 0.43, mid + w * 0.43]:
            for y in [-0.421, 0.421]:
                blocks.append(([x, y, -0.428], [0.114, 0.114, 0.812]))
        for y in [-0.438, 0.438]:
            blocks.append(([mid, y, -0.145], [w - 0.251, 0.108, 0.103]))
        for o, d in blocks:
            for p in box(o, d):
                put(p, 0, 0, 3)
                arrays.append(p.reshape(-1, 3))
    rest = np.vstack(arrays) if arrays else np.empty((0, 3))
    return (
        rest,
        np.vstack(faces).astype("i"),
        np.vstack(st).astype("f"),
        np.ascontiguousarray(np.vstack(color), "f"),
        np.concatenate(mats).astype("i"),
    )


def camera(k, t):
    p = 1.03 * t
    if k == "roll":
        x = 0.169 + 2.147 * sweep(0.24, 3.61, t)
        return ([x + 0.602, -1.024, 0.41], [x - 0.026, -0.102, 0.047], 59)
    if k == "touch":
        x = 0.674 + 0.122 * sweep(0.36, 3.64, t)
        return ([x + 0.278, -0.878, 0.297], [x - 0.021, -0.449, 0.081], 44)
    if k == "fold":
        q = 0.132 + 0.868 * sweep(0.18, 3.83, t)
        x = L - (L + 0.0202) * q + 0.169
        return ([x + 0.768, -1.48, 0.884], [x + 0.103, -0.078, 0.063 + 0.127 * sin(pi * q)], 59)
    if k == "arms":
        return ([0.437, p - 2.34, 1.31], [0, p - 0.029, 0.679], 62)
    if k == "shoulder":
        return ([-1.115, p - 1.772, 1.571], [0, p, 0.933], 64)
    if k == "spread":
        return ([1.01, -3.73, 1.987], [2.50, 0, 0.37], 65)
    if k == "breeze":
        return ([2.071, -1.274, 0.472], [1.593, -0.089, 0.024], 66)
    if k == "dawn":
        return ([-1.27, -1.02, 1.03], [0.403, 0.0, 0.026], 51)


def sun(k, t):
    if k == "dawn":
        return [-0.699, 0.741, 0.129 + 0.013 * t]
    if k in ("arms", "shoulder"):
        return [-0.32, -1.18, 0.462]
    return [-0.893, 0.124, 0.502]


def render(k, i, points, scene, w=608, h=342, aa=1, ao=5, cam=None):
    rest, f, st, c, mat = scene
    p = np.ascontiguousarray(np.vstack([points[: len(st) - len(rest)], rest]), "f")
    lib.set(len(p), len(f), ptr(p), ptr(f), ptr(st), ptr(c), ptr(mat))
    t = i / HZ
    eye, look, fov = cam or camera(k, t)
    cfg = V([*eye, *look, fov, t, *sun(k, t)], "f")
    a = np.empty((h, w, 3), "B")
    lib.render(w, h, aa, ao, KEYS.index(k), ptr(cfg), ptr(a))
    return a


def save(dest, a):
    Image.fromarray(a).save(dest, quality=95, subsampling=0)


def draft(k):
    scene = layout(k)
    for i, p in enumerate(decode(k)):
        if i in (0, 85, 190):
            save(ROOT / "work" / f"{k}{i}.jpg", render(k, i, p, scene))


if __name__ == "__main__":
    for k in sys.argv[1:] or KEYS:
        start = time.perf_counter()
        draft(k)
        print(k, round(time.perf_counter() - start, 2), flush=True)
