"""Summarize local knee/hem diagnostic JSONL, no assets required.

A positive lag means a hem marker follows the knee marker by that number
of samples. Correlation of periodic trajectories is descriptive only;
sampled lag alone does not prove contact-triggered material causality.
"""
import argparse,json
from pathlib import Path
import numpy as np

def correlation(a,b):
    a=np.asarray(a,float);b=np.asarray(b,float)
    x=a-a.mean();y=b-b.mean()
    den=float(np.linalg.norm(x)*np.linalg.norm(y))
    return round(float(np.clip(np.dot(x,y)/den,-1,1)),4) if den>1e-7 else None

def lag_curve(A,B):
    if len(A)<19:return None
    out=[]
    for lag in range(-6,7):
        a=[];b=[]
        for i,x in enumerate(A):
            if 0<=i+lag<len(B):a.append(x);b.append(B[i+lag])
        out.append(dict(lag=lag,correlation=correlation(a,b),matched=len(a)))
    good=[r for r in out if r["correlation"] is not None]
    return dict(peak=max(good,key=lambda r:r["correlation"]) if good else None,
                zero=out[6],curve=out)

def summarize(data):
    a=data
    def both(row,key):
        return any(row[s]["resolved"][key]>0 for s in ("left","right"))
    stats=dict(frames=len(a),strictFrames=[q["frame"] for q in a if both(q,"strict_cross")],
               gapFrames=[q["frame"] for q in a if both(q,"below8")],
               allStrictPairsAcrossFramesAndSides=sum(q[s]["resolved"]["strict_cross"] for q in a for s in ("left","right")),
               restPoseMaxEdgeLengthRatio=max(q["edge_ratio"][3] for q in a),sides={})
    for s in ("left","right"):
        b=[q[s] for q in a];C=[q["kneecap_mm"] for q in b];V=[q["knee_vel_mps"] for q in b[1:]]
        def hem(key):return [q[key]["hem_sagittal_mm"] for q in b]
        ino,out=hem("incoming"),hem("resolved")
        stats["sides"][s]=dict(closest_in_mm=[min(q["incoming"]["mm"] for q in b),max(q["incoming"]["mm"] for q in b)],
               closest_out_mm=[min(q["resolved"]["mm"] for q in b),max(q["resolved"]["mm"] for q in b)],
               contact_frame_count=sum(q["incoming"]["below8"]>0 or q["incoming"]["strict_cross"]>0 for q in b),
               correction_hem_max_mm=max(abs(v-u) for u,v in zip(ino,out,strict=True)),
               correction_Knee_max_mm=max(abs(q["resolved"]["knee_sagittal_mm"]-q["incoming"]["knee_sagittal_mm"]) for q in b),
               knee_z_excursion_mm=max(C)-min(C),hem_z_excursion_mm=max(out)-min(out),
               incoming_hem_lag=lag_curve(C,ino),resolved_hem_lag=lag_curve(C,out),
               resolved_velocity_lag=lag_curve(V,[q["hem_vel_mps"] for q in b[1:]]))
    return stats

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path)
    rows=[json.loads(line) for line in p.parse_args().input.read_text().splitlines() if line.strip()]
    if not rows or [q["frame"] for q in rows]!=list(range(len(rows))):raise SystemExit("Missing or reordered frame")
    print(json.dumps(summarize(rows),indent=2,allow_nan=False))
if __name__=="__main__":main()
