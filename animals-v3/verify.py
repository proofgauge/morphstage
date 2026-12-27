"""Rebuild geometry at movie resolution, inspect poses and validate encoded previews."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
from animal import *
from PIL import Image
from motion import SEAT, unit, pose


def catalog():
    return [
        ("sheep", dict(wool=0.89), 1.1),
        ("lamb", dict(age=0.4, weight=19, dirty=0.17, seed=11), 0.86),
        ("donkey", dict(kind="donkey", weight=185), 1.22),
        ("lion", dict(kind="lion", weight=184), 1.14),
        ("lioness", dict(kind="lion", female=True, weight=125, seed=19), 1.14),
    ]


def check(obj, speed, gait, offset=0):
    s = obj.s
    prev = None
    sliding = 0.0
    lower = 1.0
    interval = 10.0
    fur = 0.0
    stepmax = 0.0
    jumps = 0
    n = 96
    nv = nf = None
    bone_error = 0.0
    counts = []
    toe_error = 0.0
    taps = []
    support = {}
    from tracecoat import FrameCheck

    tracker = FrameCheck(speed) if gait == "walk" else None
    for i in range(n):
        t = i / FPS
        v, f, r = obj.evaluate(t, gait, speed, 4, offset)
        if tracker is not None:
            tracker.visit(obj, v, f)
        lower = min(lower, float(v[:, 2].min()))
        assert np.isfinite(v).all() and f.min() >= 0 and f.max() < len(v)
        pos = r["legs"]
        assert len(f) <= 60000
        counts.append(sum(k[-1] for k in pos.values()))
        if gait in ("walk", "low"):
            assert 2 <= counts[-1] <= 3
        lengths = np.array(
            [
                np.linalg.norm(np.diff([*leg[1:6], r["tips"][key]], axis=0), axis=1)
                for key, leg in pos.items()
            ]
        )
        if not i:
            initial = lengths
        bone_error = max(bone_error, float(abs(lengths / initial - 1).max()))
        assert bone_error < 1e-10
        if not i:
            data = bones(obj, r, t)
            assert tuple(map(len, data["spine"].values())) == s.vertebrae
            if s.name == "donkey":
                assert np.allclose(
                    data["seat"], (r["center"] + r["tilt"] @ SEAT) * s.height, atol=0.000001
                )
        # A rigid sample of the actual hair vertices, transformed back onto the trunk.
        if gait == "walk" and hasattr(obj, "hide"):
            fur = max(fur, tracker.drift)
        elif gait == "walk":
            b = len(obj.pieces[0][0])
            idx = np.arange(b - 1, b - 1 - min(50300, b), -49)
            locked = (v[idx, :3] / s.height - r["center"]) @ r["tilt"]
            rest = obj.pieces[0][0][idx, :3]
            if s.name == "lion":
                x, y, z = rest.T
                for label, side in [("LF", 1), ("RF", -1)]:
                    q = (r["legs"][label][1] - r["center"]) @ r["tilt"]
                    mask = np.exp(
                        -(((x - q[0] + 0.34 * (z - 0.9)) / 0.11) ** 2)
                        - ((y - side * 0.133) / 0.121) ** 2
                        - ((z - 0.85) / 0.235) ** 2
                    )
                    locked -= mask[:, None] * (V([0, side * 0.017, 0.051 + q[2] - 0.9]) @ r["tilt"])
            fur = max(fur, float(np.linalg.norm(locked - rest, axis=1).max()) * s.height)
        feet = []
        for label, (base, *pieces, planted) in pos.items():
            assert abs(base[2]) < 1e-9 if planted else base[2] > 0
            if planted:
                tip = r["tips"][label]
                # Direct transform of the actual mesh vertex at the toe.
                foot = obj.pieces[3][0][:, :3]
                front = foot[foot[:, 2] < 1e-6, 0].max()
                assert abs(front - s.tip) < 1e-6, (s.name, front, s.tip)
                toe_error = max(toe_error, abs(tip[2]))
                index = np.flatnonzero((foot[:, 2] < 1e-6) & (foot[:, 0] == front))[0]
                start = sum(
                    nv
                    for nv, _ in obj.chunks[
                        : (6 + list(pos).index(label))
                        if hasattr(obj, "hide")
                        else 7 + 2 * list(pos).index(label)
                    ]
                )
                actual = v[start + index, :3]
                assert abs(actual[2]) < 1e-7 and abs(actual[0] - tip[0] * s.height) < 2e-6
                if label in support:
                    sliding = max(sliding, float(np.linalg.norm(base - support[label])) * s.height)
                else:
                    support[label] = base
                    if i:
                        taps.append(label)
            elif label in support:
                del support[label]
            feet.append([base, *pieces])
        assert support, (gait, "no support", i)
        if gait in ("walk", "stop", "low"):
            width = np.ptp(obj.pieces[3][0][:, 0])
            for side in ("L", "R"):
                gap = pos[side + "F"][0][0] - pos[side + "H"][0][0] - width
                interval = min(interval, float(gap) * s.height)
        joints = V(feet).reshape(-1, 3)
        joints = np.vstack([joints, r["center"], r["poll"], obj.tail_points(r, t)])
        if prev is not None:
            delta = np.linalg.norm(joints - prev, axis=1)
            stepmax = max(stepmax, float(delta.max() * s.height))
            # Lipschitz bound for a swinging foot, including the change in swing timing.
            limit = 6.6 * speed / FPS if gait in ("walk", "stop", "low") else 0.126 * s.height
            if delta.max() * s.height > limit:
                jumps += 1
            assert len(v) == nv and len(f) == nf
        prev = joints
        nv, nf = len(v), len(f)
    if gait in ("walk", "low"):
        order = ["LH", "LF", "RH", "RF"]
        assert len(taps) >= 8 and all(
            order[(order.index(a) + 1) % 4] == b for a, b in zip(taps, taps[1:])
        ), taps
    if gait == "stop":
        assert len(support) == 4
    result = dict(
        gait=gait,
        triangles=nf,
        bone_fraction=round(bone_error, 12),
        support=[min(counts), max(counts)],
        frames=n,
        slide_mm=round(1000 * sliding, 6),
        min_z_mm=round(1000 * lower, 6),
        closest_toe_clearance_mm=round(1000 * interval, 3) if interval < 10 else None,
        jump_frames=jumps,
        max_joint_travel_mm=round(stepmax * 1000, 3),
        fur_drift_mm=round(1000 * fur, 6) if gait == "walk" else None,
        contacts=taps[:8],
    )
    if tracker is not None:
        result["coat"] = tracker.report()
    print(s.name, obj.load, result, flush=True)
    assert (
        sliding < 1.0e-10
        and toe_error < 1e-10
        and sliding <= 0.005
        and lower >= 0
        and jumps == 0
        and fur < 0.00001
        and interval > 0
    ), result
    return result


def geometry():
    results = {}
    for label, settings, speed in catalog():
        obj = Animal(**settings, lod=0.57 if label in ("sheep", "lamb") else 0.78)
        gaits = ["walk", "stop", "lie", "rise", "turn", "idle"] + (
            ["low", "sit", "roar"] if obj.s.name == "lion" else ["graze"]
        )
        results[label] = [check(obj, speed, gait) for gait in gaits]
    for load in ["pack", "rider"]:
        obj = Animal("donkey", weight=185, load=load, lod=0.78)
        results[load] = [check(obj, 1.22, g) for g in ("walk", "stop", "idle")]
    flock = herd(5)
    assert len(flock) == 20
    results["herd"] = [check(obj, 0.91, "walk", offset) for obj, _, offset in flock]
    for i in range(96):
        v, f = person(i / 24, 0.63, speed=0.91)
        assert v[:, 2].min() >= 0
    Path("geometry.json").write_text(json.dumps(results, indent=1) + "\n")


def proof():
    files = []
    for label, _, _ in catalog():
        for view in ["side", "front", "angle", "face"]:
            files.append(Path(label, view + ".jpg"))
        files.extend([Path(label, "walk.mp4"), Path(label, "profile.mp4")])
    files.extend(
        [
            Path("herd.mp4"),
            Path("donkey/pack.jpg"),
            Path("donkey/rider.jpg"),
            Path("lion/roar.jpg"),
            Path("lion/sit.jpg"),
            Path("lion/low.jpg"),
        ]
    )
    return files


def patch_luma(label, pixels):
    # Average luminance in a moving square centred on the same flank landmark.
    _, options, speed = next(row for row in catalog() if row[0] == label)
    s = Animal(**options, lod=0.12).s
    _, h, w = pixels.shape
    back = V([1.189, -4.53, 0.4])
    forward = unit(-back)
    right = unit(np.cross(forward, [0, 0, 1]))
    up = np.cross(right, forward)
    span = {"sheep": 2.767, "donkey": 3.042, "lion": 3.252}[s.name]
    z = {"sheep": 0.651, "donkey": 0.771, "lion": 0.644}[s.name]
    means = []
    for i, img in enumerate(pixels):
        r = pose(s, i / FPS, "walk", speed)
        aim = V([r["travel"] + (0 if s.name == "lion" else 0.115), 0, z])
        pt = r["tilt"] @ [-0.058, -(0.257 if s.name == "sheep" else 0.173), 0.743] + r["center"]
        relative = pt - aim - back
        k = w * np.linalg.norm(back) / (span * np.dot(relative, forward))
        x = round(0.5 * w + k * np.dot(relative, right))
        y = round(0.5 * h - k * np.dot(relative, up))
        patch = img[y - 17 : y + 17, x - 17 : x + 17]
        assert patch.shape == (34, 34)
        means.append(patch.mean())
    return np.array(means)


def videos():
    report = {}
    for item in proof():
        path = Path("out") / item
        if item.suffix == ".jpg":
            with Image.open(path) as im:
                assert im.size == (1280, 800)
                im.verify()
            continue
        fields = "stream=width,height,r_frame_rate,nb_frames,duration"
        args = ["ffprobe", "-v", "error", "-show_entries", fields, "-of", "json", str(path)]
        data = json.loads(subprocess.check_output(args))["streams"][0]
        assert (
            data["r_frame_rate"] == "24/1"
            and int(data["nb_frames"]) == 96
            and float(data["duration"]) == 4
        )
        w, h = data["width"], data["height"]
        assert (w, h) == ((704, 396) if item.stem == "profile" else (960, 540))
        cmd = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            str(path),
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
        buf = subprocess.check_output(cmd)
        pixels = np.frombuffer(buf, np.uint8).reshape(96, h, w)
        mean = pixels.mean(axis=(1, 2))
        delta = np.abs(np.diff(mean)).max()
        assert delta < 6 and not any(np.array_equal(a, b) for a, b in zip(pixels, pixels[1:]))
        if item.stem == "profile":
            mask = pixels < 127
            assert mask.any(axis=(1, 2)).all()
            assert not (mask[:, [0, -1], :].any() or mask[:, :, [0, -1]].any())
        data["max_mean_luma_step_255"] = round(float(delta), 4)
        if item.stem == "walk":
            series = patch_luma(item.parent.name, pixels)
            data["flank_max_delta_255"] = round(float(np.abs(np.diff(series)).max()), 4)
            data["flank_max_24_frame_range_255"] = round(
                float(np.ptp(np.lib.stride_tricks.sliding_window_view(series, 24), axis=1).max()), 4
            )
            assert data["flank_max_delta_255"] < 16
        report[str(item)] = data
        print(item, data)
    Path("videos.json").write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["preview"]:
        videos()
    elif sys.argv[1:] == ["geometry"]:
        geometry()
    else:
        raise SystemExit("python verify.py geometry | python verify.py preview")
