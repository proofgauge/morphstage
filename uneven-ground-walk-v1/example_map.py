"""Small self-contained input fixture in metres. Writes only a new directory."""

from pathlib import Path
import json
import numpy as np
from PIL import Image
from ground import Course


def create(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    x, z = np.meshgrid(np.linspace(-0.72, 0.72, 145), np.linspace(-0.28, 2.40, 269))
    h = Course("up")(x, z)
    image = np.round(1000 * (h + 0.2)).astype(np.uint16)
    Image.fromarray(image).save(folder / "steps.png")
    settings = {
        "map": {
            "image": "steps.png",
            "cell": [0.01, 0.01],
            "origin": [-0.72, -0.28],
            "metres_per_code": 0.001,
            "offset": -0.2,
            "material": "stone",
        },
        "path": [[0, 0], [0, 2.04]],
        "person": {
            "age": 42,
            "height": 1.74,
            "kg": 73,
            "shape": "adult",
            "cane": False,
            "load": 4,
        },
    }
    (folder / "run.json").write_text(
        json.dumps(settings, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    import sys

    create(sys.argv[1])
