"""Check presentation timestamps, visible head motion and temporal jumps after encoding."""

from movie import *
from measure import write, norm


def samples(tag, n):
    key = tag[: -len(str(n))]
    eye, look, w, ortho = camera(key, n)
    eye = np.array(eye)
    aim = np.array(look) - eye
    aim = aim / np.linalg.norm(aim)
    right = np.cross(aim, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, aim)
    pts = np.load(ROOT / "points" / (tag + ".npz"))["xyz"]
    v = pts[:, :, 3] - eye
    z = v @ aim
    screen = np.stack([v @ right, -v @ up], axis=2) / (w * (1.0 if ortho else z[..., None]))
    return screen + np.array([0.5, 0.28125])


def measure(k, n):
    tag = k + str(n)
    name = str(SHOW / (tag + ".mp4"))
    cfg = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_streams",
                "-show_entries",
                "frame=best_effort_timestamp_time",
                "-of",
                "json",
                name,
            ]
        )
    )
    stream = cfg["streams"][0]
    w = stream["width"]
    h = stream["height"]
    assert stream["avg_frame_rate"] == "24/1" and abs(float(stream["duration"]) - 10) < 1.0e-6
    ts = np.array([float(x["best_effort_timestamp_time"]) for x in cfg["frames"]])
    assert len(ts) == TICKS and abs(ts - np.arange(TICKS) / FPS).max() < 1.0e-6
    frames = np.loadtxt(ROOT / "work" / (tag + ".csv"), delimiter=",")
    assert len(frames) == TICKS and frames.shape[1] == n + 1
    coords = samples(tag, n) * w
    minspan = float(np.min(norm(np.ptp(coords, axis=0))))
    head_samples = frames[:, 1:]
    if k == "terrace":
        assert (head_samples > 0).all() and minspan > 4
    with sp.Popen(
        ["ffmpeg", "-v", "error", "-threads", "2", "-i", name, "-vf", "format=gray", "-f", "rawvideo", "-"],
        stdout=sp.PIPE,
    ) as pipe:
        high = peak = 0.0
        for j in range(TICKS):
            data = np.frombuffer(pipe.stdout.read(w * h), dtype="u1").reshape(h, w)
            if j:
                delta = np.subtract(data, prev, dtype=np.int16)
                peak = max(peak, np.abs(delta).mean() / 255.0)
                if j > 1:
                    high = max(
                        high, ((np.minimum(abs(dd), abs(delta)) >= 38) & (np.abs(dd + delta) <= 10)).mean()
                    )
                dd = delta
            prev = data
    assert pipe.returncode == 0 and peak < 0.06 and high < 0.005, (tag, peak, high)
    assert frames[:, 0].max() < 2.0, (tag, frames[:, 0].max())
    result = [
        tag,
        w,
        h,
        len(ts),
        round(frames[:, 0].max(), 5),
        round(peak, 7),
        round(high, 7),
        round(minspan, 3),
        int(np.min(head_samples)),
        int(np.sum((head_samples > 0).all(0))),
    ]
    print(*result, flush=True)
    return result


if __name__ == "__main__":
    rows = [measure(k, n) for k, n in CASES if len(sys.argv) == 1 or k + str(n) in sys.argv]
    if len(rows) == len(CASES):
        write(
            "movies.csv",
            "film width height frames longest_render_s mean_abs_change_max opposing_pixel_ratio_max min_nose_diagonal_px least_head_samples heads_visible_all_frames",
            rows,
        )
