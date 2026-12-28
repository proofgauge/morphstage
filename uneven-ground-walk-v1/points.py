"""Read a recorded tick using Python alone, or export a new height-field run."""

from pathlib import Path
import argparse
import csv
import json

DATA = Path(__file__).with_name("tracks.csv")


def sample(name="climb", frame=0, actor=0, source=DATA):
    """Return named world landmarks, gaze point and weight-bearing foot flags."""
    with Path(source).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if (row["case"], int(row["frame"]), int(row["actor"])) != (
                name,
                frame,
                actor,
            ):
                continue
            joints = {
                k[:-2]: tuple(float(row[k[:-1] + a]) for a in "xyz")
                for k, v in row.items()
                if k.endswith("_x") and v
            }
            return dict(
                time=frame / 24,
                left=bool(int(row["lockL"])),
                right=bool(int(row["lockR"])),
                points=joints,
            )
    raise IndexError((name, frame, actor))


def generate(config, output):
    """Explicitly requires the verified model. Only relative map paths are accepted."""
    from examples import Take
    from walk import Walk, Person
    from ground import Map
    from audit import NAMES, inspect

    root = Path(config)
    settings = json.loads(root.read_text(encoding="utf-8"))
    m = settings["map"]
    picture = Path(m["image"])
    if picture.is_absolute() or ".." in picture.parts:
        raise ValueError("place the map with the configuration")
    surface = Map.png(
        root.parent / picture,
        m["cell"],
        m["origin"],
        m["metres_per_code"],
        m.get("material", "stone"),
        m.get("offset", 0.0),
    )
    person = Person(**settings.get("person", {}))
    walker = Walk(
        surface,
        settings["path"],
        person,
        sideways=settings.get("sideways", False),
        rest=settings.get("rest"),
        paired=settings.get("paired"),
    )
    t = Take("custom", (walker,), (0,), walker.frames, 0.0, 0.0)
    import io

    data = io.StringIO()
    out = csv.writer(data, lineterminator="\n")
    out.writerow(
        [
            "case",
            "frame",
            "actor",
            "lockL",
            "lockR",
            *[
                name + "_" + axis
                for name in NAMES + ["focus", "tip", "grip"]
                for axis in "xyz"
            ],
        ]
    )
    result = inspect(t, out)
    if not result["pass"]:
        raise ValueError("登れない — " + str(result))
    with Path(output).open("x", encoding="utf-8", newline="") as stream:
        stream.write(data.getvalue())
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    sub = cli.add_subparsers(required=True, dest="mode")
    read = sub.add_parser("read")
    read.add_argument("case")
    read.add_argument("frame", type=int)
    read.add_argument("--actor", type=int, default=0)
    read.add_argument("--source", default=DATA)
    run = sub.add_parser("generate")
    run.add_argument("config")
    run.add_argument("output")
    args = cli.parse_args()
    if args.mode == "generate":
        print(json.dumps(generate(args.config, args.output)))
    else:
        print(json.dumps(sample(args.case, args.frame, args.actor, args.source)))
