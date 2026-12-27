"""Normalized quad coordinates from the v1 generated plate, with identical ordering."""

from pathlib import Path

import numpy as np


def runs():
    return np.loadtxt(Path(__file__).with_name("plate.csv"), delimiter=",")
