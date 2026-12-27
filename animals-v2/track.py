"""Track flank luminance in the decoded crossing shot."""

from reel import *
from shapes import unit
from motion import pose


def track():
    path = Path("out/reels/crossing.mp4")
    raw = subprocess.check_output(
        ["ffmpeg", "-loglevel", "error", "-i", path, "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    )
    images = np.frombuffer(raw, np.uint8).reshape(120, 648, 1152)
    back = V([1.6, -11.6, 5.54])
    forward = unit(-back)
    right = unit(np.cross(forward, [0, 0, 1]))
    up = np.cross(right, forward)
    rows = []
    for j, (obj, loc, phase) in enumerate(crossing()):
        luma = []
        for i, im in enumerate(images):
            t = i / 24
            r = pose(obj.s, t, "walk", 0.9, 5, phase)
            h = obj.s.height
            ref = [-0.041, -0.214, 0.865] if j != 10 else [-0.363, -0.142, 0.834]
            target = V([(0.9 * t - 2.25) * 0.316, 0, 0.491])
            diff = (r["center"] + r["tilt"] @ ref) * h + loc - target - back
            k = 1152 * np.linalg.norm(back) / (8.742 * np.dot(diff, forward))
            x = round(576 + k * np.dot(diff, right))
            y = round(324 - k * np.dot(diff, up))
            if not 7 <= x < 1145:
                continue
            luma.append(im[y - 7 : y + 7, x - 7 : x + 7].mean())
        d = np.diff(luma)
        peak = float(np.abs(d).max())
        rows.append(dict(index=j, visible_frames=len(luma), max_luma_step=round(peak, 4)))
        print(rows[-1], flush=True)
    assert all(r["max_luma_step"] < 16 for r in rows)
    Path("flanks.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    track()
