"""Close studies of the exported meshes and a pose check of the source surface."""

from studio import *

# role, bearing, target (X,-Z,Y), image height in m, down slope, caption
shots = [
    ("caravan", -8, [0, -0.17, 0.981], 0.725, 0.084, "斜めの帯と山形の織り"),
    ("regalia", 19, [0, -0.136, 1.508], 0.593, 0.046, "縞頭巾と襟飾り"),
    ("repair", -12, [0.01, -0.15, 0.597], 0.588, 0.091, "当て布と粗い縫い目"),
    ("ephod", 0, [0, -0.193, 1.655], 0.17, -0.017, "額の金札と八文字"),
    ("ephod", 0, [0, -0.252, 1.276], 0.329, 0.058, "肩の留め石と胸の十二石"),
    ("ephod", -7, [0, -0.217, 0.202], 0.226, 0.018, "裾の鈴とざくろ"),
    ("assyria_king", 12, [0, -0.176, 0.778], 0.825, 0.08, "斜めの房飾りと細い帯"),
    ("babylon_king", -18, [0, -0.122, 1.518], 0.716, 0.044, "段のある冠とひげ"),
]
examples = ["regalia", "ephod", "persia_king"]


def detail(i):
    key, a, aim, span, tilt, _ = shots[i]
    g = Stage(decode(ROOT / "models" / (key + ".glb")))
    im = g.render(a, 1280, 920, 7, 7, aim=aim, span=span, tilt=tilt)
    im.save(ROOT / "out" / f"detail{i + 1}.jpg", quality=96, subsampling=0)
    print(key, i + 1, flush=True)


def poses(key):
    w, h = 596, 898
    sheet = Image.new("RGB", (w * 3 + 4, h), "#eee9e0")
    for j, (act, f, angle) in enumerate(
        [("stand", 0, 18), ("walk", 7, 57), ("sit", 23, 42)]
    ):
        m = build(key, act, f, 1.68)
        g = Stage(packed())
        p = g.v[:, :3]
        im = g.render(
            angle,
            w,
            h,
            5,
            5,
            aim=[0, -m.travel * m.scale - 0.125 * m.sit, 0.916],
            span=2.092,
        )
        sheet.paste(im, ((w + 2) * j, 0))
    sheet.save(ROOT / "out" / ("pose-" + key + ".jpg"), quality=94, subsampling=0)
    print(key, flush=True)


if __name__ == "__main__":
    for i in range(len(shots)):
        detail(i)
    for key in examples:
        poses(key)
