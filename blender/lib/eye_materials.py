"""Official eye-part material routing. No replacement ocular geometry."""
from __future__ import annotations

import numpy as np


def eye_material_indices(indices: np.ndarray, iris: np.ndarray, pupil: np.ndarray | None = None) -> np.ndarray:
    """One original triangle, one material: sclera 0, iris 1, pupil 2.

    At a source group boundary assign by a majority of the three vertices;
    pupil takes precedence because it is a subset of iris. A legacy pack
    without the optional official pupil mask keeps all iris faces colored
    with the requested iris material; it never synthesizes a pupil.
    """
    indices = np.asarray(indices)
    iris = np.asarray(iris,dtype=bool)
    if indices.ndim != 1 or indices.size % 3 or not np.issubdtype(indices.dtype,np.integer):
        raise ValueError("Invalid eye triangles")
    if iris.ndim != 1 or np.any(indices < 0) or np.any(indices >= len(iris)):
        raise ValueError("Invalid eye iris source indices")
    tri = indices.reshape(-1,3)
    labels = (np.count_nonzero(iris[tri],axis=1)>=2).astype(np.uint8)
    if pupil is not None:
        pupil = np.asarray(pupil,dtype=bool)
        if pupil.shape != iris.shape or np.any(pupil & ~iris):
            raise ValueError("Pupil is not a subset of the iris source")
        labels[np.count_nonzero(pupil[tri],axis=1)>=2] = 2
    return labels


def srgb_linear(color: tuple[float,float,float]) -> tuple[float,float,float]:
    """Color controls are sRGB hex, Blender Principled inputs are scene-linear."""
    return tuple(c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4 for c in color)
