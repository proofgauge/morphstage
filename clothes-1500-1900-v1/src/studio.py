"""Render the distributed GLB files. Store skin and tone measurements separately."""

from pose import *
from plates import *
from motion import write

out = ROOT / "work/album"
out.mkdir(parents=True, exist_ok=True)
details = [
    ("faculty-1600", 21, 1.55, 0, 2.44, "黒い四つ角の帽子とひだ襟"),
    ("friar-1520", 35, 1.097, 0, 3.55, "頭巾、革の帯、ひじのしわ"),
    ("matron-1520", 166, 1.543, 0, 2.12, "頭布の背面とひも"),
    ("guard-1520", -31, 1.196, 0, 2.33, "胸当ての擦り傷と留め具"),
    ("guard-1520", 55, 0.50, 0, 1.98, "膝の前だけを覆う鉄板"),
    ("puritan-1630", 26, 1.357, 0, 3.21, "白い襟と黒い身頃、暗い室内"),
    ("lady-1760", -25, 1.392, 0, 3.74, "巻き髪と袖の重ね"),
    ("mill-1870", -124, 1.159, -0.128, 2.22, "仕事着のつぎ当てと縫い糸"),
]


def camera(a, z=0.944, x=0, reach=5.7, scale=1):
    angle = pi * a / 180
    look = V([x, 0, z]) * scale
    eye = look + V([reach * sin(angle), -reach * cos(angle), 0.174]) * scale
    return eye, look, 18 / np.tan(14.21 * pi / 360)


def image(cam, w, h, night=False, aa=4, ao=6):
    o, d, lens = cam
    v = V([*o, *d, 360 / pi * np.arctan(18 / lens)], "f")
    lib.prepare(w, h, ao, aa, int(night), ptr(v))
    pixels = np.empty((h, w, 3), "B")
    sky = [0.132, 0.192, 0.32, 0.81, 0.822, 0.831]
    if night:
        lamp = [
            *unit(V([-0.79, -1.0, 0.552])),
            0.613,
            0.406,
            0.293,
            0.49,
            0.53,
            0.647,
            *sky,
            0.97,
            0,
            4,
            0,
            0,
            0.296,
        ]
    else:
        lamp = [
            *unit(V([-0.783, -1.162, 1.341])),
            1.264,
            1.105,
            1.06,
            0.371,
            0.41,
            0.49,
            *sky,
            0.742,
            0,
            1,
            0,
            0,
            0.196,
        ]
    data = V(lamp, "f")
    lib.render(ptr(data), 6, ptr(pixels))
    return Image.fromarray(pixels)


def save(im, name):
    im.save(out / (name + ".jpg"), quality=93, subsampling=0, optimize=True)


def render(name):
    scene(name)
    scale = size(name) / 1.7
    # Keep all adults at the same scale and each child's whole form visible.
    im = Image.new("RGB", (1584, 792))
    for j, a in enumerate([0, 90, 180]):
        view = camera(a, scale=scale)
        im.paste(image(view, 528, 792, aa=3, ao=5), (528 * j, 0))
    save(im, name)
    print(name, flush=True)


def closeups():
    for i, (name, a, z, x, r, _) in enumerate(details):
        scene(name)
        img = image(camera(a, z, x, r), 1008, 900, night=i == 5, aa=5, ao=9)
        save(img, "detail-%02d" % (i + 1))
        print(i + 1, flush=True)


def tone():
    rows = []
    for name, white, black in [
        ("faculty-1600", "ruff fan selvage", "sleeve gown stole"),
        ("trader-1600", "ruff fan selvage", "sleeve doublet"),
        ("puritan-1630", "cape", "doublet sleeve"),
        ("coif-1630", "cape", "doublet sleeve dress"),
        ("preacher-1760", "tabs neckband", "coat sleeve"),
    ]:
        scene(name)
        img = image(camera(19, 1.303, 0, 3.03), 512, 588, True, aa=4)
        save(img, "night-" + name)
        indices = np.empty((img.height, img.width), "i")
        lib.identify(ptr(indices))
        level = np.asarray(Image.open(out / f"night-{name}.jpg").convert("L"))
        for kind, keys in [("white", white), ("black", black)]:
            mask = np.isin(indices, [labels.index(k) + 1 for k in keys.split()])
            v = level[mask]
            stats = np.percentile(v, [1, 10, 50, 90, 99])
            row = [
                name,
                kind,
                len(v),
                *np.round(stats, 2),
                np.count_nonzero((v < 6) | (v > 249)),
            ]
            print(*row, flush=True)
            rows.append(row)
    write(
        ROOT / "night.csv",
        [
            [
                "role",
                "tone",
                "pixels",
                "p01",
                "p10",
                "median",
                "p90",
                "p99",
                "near_clip",
            ],
            *rows,
        ],
    )
    for name, kind, count, p1, p10, p50, p90, p99, loss in rows:
        assert (
            count > 450
            and p1 >= 9
            and p99 < 245
            and loss / count < 0.01
            and p90 - p10 >= 8
        ), (name, kind)
        assert p50 > 95 if kind == "white" else 18 <= p50 <= 88, (name, kind, p50)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--night"]:
        tone()
    elif args == ["--detail"]:
        closeups()
    else:
        for name in args or catalog:
            render(name)
