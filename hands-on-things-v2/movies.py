"""Generate silent 24-fps motion and chronological 12-fps comparisons."""

import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from kin import B
from move import Motion
from props import furnished
from shapes import Shapes
from timeline import ACTIONS, PEOPLE, Action
from view import View

COMPARE = ("rise", "read", "drape", "underline", "mend", "wake", "bow", "welcome")
ACTORS = {
    "rise": "elder",
    "wake": "woman",
    "mend": "tall",
    "read": "elder",
    "drape": "woman",
    "write": "woman",
}
SIZE = (528, 368)


def old(key):
    # In an isolated child only. Import the preceding version under its original names.
    prior = Path(__file__).resolve().parents[1] / "hands-on-things-v1" / "src"
    for k in ["props", "shapes", "move", "digits", "timeline", "kin", "core"]:
        sys.modules.pop(k, None)
    sys.path.insert(0, str(prior))
    import props as ref

    u = ref.Action(
        key,
        person=ref.Person(
            PEOPLE[ACTORS.get(key, "man")].height, PEOPLE[ACTORS.get(key, "man")].coat
        ),
    )
    u.b = B
    p = PEOPLE[ACTORS.get(key, "man")]
    u.actor = p
    a = ref.Motion(u)
    ref.Shapes = Shapes
    return ref.furnished(a)


def render(key, folder, mode):
    isold = mode == "reference"
    if isold:
        g = old(key)
    else:
        m = Action(key, PEOPLE[ACTORS.get(key, "man")])
        g = furnished(Motion(m))
    view = View(g)
    if mode == "gray":
        for name, j, v in view.jobs:
            if isinstance(name, int) or name == "shoulders":
                view.color[j : j + len(v)] = [0.397, 0.398, 0.407]
        view.k[:] = 0
    w, h = SIZE
    out = Path(folder) / mode
    out.mkdir(exist_ok=True, parents=True)
    path = out / (key + ".mp4")
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-framerate",
        "12" if isold else "24",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "1",
        "-crf",
        "18",
        "-preset",
        "fast",
        "-movflags",
        "+faststart",
        str(path),
    ]
    sheet = Image.new("RGB", (176 * 6, 122 * 10))
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for j, i in enumerate(
            np.linspace(0, g.m.n - 1, 60 if isold else 120).round().astype(int)
        ):
            im = view.frame(i, w, h)
            enc.stdin.write(im.tobytes())
            if isold or j % 2 == 0:
                n = j if isold else j // 2
                sheet.paste(
                    Image.fromarray(im).resize((176, 122), Image.Resampling.LANCZOS),
                    (176 * (n % 6), 122 * (n // 6)),
                )
    if enc.returncode:
        raise RuntimeError(key)
    if mode != "gray" and key in COMPARE:
        sheet.save(path.with_suffix(".jpg"), quality=89)
    print(mode, key, path.stat().st_size, flush=True)


def run(job):
    k, path, group = job
    if group == "reference":
        subprocess.run([sys.executable, __file__, str(path), "child", k], check=True)
    else:
        render(k, path, group)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "child":
        render(sys.argv[3], sys.argv[1], "reference")
    else:
        modes = sys.argv[2:] or ["cloth", "reference", "gray"]
        with ProcessPoolExecutor(4) as pool:
            list(
                pool.map(
                    run,
                    [
                        (k, sys.argv[1], mode)
                        for mode in modes
                        for k in (COMPARE if mode == "reference" else ACTIONS)
                    ],
                )
            )
