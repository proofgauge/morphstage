"""Interleave single-thread CPU measurements for the two animation versions."""

import json
import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
snippet = """
import gc, time
from reel import individual
a,s=individual(sys.argv[1])
a.evaluate(0,"walk",s)
gc.disable()
start=time.thread_time()
for i in range(24):
    v,f,r=a.evaluate(i/24,"walk",s)
print((time.thread_time()-start)*1000/24,len(f))
"""


def measure(name):
    from statistics import median

    runs = [[], []]
    faces = [0, 0]
    for i in range(3):
        for v in [0, 1] if i % 2 == 0 else [1, 0]:
            sub = root if v else root / "work/v2"
            out = subprocess.check_output(
                [sys.executable, "-B", "-c", "import sys\n" + snippet, name],
                cwd=sub,
                env={**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"},
            )
            dt, f = out.split()
            runs[v].append(round(float(dt), 5))
            faces[v] = int(f)
    result = dict(
        v2_ms=runs[0],
        v3_ms=runs[1],
        faces=faces,
        median_ratio=round(median(runs[1]) / median(runs[0]), 4),
    )
    print(name, result, flush=True)
    return result


if __name__ == "__main__":
    report = {s: measure(s) for s in ["sheep", "pack"]}
    Path("cost.json").write_text(json.dumps(report, indent=2) + "\n")
