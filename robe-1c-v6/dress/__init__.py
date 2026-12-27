from pathlib import Path
import os,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'v5'))
import actors
actors.GNM_DIR=Path(os.environ.get('GNM_DIR',str(ROOT/'assets/gnm')))
