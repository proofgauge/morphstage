"""Regenerate the earlier five-character regression suite outside the review ZIP."""

from verify import *


def run():
    engine = Engine()
    for label, opts, speed in catalog():
        a = Animal(**opts)
        dest = Path("out") / label
        dest.mkdir(parents=True, exist_ok=True)
        for name, w, h, mask in [("walk", 960, 540, 0), ("profile", 704, 396, 1)]:
            if (dest / (name + ".mp4")).exists():
                continue
            view = "side" if mask else "track"
            movie(
                dest / (name + ".mp4"),
                FPS,
                w,
                h,
                (
                    engine.animal(a, i / FPS, view, speed=speed, w=w, h=h, samples=2, mask=mask)
                    for i in range(96)
                ),
            )
        print(label, flush=True)
        for view in ("side", "front", "angle", "face"):
            if not (dest / (view + ".jpg")).exists():
                engine.animal(a, 0.3, view, speed=speed, w=1280, h=800, samples=5).save(
                    dest / (view + ".jpg"), quality=92
                )
    for load in ["pack", "rider"]:
        engine.animal(
            Animal("donkey", weight=185, load=load), 0.3, "angle", speed=1.22, w=1280, h=800, samples=4
        ).save("out/donkey/" + load + ".jpg", quality=92)
    for g in ["roar", "low", "sit"]:
        engine.animal(
            Animal("lion", weight=184),
            3.73 if g == "sit" else 2,
            "angle",
            g,
            1.14,
            w=1280,
            h=800,
            samples=4,
        ).save("out/lion/" + g + ".jpg", quality=92)
    if not Path("out/herd.mp4").exists():
        members = herd(5)
        movie(
            "out/herd.mp4",
            FPS,
            960,
            540,
            (herd_view(engine, members, i / FPS, 0.91, 960, 540) for i in range(96)),
        )
    videos()


if __name__ == "__main__":
    run()
