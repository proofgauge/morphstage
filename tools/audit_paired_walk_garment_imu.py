"""Offline audit of paired clothing-/body-mounted walking IMU angles.

Author-published measurements, not a cloth simulator or full-body reconstruction.
Read only the pinned CC-BY supplement; never extract or execute bundled MATLAB.
Requires existing NumPy / SciPy. Input archive supplied locally (no network).
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile
import numpy as np
from scipy.io import loadmat, whosmat

SOURCE="https://doi.org/10.3390/s22176605"
ARCHIVE_URL="https://mdpi-res.com/d_attachment/sensors/sensors-22-06605/article_deploy/sensors-22-06605-s001.zip"
ARCHIVE_SHA256="c5c99a75c3c37747558e0c28c09b036a186999c6397eaac9f11bc0d41c4fc3a4"
ARCHIVE_BYTES=1920145
FPS=50 # reported in paper, Sec. 3.1; no new time calibration.
DAY={
    1:("SensorsGaitData/Figure5/Figure5Data.mat","4220a4196c6c2ff3229b849fdb99cd714ca17c0b42b4ebfa731d97723e2ad925",53,5946),
    2:("SensorsGaitData/Figure4/Figure42Data.mat","af4c5e7e96aa24974135a55d37ad7c44046e36873144806f1f54958fe2faddee",67,9022)
}
REGIONS=("waist","thigh","lower_shank")
# Diagnostic interval screen only (sample-count range 25..100 at 50 Hz);
# exclude obvious duplicates / long gaps. Not the authors' exact cycle selection,
# not a definition of normal human gait, and not a physical acceptance gate.
MIN_INTERVAL=25
MAX_INTERVAL=100

def read_day(raw,day):
    if len(raw)!=ARCHIVE_BYTES or hashlib.sha256(raw).hexdigest()!=ARCHIVE_SHA256:
        raise ValueError("archive identity mismatch")
    path,sha,n,m=DAY[day]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        # Exact name/size and no extraction to the filesystem. Explicitly avoid
        # all .m executable material, object/struct variables and arbitrary zip paths.
        matches=[x for x in z.infolist() if x.filename==path]
        if len(matches)!=1 or matches[0].file_size>500_000:
            raise ValueError("unexpected data entry")
        mat=z.read(matches[0])
    if hashlib.sha256(mat).hexdigest()!=sha: raise ValueError("MAT identity mismatch")
    gname=f"gaitP2D{day}"; qname=f"quatP2D{day}"
    if set(whosmat(io.BytesIO(mat)))!={(gname,(n,2),"double"),(qname,(m,6),"double")}:
        raise ValueError("variable layout")
    item=loadmat(io.BytesIO(mat),variable_names=[gname,qname],verify_compressed_data_integrity=True)
    g=item[gname]; q=item[qname]
    if not np.isfinite(q).all() or not np.isfinite(g).all() or not np.array_equal(g,g.astype(int)):
        raise ValueError("nonfinite / invalid index")
    if g.min()<1 or g.max()>len(q) or (np.diff(g,axis=0)<0).any():
        raise ValueError("source index ordering")
    if abs(q).max()>90.00001:
        raise ValueError("expected source SVA degrees")
    return g.astype(int),q,sha

def descriptive(cloth,body):
    d=cloth-body
    if cloth.shape!=body.shape or cloth.ndim!=2 or cloth.shape[1]!=3:
        raise ValueError("time grid mismatch")
    if (np.std(cloth,axis=0)<=1e-12).any() or (np.std(body,axis=0)<=1e-12).any():
        raise ValueError("uninformative channel")
    return {
        "pointwise_rms_deg":np.sqrt(np.mean(d*d,axis=0)).tolist(),
        "pointwise_p95_absolute_deg":np.quantile(abs(d),.95,axis=0).tolist(),
        "pointwise_mean_signed_deg":d.mean(0).tolist(),
        "zero_retiming_pearson":[float(np.corrcoef(cloth[:,i],body[:,i])[0,1]) for i in range(3)]
    }

def analyze(raw,day):
    g,q,sha=read_day(raw,day)
    cstep=np.diff(g[:,0]); bstep=np.diff(g[:,1])
    # Use the body sensor event windows for BOTH signals, never align cloth
    # independently. Paired mid-swing indices are already author detections.
    eligible=(bstep>=MIN_INTERVAL)&(bstep<=MAX_INTERVAL)
    intervals=[(int(s)-1,int(e)-1) for s,e,ok in zip(g[:-1,1],g[1:,1],eligible) if ok]
    if not intervals: raise ValueError("no eligible source intervals")
    index=np.concatenate([np.arange(s,e) for s,e in intervals])
    cloth=q[index,::2]; body=q[index,1::2]
    score=descriptive(cloth,body)
    control=descriptive(body,body)
    assert max(control["pointwise_rms_deg"])==0
    np.testing.assert_allclose(control["zero_retiming_pearson"],1.)
    shifted=descriptive(body+1.,body)
    np.testing.assert_allclose(shifted["pointwise_rms_deg"],1.)
    # Per-interval range, not a fitted phase or force estimate.
    amp=[]
    for s,e in intervals:
        a=np.ptp(q[s:e,::2],axis=0);b=np.ptp(q[s:e,1::2],axis=0)
        if (b<=1e-12).any(): raise ValueError("undefined amplitude")
        amp.append(a/b)
    amp=np.stack(amp)
    # Independent detected event offset, signed (clothing minus body).
    ms=(g[:,0]-g[:,1])/FPS
    return dict(
        source=SOURCE,archive_url=ARCHIVE_URL,archive_sha256=ARCHIVE_SHA256,source_dataset_license="CC BY (archive readme); article CC BY 4.0",
        scope="P2 loose cotton slacks day "+str(day),mat_sha256=sha,sample_rate_hz=FPS,
        measured_derived_estimated_sensor_angles_not_raw_pose=True,regions=list(REGIONS),
        source_samples=len(q),source_paired_mid_swing_indices=len(g),
        repeated_adjacent_body_event_count=int((bstep==0).sum()),
        repeated_adjacent_clothing_event_count=int((cstep==0).sum()),
        body_event_intervals=len(bstep),screened_body_intervals=len(intervals),
        excluded_interval_count=int((~eligible).sum()),screened_samples=len(index),
        excluded_interval_screen_samples=[MIN_INTERVAL,MAX_INTERVAL],
        included_interval_duration_min_median_max_s=np.quantile(bstep[eligible]/FPS,[0,.5,1]).tolist(),
        same_time_point_metrics=score,
        cloth_body_range_ratio_median=np.median(amp,axis=0).tolist(),
        fraction_cloth_range_larger=np.mean(amp>1,axis=0).tolist(),
        event_offset_s=dict(min=float(ms.min()),median=float(np.median(ms)),max=float(ms.max()),
                           positive_count=int((ms>0).sum()),zero_count=int((ms==0).sum()),
                           negative_count=int((ms<0).sum())),
        diagnostic_controls=dict(rigid_body_self_rms_deg=control["pointwise_rms_deg"],one_degree_offset_rms_deg=shifted["pointwise_rms_deg"]),
        no_time_warp_or_angle_alignment=True,
        source_video_in_archive=False,
        garment_surface_geometry="UNOBSERVED",material_force_contact="UNOBSERVED",
        hem_motion_timing="UNOBSERVED",sleeve_length="UNOBSERVED",
        physical_simulation_status="HOLD"
    )
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archive",type=Path,required=True)
    ap.add_argument("--day",type=int,choices=tuple(DAY),required=True)
    args=ap.parse_args()
    with args.archive.open("rb") as f: raw=f.read(ARCHIVE_BYTES+1)
    print(json.dumps(analyze(raw,args.day),indent=2,allow_nan=False))
if __name__=="__main__":main()
