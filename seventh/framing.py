"""Measure the visible margin in each half of every video, in pixels."""
import argparse
from pathlib import Path
import numpy as np
import actors
from .players import actor, pose, FRAMES, JOBS, HEIGHTS
from .studio import camera
from .run import write_csv


def margins(folder, role, action, h):
    w = actor(role, h)
    name = f'{role}-{action}-{h}'
    with np.load(folder/(name+'.npz'), allow_pickle=False) as z:
        clothes = np.concatenate([z[k] for k in z.files if k.endswith('_vertices')], axis=1)
    values = []
    for f in range(FRAMES):
        m = pose(w, action, f)
        a, target, span, tilt = camera(m, HEIGHTS.index(h))
        rot = actors.rx(tilt) @ actors.ry(np.deg2rad(-a))
        points = np.concatenate([m.body, clothes[f]/m.scale])
        xy = (points-target) @ rot[:2].T * (720/span)
        values.append((287.5+xy[:, 0].min(), 287.5-xy[:, 0].max(),
                       360-xy[:, 1].max(), 360+xy[:, 1].min()))
    if np.min(values) < 1:
        raise ValueError(f'Clipping in {name}')
    return dict(clip=name, frames=len(values), **dict(zip(
        ['left_px', 'right_px', 'top_px', 'bottom_px'], np.round(np.min(values, axis=0), 2))))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('table', type=Path)
    p.add_argument('--gnm', type=Path, default=actors.GNM_DIR)
    a = p.parse_args()
    actors.GNM_DIR = a.gnm
    rows = [margins(a.folder, r, action, h)
            for r, actions in JOBS.items() for action in actions for h in HEIGHTS]
    write_csv(a.table, rows)


if __name__ == '__main__':
    main()
