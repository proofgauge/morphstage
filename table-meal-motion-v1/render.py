from program import *
import ctypes as C
from PIL import Image
from math import pi, cos, sin


class Cast(C.Structure):
    _fields_ = [
        ("mode", C.c_int),
        ("count", C.c_int),
        ("seat", C.c_float),
        ("height", C.c_float),
        ("width", C.c_float),
        ("ends", C.c_float * 2),
        ("seed", C.c_uint),
    ]


def ptr(m):
    assert m.flags.c_contiguous
    return C.c_void_p(m.ctypes.data)


def init(a):
    lib = C.CDLL(str(ROOT / "work/meal.so"))
    a.native = lib
    a.cast = Cast(a.mode, a.n, a.seat, a.h, a.width, (C.c_float * 2)(*a.ends), a.seed)
    a.xyz, a.human, a.cues, a.things = [
        np.ascontiguousarray(x, dtype="f") for x in [a.places, a.j, a.e, a.obj]
    ]


def camera(a, t, wide=False):
    x = a.lead
    if wide:
        size = 2 * max(abs(a.places[:, 0])) + 1.211
        if a.mode == 4:
            size += 0.62
        center = [
            0 if a.mode != 4 else 0.1,
            -np.max(a.ends) * 0.435 if a.mode != 4 else -0.311,
            0.38 + a.h * 0.32,
        ]
        return lens(center, size * 1.26, 0.141, 0.593 if a.n < 10 else 0.839)
    # Each row gives time, look-at position, horizontal span at focus, azimuth and elevation.
    tracks = {
        "dip": [
            (0, [x - 0.01, -0.221, 0.36, 1.812, 0.556, 0.458]),
            (3.243, [x - 0.033, -0.411, 0.328, 0.994, 0.329, 0.568]),
            (6.49, [x - 0.057, -0.211, 0.377, 1.561, 0.251, 0.39]),
        ],
        "split": [
            (0, [x, -0.21, 0.443, 1.619, -0.183, 0.281]),
            (2.812, [x, -0.31, 0.503, 0.712, -0.214, 0.337]),
            (3.441, [x, -0.307, 0.498, 0.733, -0.201, 0.346]),
            (6.19, [x, -0.258, 0.454, 1.501, -0.032, 0.339]),
        ],
        "offer": [
            (0, [-0.201, -0.23, 1.002, 1.692, -0.18, 0.308]),
            (3.292, [0, -0.447, 0.99, 0.926, -0.027, 0.345]),
            (6.84, [0.247, -0.241, 1.012, 1.71, 0.104, 0.304]),
        ],
        "decant": [
            (0, [x, -0.273, 0.977, 1.54, 0.416, 0.241]),
            (3.45, [x, -0.452, 0.986, 1.027, 0.73, 0.223]),
            (6.42, [x, -0.272, 0.991, 1.531, 0.562, 0.211]),
        ],
        "drink": [
            (0, [-0.186, -0.261, 1.016, 1.748, 0.139, 0.179]),
            (2.342, [x, -0.166, 1.134, 0.914, 0.526, 0.139]),
            (5.353, [0, -0.428, 0.958, 0.73, 0.23, 0.362]),
            (8.719, [0.152, -0.22, 1.016, 1.772, 0.074, 0.194]),
        ],
        "wash": [
            (0, [-0.089, -0.246, 0.65, 2.492, -0.18, 0.32]),
            (2.837, [-0.065, -0.453, 0.358, 1.218, -0.434, 0.351]),
            (6.63, [-0.027, -0.487, 0.327, 1.014, -0.569, 0.483]),
            (10.371, [-0.054, -0.364, 0.761, 1.162, -0.212, 0.143]),
            (13.303, [-0.034, -0.279, 0.681, 2.49, -0.143, 0.292]),
        ],
    }
    v = value(np.array([t]), *tracks[a.action])[0]
    return lens(v[:3], *v[3:])


def lens(center, w, yaw, el):
    eye = np.asarray(center) + np.array([sin(yaw) * cos(el), -cos(yaw) * cos(el), sin(el)]) * (w / 0.59)
    return np.float32([*eye, *center, 0.59, 0])


def frame(a, i, width=832, aa=1, wide=False, threads=2, custom=None):
    if not hasattr(a, "native"):
        init(a)
    cam = custom if custom is not None else camera(a, a.t[i], wide)
    pic = np.empty((width * 9 // 16, width, 3), np.uint8)
    a.native.paint(
        C.byref(a.cast),
        ptr(a.xyz),
        ptr(a.human[i]),
        ptr(a.cues[i]),
        len(a.prop),
        ptr(a.things[i]),
        ptr(cam),
        width,
        len(pic),
        aa,
        threads,
        ptr(pic),
    )
    return pic


if __name__ == "__main__":
    import sys, time

    for k in sys.argv[1:] or SCENES:
        a = Plan(k)
        s = time.time()
        for h, t in enumerate(a.keys):
            image = frame(a, round(t * 24), 896, 1, False, 2)
            Image.fromarray(image).save(f"work/{k}-{h}.jpg", quality=96)
        image = frame(a, round(a.keys[2] * 24), 896, 1, True, 2)
        Image.fromarray(image).save(f"work/{k}-wide.jpg", quality=96)
        print(k, round((time.time() - s) / 5, 3), flush=True)
