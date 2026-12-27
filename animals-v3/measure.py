"""Static frame, per-joint and encoded movie measurements. No image manipulation."""

from reel import *
from rig import bird_rig
from motion import pose


def extras():
    result = {}
    for key in ("fat", "old", "lean", "ram", "lion"):
        a, speed = individual(key)
        result[key] = [check(a, speed, "headup" if key == "lion" else "walk")]
    Path("variants.json").write_text(json.dumps(result, indent=2) + "\n")
    result = {}
    for k in grazers.defaults:
        a, v = individual(k)
        result[k] = [check(a, v, g) for g in ("walk", "idle", "turn")]
    Path("grazers.json").write_text(json.dumps(result, indent=1) + "\n")
    result = {}
    for k in birds:
        obj, speed = individual(k)
        h = obj.s.height
        for gait in ("walk", "idle", "turn"):
            slide = err = jump = min_z = 0.0
            planted = {}
            prev = initial = None
            for i in range(96):
                v, f, r = obj.evaluate(i / 24, gait, speed)
                assert len(f) <= 60000 and np.isfinite(v).all() and f.max() < len(v) and f.min() >= 0
                min_z = min(min_z, float(v[:, 2].min()))
                length = np.array(
                    [np.linalg.norm(np.diff(leg[1:5], axis=0), axis=1) for leg in r["legs"].values()]
                )
                joints = np.vstack([*[q for leg in r["legs"].values() for q in leg[:-1]], r["poll"]])
                now = {key: b[0] for key, b in r["legs"].items() if b[-1]}
                assert now
                if i:
                    jump = max(jump, float(np.linalg.norm(joints - prev, axis=1).max() * h))
                    for side in now.keys() & planted.keys():
                        slide = max(slide, float(np.linalg.norm(planted[side] - now[side]) * h))
                    err = max(err, float(abs(length / initial - 1).max()))
                else:
                    initial = length
                prev = joints
                planted = now
            assert slide < 1e-10 and err < 1e-10 and jump < 6.6 * speed / 24 and min_z >= 0
            result[k + "-" + gait] = dict(
                frames=96,
                triangles=len(f),
                min_z=min_z,
                slide_m=round(slide, 10),
                max_change=round(err, 10),
                max_distance=round(jump, 6),
            )
            print(k, gait, result[k + "-" + gait], flush=True)
    Path("birds.json").write_text(json.dumps(result, indent=1) + "\n")


def measures():
    table = {}
    for name in [*collection(), *birds]:
        obj, speed = individual(name)
        if name in birds:
            continue
        s = obj.s
        period = stride(s, speed) * s.height / speed
        rolls = []
        heights = []
        supports = []
        contacts = []
        slip = 0.0
        previous = {}
        for i in range(300):
            t = period * i / 300
            r = pose(s, t, "walk", speed)
            planted = {}
            for key, leg in r["legs"].items():
                tip = r["tips"][key]
                heights.append(tip[2])
                if leg[-1]:
                    planted[key] = tip
                    if key not in previous:
                        if i:
                            contacts.append(key)
                    else:
                        slip = max(slip, float(np.linalg.norm(previous[key] - tip) * s.height))
                    rolls.append(np.arccos(r["rolls"][key][0, 0]))
            supports.append(len(planted))
            previous = planted
        assert slip < 1e-10 and min(supports) >= 2 and max(supports) <= 3
        assert contacts == ["LF", "RH", "RF"], (name, contacts)
        assert max(rolls) > 0.398
        assert 0.06 <= max(heights) <= 0.07 if s.name == "lion" else 0.05 <= max(heights) <= 0.06
        table[name] = dict(
            H=round(s.height, 6),
            v=speed,
            period_s=round(period, 6),
            stride_m=round(period * speed, 6),
            support=[min(supports), max(supports)],
            contact=["LH", *contacts],
            phase_offset=s.rate,
            tip_height_percent=round(100 * max(heights), 4),
            roll_degrees=round(np.degrees(max(rolls)), 3),
            slip_mm=round(1000 * slip, 8),
        )
    assert abs(table["sheep"]["stride_m"] - 0.69) < 0.001
    Path("walk.json").write_text(json.dumps(table, indent=2) + "\n")


def clips():
    results = {}
    for name in ("crossing", "lion", "six", "caravan"):
        path = Path("out/reels", name + ".mp4")
        probe = json.loads(
            subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", path])
        )
        assert len(probe["streams"]) == 1
        s = probe["streams"][0]
        w, h, n = s["width"], s["height"], int(s["nb_frames"])
        assert (
            n == (120 if name == "crossing" else 96)
            and s["r_frame_rate"] == "24/1"
            and float(s["duration"]) == n / 24
        )
        stream = subprocess.check_output(
            ["ffmpeg", "-loglevel", "error", "-i", path, "-pix_fmt", "gray", "-f", "rawvideo", "-"]
        )
        imgs = np.frombuffer(stream, np.uint8).reshape(n, h, w)
        delta = float(abs(np.diff(imgs.mean(axis=(1, 2)))).max())
        assert delta < 6 and not any(np.array_equal(a, b) for a, b in zip(imgs, imgs[1:]))
        # An isolated flash must differ from both neighbours over a sizeable area.
        areas = []
        for i in range(1, n - 1):
            now = imgs[i].astype("i2")
            aa = now - imgs[i - 1]
            bb = now - imgs[i + 1]
            areas.append(float(np.mean(((aa > 40) & (bb > 40)) | ((aa < -40) & (bb < -40)))))
        flashes = sum(a > 0.05 for a in areas)
        assert flashes == 0
        results[name] = dict(
            frames=n,
            width=w,
            height=h,
            seconds=n / 24,
            bytes=path.stat().st_size,
            flashes=flashes,
            largest_isolated_change_percent=round(max(areas) * 100, 5),
            max_luma_change_255=round(delta, 4),
        )
    Path("reels.json").write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    import sys

    for tag in sys.argv[1:] or ["measures", "extras", "clips"]:
        {"measures": measures, "extras": extras, "clips": clips}[tag]()
