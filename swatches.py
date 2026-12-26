"""Use measured triplets as indivisible choices, including for user-supplied colour hints."""
import csv
from pathlib import Path
import numpy as np
with Path(__file__).with_name("measured.csv").open(encoding="utf8") as f:
    SWATCHES=[r['sRGB'] for r in csv.DictReader(f)]
CODES=np.array([list(bytes.fromhex(v)) for v in SWATCHES],float)
def measured(hint):
    c=np.array(list(bytes.fromhex(hint)),float)
    if len(c)!=3:raise ValueError('six-digit sRGB colour')
    return SWATCHES[int(np.square(CODES-c).sum(axis=1).argmin())]
