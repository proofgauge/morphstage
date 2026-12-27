"""Four pose examples. Furniture and the pen are only scale cues on these plates."""

from studio import *

demos = ["friar-1520", "puritan-1630", "lady-1760", "nurse-1880"]


def add_guides(model, a, p, write):
    seat = 0.393
    model.brick("bench", [0, 0.008, seat - 0.021], [0.691, 0.421, 0.042], wood, FLAT)
    for x in [-0.289, 0.289]:
        for y in [-0.16, 0.159]:
            model.brick(
                "support",
                [x, y, (seat - 0.042) * 0.5],
                [0.052, 0.052, seat - 0.042],
                hide,
                FLAT,
            )
    if write:
        hand = p[(a.names == "form-hand") & (p[:, 0] > 0)]
        tip = hand.mean(0) + V([-0.041, -0.047, -0.066])
        model.bar(
            "reed", tip, tip + V([0.095, 0.028, 0.216]), 0.0018, caramel, TAR, 9, 0.007
        )
        model.brick(
            "paper",
            [tip[0] - 0.027, tip[1] - 0.057, tip[2] - 0.002],
            [0.26, 0.215, 0.004],
            cream,
            FLAT,
        )
        model.brick(
            "desk", [0, tip[1] - 0.101, tip[2] - 0.019], [0.882, 0.32, 0.031], bark, TAR
        )
        for x in [-0.401, 0.401]:
            model.brick(
                "desk-leg",
                [x, tip[1] - 0.189, tip[2] / 2 - 0.02],
                [0.06, 0.104, tip[2] - 0.04],
                hide,
                TAR,
            )


def demo(name):
    a = player(name)
    sheet = Image.new("RGB", (4 * 425, 638))
    for i, action in enumerate(ACTIONS):
        p = a.frame(action, 9)
        assert a.check(p) == 0
        obj = a.dressed(p)
        if i >= 2:
            add_guides(obj, a, p, action == "write")
        obj.save("../work/example")
        scene("../work/example")
        o, d, lens = camera(
            [16, 54, 78, 41][i],
            z=0.944 if i < 2 else 0.761,
            reach=5.73 if i < 3 else 5.91,
        )
        if i >= 2:
            o[1] -= 0.169
            d[1] -= 0.169
            if i == 3:
                o[2] += 0.741
        sheet.paste(image((o, d, lens), 425, 638, aa=3, ao=5), (425 * i, 0))
    save(sheet, "act-" + name)


if __name__ == "__main__":
    for name in sys.argv[1:] or demos:
        demo(name)
