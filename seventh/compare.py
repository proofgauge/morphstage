"""Compare the same world coordinates across two different garment topologies."""
import argparse
from pathlib import Path
import numpy as np
from .check import triangles
from .run import write_csv


def lap(path):
    with np.load(path, allow_pickle=False) as take:
        faces = triangles(take['robe_faces'])
        points = take['robe_vertices'][0].astype(float)
    root, b, c = points[faces].transpose(1, 0, 2)
    e, g = b-root, c-root
    area = e[:, 0]*g[:, 2]-e[:, 2]*g[:, 0]

    def height(x, z):
        # Shoot down from just below the desk. Test against the exact mesh.
        with np.errstate(invalid="ignore", divide="ignore"):
            u = ((x-root[:, 0])*g[:, 2]-(z-root[:, 2])*g[:, 0])/area
            v = (e[:, 0]*(z-root[:, 2])-e[:, 2]*(x-root[:, 0]))/area
        ok = (u >= 0) & (v >= 0) & (u+v <= 1)
        y = root[ok, 1]+e[ok, 1]*u[ok]+g[ok, 1]*v[ok]
        return 1000*y[(y < .700) & (y > .300)].max()

    return height


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("legacy", type=Path)
    p.add_argument("new", type=Path)
    p.add_argument("table", type=Path)
    args = p.parse_args()
    old, new = lap(args.legacy), lap(args.new)
    table = []
    for z in range(0, 81, 5):
        row = dict(z_mm=z)
        for label, measure in (("v5", old), ("seventh", new)):
            left, mid, right = [measure(x*.001, z*.001) for x in (-137, 0, 137)]
            row[label+"_minus_x_mm"] = round(left, 2)
            row[label+"_center_mm"] = round(mid, 2)
            row[label+"_plus_x_mm"] = round(right, 2)
            row[label+"_drop_mm"] = round(.5*(left+right)-mid, 2)
        table.append(row)
    write_csv(args.table, table)


if __name__ == "__main__":
    main()
