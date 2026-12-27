"""Export a verified hand sequence as a non-pickled NumPy archive."""

import argparse
import csv
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from anatomy import Hand
from grasp import POSES
from sequence import FPS, KNOB, Sequence, handover
from verify import Audit


def export(s, path, report=None):
    h = s.h
    if path.suffix != ".npz" or path.exists():
        raise ValueError("Choose a new .npz path")
    if report is not None and (report == path or report.exists()):
        raise ValueError("Choose a new report path")
    if report is not None:
        with report.open("x", newline="") as fp:
            return write(s, h, path, fp)
    return write(s, h, path, None)


def write(s, h, path, fp):
    audit = Audit(s)
    T, H, N = s.frames, s.count, len(h.mat)
    objects = 0 if not s.prop.contacts else (2 if s.name in ("lamp", "bread") else 1)
    faces = np.repeat(h.tri[None], H, axis=0)
    if s.name in ("pray", "bread"):
        faces[1] = h.tri[:, ::-1]
    radii = np.empty((objects, 3), "f")
    if objects:
        radii[:] = s.prop.r * 0.001
        if not s.prop.r.ndim:
            radii[:, 1] = 0.0
        if s.name == "lamp":
            radii[1] = s.knob.r * 0.001
    plate = np.zeros(N, "u1")
    for j, r in enumerate(h.nail_ranges, 1):
        plate[r] = j
    meta = {
        "schema": "hands.v1",
        "fps": FPS,
        "units": "m",
        "pose": s.name,
        "age": h.age,
        "sex": h.sex,
        "build": h.build,
        "work": h.work,
        "seed": h.seed,
        "triangles": faces,
        "nail_digit": plate,
        "material": h.mat.astype("u1"),
        "albedo_srgb": np.clip(h.color / 255.0, 0, 1).astype("f"),
        "material_xyz": h.tex.astype("f") * 0.001,
        "creases": h.fold.astype("f"),
        "joint_xyz": np.empty((T, H, 5, 4, 3), "f"),
        "angles_deg": np.empty((T, H, 5, 4), "f"),
        "prop_center": np.empty((T, objects, 3), "f"),
        "prop_basis": np.empty((T, objects, 3, 3), "f"),
        "prop_radii": radii,
        "active": np.zeros((T, H, 5), bool),
        "time": np.arange(T, dtype="f") / FPS,
        "gap_mm": np.empty(T, "f"),
        "compression_mm": np.empty(T, "f"),
    }
    with TemporaryDirectory(dir=path.parent) as tmp:
        root = Path(tmp)
        vertices = np.memmap(
            root / "positions", dtype="f", mode="w+", shape=(T, H, N, 3)
        )
        for i in range(T):
            f = s.pose(i)
            row = audit.check(f)
            if fp is not None:
                if i == 0:
                    writer = csv.DictWriter(fp, fieldnames=["frame", *row])
                    writer.writeheader()
                writer.writerow(dict(frame=i, **row))
            if not row["pass"]:
                raise ValueError(
                    f"Contact or motion outside limits at frame {i}. {row}"
                )
            vertices[i] = np.asarray(f.hands) * 0.001
            meta["joint_xyz"][i] = np.asarray(f.skeleton) * 0.001
            meta["angles_deg"][i] = f.angles
            for key in ("gap_mm", "compression_mm"):
                meta[key][i] = row[key]
            for j, (center, basis) in enumerate(f.props[:objects]):
                meta["prop_center"][i, j] = center * 0.001
                meta["prop_basis"][i, j] = basis
            for j in range(H):
                meta["active"][i, j, list(s.prop.contacts)] = True
            if s.name == "lamp":
                c, R = f.props[0]
                meta["prop_center"][i, 1] = (c + R @ KNOB * s.s) * 0.001
                meta["prop_basis"][i, 1] = R
                closed, released = handover(f.u)
                if released > 0:
                    meta["active"][i, 0] = False
                meta["active"][i, 1] = False
                if closed == 1:
                    meta["active"][i, 1, list(s.knob.contacts)] = True
            if s.name == "pray":
                meta["active"][i] = True
        result = audit.result()
        if not result["pass"]:
            raise ValueError(f"Invalid sequence. {result}")
        np.savez(root / "complete.npz", vertices=vertices, **meta)
        del vertices
        # Atomic publication in the same directory, with no overwrite.
        os.link(root / "complete.npz", path)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pose", choices=list(POSES), default="write")
    parser.add_argument("--age", type=int, default=45)
    parser.add_argument("--sex", choices=["m", "f"], default="m")
    parser.add_argument(
        "--build", choices=["thin", "normal", "strong"], default="normal"
    )
    parser.add_argument("--work", type=float, default=0.4)
    parser.add_argument("--seed", type=int, default=3)
    parser.add_argument("--seconds", type=float, default=4.0)
    parser.add_argument("--gnm", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    hand = Hand(args.age, args.sex, args.build, args.work, args.seed, args.gnm)
    s = Sequence(hand, args.pose, args.seconds)
    print(export(s, args.output, args.report))


if __name__ == "__main__":
    main()
