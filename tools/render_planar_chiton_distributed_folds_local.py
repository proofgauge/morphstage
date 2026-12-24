"""Private actual CPU-rendered shape witness for the separate planar chiton crop.
Run only on the fixed fixture with verified official GNM pack.
Returns no geometry and never exports or uploads an image. The caller must
pre-create an authorized mode-0700 directory outside the source checkout.
The upper lower-strip segment is intentionally omitted from BOTH panels.
This is not a full-garment or material-render presentation.
"""
from pathlib import Path
import hashlib, os, runpy, stat, sys
import numpy as np
import bpy

assert bpy.app.version==(4,3,2) and not bpy.app.online_access
# The exact diagnostic also checks source fixture hashes and all measured
# init gates, and validates the optional pre-existing private output path.
g=runpy.run_path(str(Path(__file__).with_name("diagnose_planar_chiton_distributed_folds.py")))
assert g["candidate"]["all_initial_gates_pass"]
out=g["render_path"]
if out is None:
    raise ValueError("Require -- --local-render-dir /existing/private/directory")
directory=out.parent
if not directory.is_dir() or stat.S_IMODE(directory.stat().st_mode)&0o077:
    raise ValueError("Private output directory required")
target=directory/"planar-distributed-fold-actual-projection.png"
if target.exists() or target.is_symlink():
    raise FileExistsError(target)
from test_gnm_visual_diagnostic import _project,_png
base=[(1,g["skin_vertices"],g["skin_faces"],(191,180,160))]
colors={"chiton":(111,143,171),"chiton_fold":(170,122,191),"belt":(188,116,80),"sandals_l":(160,97,81),"sandals_r":(143,80,74)}
for item in g["source_group"]:
    base.append((2,item["posed"],item["indices"],colors[item["name"]]))
rows=[]
# Same genuine skin, same genuine other layers, same camera/palette.
# Old cropped lower witness vs NEW distributed-fold same rectangle placement only.
# No old omitted lower vertices are hidden under or copied to candidate.
for p,f in ((g["old_initial"],g["old_faces"]),(g["p_new"],g["Fnew"])):
    meshes=base+[(2,p,f,(103,174,137))]
    rows.append(np.concatenate([_project(meshes,yaw,width=264,height=300) for yaw in g["VIEWS"]],axis=1))
montage=np.concatenate(rows,axis=0)
png=_png(montage)
fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,"wb") as out:
    out.write(png)
print("MORPHSTAGE_DISTRIBUTED_PRIVATE_SHAPE",montage.shape,hashlib.sha256(png).hexdigest(),flush=True)
