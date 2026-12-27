"""Generate a checked GNM Body 4.0 point cache (metres, 24 Hz, Y up, +Z front)."""

import argparse
from pathlib import Path
import numpy as np
from audit import Audit, problems, summary
from cases import JOIN
from rig import Body
from score import ACTIONS, FPS, PROPS, SEATS, Score
from verify import save


def program(name, seconds):
    if name == "joined":
        return JOIN
    if ":" not in name:
        if name not in ACTIONS:
            raise ValueError(f"Use one of {', '.join(ACTIONS)} or joined")
        return [(name, seconds)]
    return [(action, float(t)) for action, t in (s.split(":") for s in name.split(","))]


def export(score, dest, report=None):
    """Stream validated arrays into an uncompressed NPZ, keeping two frames in RAM."""
    import zipfile
    import tempfile

    w = score.actor
    if dest.exists() or (report and report.exists()):
        raise FileExistsError("Choose fresh output paths")
    if report and report.resolve() == dest.resolve():
        raise ValueError("Report and output must differ")
    metadata = {
        k: []
        for k in [
            "joints",
            "object_position",
            "object_axes",
            "action",
            "prop",
            "contacts",
        ]
    }
    with tempfile.TemporaryDirectory(dir=dest.parent) as d:
        data = Path(d) / "body.npy"
        cache = np.lib.format.open_memmap(
            data, mode="w+", shape=(score.frames, 37105, 3), dtype="<f4"
        )

        def stream(cache):
            for i, f in enumerate(score):
                cache[i] = f.body
                for k, value in zip(
                    metadata,
                    (
                        f.joints,
                        f.object_pos,
                        f.object_rot,
                        f.name,
                        f.prop,
                        [f.body[w.soles[s], 1].min() <= 0.0015 for s in (-1, 1)],
                    ),
                ):
                    metadata[k].append(value)
                yield f

        rows = Audit(w).check(score, stream(cache))
        cache.flush()
        del cache
        if report:
            save(report, rows)
        faults = list(problems(rows))
        if faults:
            raise ValueError(f"{len(faults)} failed frames. First: {faults[0]}")
        # Write complete, tested geometry only. No model files or pickles.
        out = Path(d) / "cache.npz"
        np.savez(out, fps=FPS, scale=w.scale, **metadata)
        with zipfile.ZipFile(out, "a") as z:
            z.write(data, "body.npy")
        dest.hardlink_to(out)
    return summary(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", help="name, joined, or name:seconds,name:seconds,...")
    parser.add_argument("output", type=Path)
    parser.add_argument("--seconds", type=float, default=4)
    parser.add_argument("--height", type=float, default=1.70)
    parser.add_argument("--age", type=int, default=25)
    parser.add_argument("--weight", type=float, default=68)
    parser.add_argument("--seed", type=int, default=4)
    parser.add_argument("--turn", type=float, default=70, help="turn in degrees")
    parser.add_argument("--seat", choices=SEATS, default="chair")
    parser.add_argument("--prop", choices=PROPS, default="scroll")
    parser.add_argument("--target", type=float, nargs=3, default=(0.45, 1.56, 1.60))
    parser.add_argument("--gnm", type=Path)
    parser.add_argument("--report", type=Path)
    a = parser.parse_args()
    w = Body(a.height, a.age, a.weight, a.seed, a.gnm)
    s = Score(w, program(a.action, a.seconds), a.seat, a.prop, a.turn, a.target)
    print(export(s, a.output, a.report))


if __name__ == "__main__":
    main()
