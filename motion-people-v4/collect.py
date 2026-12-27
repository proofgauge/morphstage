"""Turn public BVH samples into scale-free, facing-aligned landmarks.
Raw files and character geometry are never written to the distribution.
"""

import argparse
import hashlib
import json
import struct
import subprocess
import zlib
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parent
ARCHIVE = "https://theorangeduck.com/media/uploads/Geno/100style-retarget/bvh.zip"
CMU = "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/"
REV = "09a07f54f3bbb58797325f009282d0b2048a2871"
POINTS = ["Hips", "Spine", "Neck", "Head"] + [
    side + joint
    for side in ("Left", "Right")
    for joint in ("Arm", "ForeArm", "Hand", "UpLeg", "Leg", "Foot", "ToeBase")
]


def download(label, spec):
    if "start" in spec:
        a, n = spec["start"], spec["compressed"]
        b = subprocess.check_output(
            [
                "curl",
                "-fsSL",
                "--retry",
                "2",
                "--max-filesize",
                str(n + 1024),
                "-r",
                f"{a}-{a + n + 300}",
                ARCHIVE,
            ]
        )
        offset = 30 + sum(struct.unpack_from("<HH", b, 26))
        if (
            b[:4] != b"PK\x03\x04"
            or b[30 : 30 + len(label) + 8] != ("bvh/" + label + ".bvh").encode()
        ):
            raise ValueError("Unexpected member")
        return zlib.decompress(b[offset : offset + n], -15)
    for branch in (REV, "master"):
        url = CMU + branch + "/data/" + label.split("_")[0].zfill(3) + "/" + label + ".bvh"
        r = subprocess.run(["curl", "-fsSL", url], capture_output=True)
        if r.returncode == 0 and hashlib.sha256(r.stdout).hexdigest() == spec["sha256"]:
            return r.stdout
    raise ValueError("Supply the verified file in the cache")


def parse(path):
    text = path.read_text()
    head, tail = text.split("MOTION")
    count, timing, body = tail.strip().split("\n", 2)
    fps = round(1 / float(timing.split(":")[1]))
    values = np.fromstring(body, sep=" ").reshape(int(count.split(":")[1]), -1)
    stack = []
    points = {}
    cursor = 0
    for line in head.splitlines():
        bits = line.strip().split()
        if not bits:
            continue
        if bits[0] in ("ROOT", "JOINT", "End"):
            stack.append(bits[1])
        elif bits[0] == "OFFSET":
            offset = np.array(bits[1:], float)
        elif bits[0] == "}":
            stack.pop()
        elif bits[0] == "CHANNELS":
            n = int(bits[1])
            c = values[:, cursor : cursor + n]
            cursor += n
            k = stack[-1]
            if k not in POINTS and any(
                x in k for x in ("Finger", "Thumb", "Index", "Middle", "Pinky", "Ring", "End")
            ):
                continue
            seq = "".join(q[0] for q in bits[-3:])
            rot = Rotation.from_euler(seq, c[:, -3:], degrees=True).as_matrix()
            pos = c[:, :3] if n == 6 else np.broadcast_to(offset, (len(c), 3))
            if len(stack) > 1:
                parent, base = points[stack[-2]]
                pos = parent + (base @ pos[..., None])[..., 0]
                rot = base @ rot
            points[k] = (pos, rot)
    if cursor != values.shape[1]:
        raise ValueError("Unexpected hierarchy")
    p = np.stack([points[j][0] for j in POINTS], axis=1)
    length = np.linalg.norm(np.diff(p[:, 7:10], axis=1), axis=-1).sum(1)
    p *= 0.8 / np.median(length)
    # Calculate facing from hips, correcting for differing BVH handedness.
    axis = p[:, 14] - p[:, 7]
    axis[:, 1] = 0
    x = axis / np.linalg.norm(axis, axis=1, keepdims=True)
    z = np.cross(x, [0.0, 1.0, 0.0])
    toes = p[:, 10] - p[:, 9] + p[:, 17] - p[:, 16]
    z *= np.sign(np.median((toes * z).sum(1)))
    basis = np.stack((x, np.tile([0.0, 1.0, 0.0], (len(x), 1)), z), axis=-1)
    local = (p - p[:, 0:1]) @ basis
    return fps, p, local, basis


def traces(path, start, end):
    hz, p, q, axes = parse(path)
    base = axes[start:end].mean(0)
    base /= np.linalg.norm(base, axis=0)
    v = (p[start:end] - p[start:end, :1]) @ base
    root = p[start:end, 0] @ base
    # Convert to changes, relative limb directions, and knee and arm arcs.
    root -= np.median(root, axis=0)
    c = (v[:, 11] + v[:, 4]) * 0.5
    width = v[:, 11] - v[:, 4]
    pelvis = v[:, 14] - v[:, 7]
    out = [
        root[:, 0],
        root[:, 1],
        root[:, 2],
        np.arctan2(c[:, 0], c[:, 1]),
        np.arctan2(c[:, 2], c[:, 1]),
        np.arctan2(width[:, 2], width[:, 0]),
        np.arctan2(pelvis[:, 2], pelvis[:, 0]),
        v[:, 3, 0],
        v[:, 3, 2],
    ]
    for j in (4, 11):
        for d in (v[:, j + 1] - v[:, j], v[:, j + 2] - v[:, j + 1]):
            out.extend((d / np.linalg.norm(d, axis=1, keepdims=True)).T)
        out.extend(
            [v[:, j + 5, 1], v[:, j + 5, 2], v[:, j + 4, 2], v[:, j + 6, 1] - v[:, j + 5, 1]]
        )
    return hz, np.array(out).T.astype("f")


def build(cache):
    source = json.loads((ROOT / "recordings.json").read_text())
    cache.mkdir(exist_ok=True, parents=True)
    arrays = {}
    for k, d in source.items():
        path = cache / (k + ".bvh")
        if not path.exists():
            path.write_bytes(download(k, d))
        if hashlib.sha256(path.read_bytes()).hexdigest() != d["sha256"]:
            raise ValueError(k + " checksum")
        fps, values = traces(path, *d["frames"])
        if fps != d["hz"] or len(values) != d["frames"][1] - d["frames"][0]:
            raise ValueError(k)
        arrays[k] = values
    np.savez_compressed(ROOT / "curves.npz", **arrays)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cache", type=Path)
    build(ap.parse_args().cache)
