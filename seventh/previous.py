"""Render input for v5 side of the comparison, identical pose and camera."""
from pathlib import Path
import argparse
import sys
import numpy as np
HOME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HOME))
import wardrobe


def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('body',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--gnm',type=Path,default=wardrobe.ac.GNM_DIR)
    args=p.parse_args(argv)
    wardrobe.ac.GNM_DIR=args.gnm
    w=wardrobe.ac.Playback()
    d=wardrobe.style(HOME/'wardrobe.csv',31)
    b=wardrobe.read(args.body)[:1]
    parts,_,tab,errors=wardrobe.solve(w,b,d,seat=.44)
    if errors:
        raise ValueError(errors)
    wardrobe.put(args.output,parts,fps=24,**tab)


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
