"""Read back private EXR AOVs in Blender, report aggregate evidence only."""
from pathlib import Path
import argparse,runpy,sys,json
import numpy as np
p=argparse.ArgumentParser()
p.add_argument("--renders",type=Path,required=True)
p.add_argument("--driver",type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
ns=runpy.run_path(str(a.driver),run_name="analysis");read=ns["read_exr"]
A={};G={}
for t in ("baseline","bump-off-control","candidate"):
    folder=a.renders/(t+"-passes")
    A[t]={k:read(folder,k,640) for k in ns["AOVS"]}
    M=A[t]["RM_Mask"][...,0];valid=M>.95
    glossy=(read(folder,"GlossDir",640)+read(folder,"GlossInd",640))*read(folder,"GlossCol",640)
    y=glossy@np.array([.2126,.7152,.0722])
    G[t]=dict(quantile_p50_p95_p99_p999=[float(x) for x in np.quantile(y[valid],[.5,.95,.99,.999])],
              max=float(y[valid].max()),pixel_std=float(y[valid].std()))
print("SCALE_AOV_EXACT",json.dumps(dict(
    baseline_candidate_all={k:bool(np.array_equal(A["baseline"][k],A["candidate"][k])) for k in ns["AOVS"]},
    control_mask_macro_rough={k:bool(np.array_equal(A["baseline"][k],A["bump-off-control"][k])) for k in ("RM_Mask","RM_N0","RM_Rough")},
    control_normals_same=bool(np.array_equal(A["bump-off-control"]["RM_N0"],A["bump-off-control"]["RM_N1"])),
    glossy_fullweight_quantiles=G),sort_keys=True),flush=True)
