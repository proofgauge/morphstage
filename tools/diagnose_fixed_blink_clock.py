"""Research only: retime the exact fixed-eye-pivot athletic blink geometry.

No runtime changes, no unvalidated phase evaluation/interpolation, no file or
network writes, no production scheduling. The analytic scalar clock selects
one of the 61 independently validated *absolute* float32 positions.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

CLOSE=F(98)     # ms, Nakamura et al 2008 Table 2 complete spontaneous blink
OPEN=F(219)     # ms, same source
TOTAL=CLOSE+OPEN
PHASES=61
FPS=(24,30,60)
ADAPTER_BLOB="aa35e889cf85a4a3a00c770306fcd630a235c6da"
WEIGHTS_SHA="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
# No specified closed dwell in the source mean durations; don't insert one.
# Septic smootherstep close, cubic smoothstep reopening: both resting
# endpoints have zero phase velocity. "Ours" curve, not measured muscle
# mechanics or published waveform. The narrower closing speed crest gives
# a peak scalar speed ratio close to the observed aggregate asymmetry.


def smooth_close(u):
    return u**4*(35-84*u+70*u*u-20*u**3)


def smooth_open(u):
    return u*u*(3-2*u)


def phase_target(t):
    """Dimensionless scalar only: no geometry interpolation."""
    if t<=0 or t>=TOTAL:return F(0)
    if t<CLOSE:return smooth_close(t/CLOSE)
    if t==CLOSE:return F(1)
    return 1-smooth_open((t-CLOSE)/OPEN)


def ordinal(t):
    """Exact nearest integer, ties toward closure, without float ambiguity."""
    q=phase_target(t)*(PHASES-1)+F(1,2)
    return q.numerator//q.denominator


def at_frame(frame,fps):
    """One fixed demonstration, with the peak *time* set to frame 0."""
    if type(frame) is not int or type(fps) is not int or fps not in FPS:
        raise ValueError("Research clock requires integer frame and 24/30/60 fps")
    return ordinal(CLOSE+F(1000*frame,fps))


def prove_clock():
    assert phase_target(F(0))==0 and phase_target(CLOSE)==1 and phase_target(TOTAL)==0
    assert smooth_close(F(0))==0 and smooth_close(F(1))==1
    assert smooth_open(F(0))==0 and smooth_open(F(1))==1
    # Derivatives vanish at resting endpoints and at full closure.
    for u in (F(0),F(1)):
        assert 140*u**3*(1-u)**3==0 and 6*u*(1-u)==0
    for fps in FPS:
        row=[at_frame(n,fps) for n in range(-fps,fps+1)]
        assert row[0]==row[-1]==0 and row[fps]==60
        assert row[:fps+1]==sorted(row[:fps+1])
        assert row[fps:]==sorted(row[fps:],reverse=True)
    bad=0
    for frame,fps in ((1.5,24),(True,24),(1,25),(1,30.0),(1,"60")):
        try:at_frame(frame,fps)
        except ValueError:bad+=1
    assert bad==5


def checked_blob(path,wanted):
    b=path.read_bytes()
    sha=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    if sha!=wanted:raise ValueError("Unexpected verified adapter source")
    return b


def sha_file(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def ordinal_time(q,closing):
    """Diagnostic times only: inverse of continuous scalar target.

    Bisection determines when the clock reaches an already validated integer
    ordinal's scalar value; no positions are evaluated in between.
    """
    if q==0:return 0.0 if closing else float(TOTAL)
    if q==60:return float(CLOSE)
    low,high=0.,1.
    for _ in range(48):
        u=(low+high)/2
        v=smooth_close(u) if closing else smooth_open(u)
        wanted=q/60 if closing else 1-q/60
        if v<wanted:low=u
        else:high=u
    return float(CLOSE)*(low+high)/2 if closing else float(CLOSE)+float(OPEN)*(low+high)/2


def scan_offsets(fps,visibility):
    """1000 evenly spaced offsets of the ideal peak relative to video grid.

    The actual event is not rescheduled, held, slowed, or force-closed.
    """
    from collections import Counter
    from math import ceil
    counts=Counter();peak_hits=Counter();misses=0;worst_visible=[0]*6;quant=F(0)
    n=1000
    extent=ceil(float(TOTAL)*fps/1000)+3
    for i in range(n):
        peak_offset=F(i,n)*F(1000,fps)
        ts=[CLOSE+F(1000*k,fps)+peak_offset for k in range(-extent,extent+1)]
        seq=[ordinal(t) for t in ts]
        assert min(seq)==0 and seq[0]==seq[-1]==0 and all(0<=q<=60 for q in seq)
        peak=max(seq);hits=seq.count(60);counts[peak]+=1;peak_hits[hits]+=1
        misses+=int(hits==0)
        for j,a in enumerate(visibility[peak]):worst_visible[j]=max(worst_visible[j],int(a))
        quant=max(quant,max(abs(F(q,60)-phase_target(t)) for q,t in zip(seq,ts)))
    assert quant<=F(1,120)
    return dict(offsets=n,miss_exact_60=misses,peak_ordinals=dict(sorted(counts.items())),
                exact_peak_frame_count=dict(sorted(peak_hits.items())),
                worst_remaining_cornea_px_at_peak=worst_visible,max_scalar_quantization=float(quant))


def main(argv=None,*, verified_margin_bytes=None):
    import math
    import numpy as np
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("adapter","runtime","research","weights","decoder","asset-dir","render-base"):
        ap.add_argument("--"+name,type=Path,required=True)
    args=ap.parse_args(argv)
    prove_clock()
    if sha_file(args.weights)!=WEIGHTS_SHA:
        raise ValueError("Not exact official source weights")
    b=checked_blob(args.adapter,ADAPTER_BLOB)
    ns={"__name__":"verified_fixed_clock_source","__file__":str(args.adapter)}
    exec(compile(b,str(args.adapter),"exec"),ns)
    opts=[]
    for k in ("runtime","research","weights","decoder","asset_dir"):
        opts.extend(["--"+k.replace("_","-"),str(getattr(args,k))])
    r=ns["main"](opts,verified_margin_bytes=verified_margin_bytes)
    if not r["margin_peak_gate"] or not r["margin_dense_gate"] or len(r["new_positions"])!=PHASES:
        raise RuntimeError("Offline prior proof not complete; no clock samples")
    source=r["ns"]["source"]
    base=np.ascontiguousarray(r["preview_base"],dtype="<f4")
    ids=np.asarray(r["ns"]["active_ids"],dtype=np.int64)
    active=np.zeros(len(base),dtype=bool);active[ids]=True
    if base.shape!=(37105,3) or len(ids)!=3652 or not np.array_equal(active,source["movable"]):
        raise RuntimeError("Unexpected fixed source geometry / support")
    a=source["a"]
    if np.any(active&(a["masks"]["eye"]|a["masks"]["cornea"]|a["masks"]["teeth"]|a["masks"]["tongue"])):
        raise RuntimeError("Unexpected non-skin support")
    frames=np.repeat(base[None,:,:],PHASES,axis=0)
    frames[:,ids]=np.asarray(r["new_positions"],dtype="<f4")
    assert np.array_equal(frames[0].view("<u4"),base.view("<u4"))
    assert np.array_equal(frames[:,~active].view("<u4"),np.broadcast_to(base[~active],frames[:,~active].shape).view("<u4"))
    with np.load(args.render_base,allow_pickle=False) as z:
        if not np.array_equal(base.view("<u4"),z["base"].view("<u4")):
            raise RuntimeError("Independently rendered source base differs")
        for j,k in ((0,"phase_0.0"),(30,"phase_0.5"),(60,"phase_1.0")):
            if not np.array_equal(frames[j].view("<u4"),z[k].view("<u4")):
                raise RuntimeError("Independent actual rendered sample differs "+k)
    # Independently recheck the actual rounded ordinal rows; no interpolation.
    visibility=[]
    worst=[1.,1.,1.,1.,0.]
    for j,frame in enumerate(frames):
        check=r["margin_check_render_coordinates"](frame)
        if (check["strict_pairs"] or check["sensitivity_pairs"] or any(check["shape"][4:]) or
                check["contact"][1] or check["contact"][0]>1e-7 or check["outside_eye_max_m"]!=0):
            raise RuntimeError("Ordinal failed original numerical gate "+str(j))
        s=check["shape"]
        worst=[min(worst[0],s[0]),max(worst[1],s[1]),min(worst[2],s[2]),max(worst[3],s[3]),max(worst[4],check["contact"][0])]
        visibility.append(r["group_counts"](r["residuals"](frame.astype(np.float64),2)).tolist())
    visibility=np.asarray(visibility,dtype=int)
    assert visibility.shape==(61,6)
    assert not any(visibility[-1])
    # Original three-angle nine-point visibility test remains intact; new
    # full-grid reversals, if present, are reported (not hidden or corrected).
    rises=np.maximum(np.diff(visibility,axis=0),0)
    print("CLOCK_GEOMETRY",dict(rows=61,outside_support_bit_exact=True,eye_cornea_bit_exact=True,
        actual_previous_render_samples_bit_exact=3,worst_edge_area_relative_radial=worst,
        visibility_open_mid_closed=visibility[[0,30,60]].tolist(),
        dense_visibility_positive_steps=int((rises>0).sum()),max_visibility_rise_px=int(rises.max()),
        first_all_zero_ordinal=next(i for i,v in enumerate(visibility) if not any(v))),flush=True)
    # The known source socket contour has seven fixed material samples on
    # each upper/lower margin. Average the central three across each eye.
    # GNM Y-up fixed portrait coordinate; geometric proxy, not clinical
    # same 11.5mm camera measurement or eyelid muscle simulation.
    upper=[];lower=[]
    for pair in source["pairs"]:
        u=source["points"](frames,pair[0])[:,2:5,:]
        l=source["points"](frames,pair[1])[:,2:5,:]
        upper.append(u[:,:,1].mean(1));lower.append(l[:,:,1].mean(1))
    upper=np.array(upper).T*1000;lower=np.array(lower).T*1000
    descent=upper[0]-upper;rise=lower-lower[0]
    gap=upper-lower
    time_down=np.array([ordinal_time(j,True) for j in range(61)])/1000
    time_up=np.array([ordinal_time(j,False) for j in range(60,-1,-1)])/1000
    vel_down=np.diff(descent,axis=0)/np.diff(time_down)[:,None]
    vel_up=np.diff(upper[::-1],axis=0)/np.diff(time_up)[:,None]
    print("CLOCK_ACTUAL_MARGIN_PROXY",dict(upper_descent_mm=descent[-1].tolist(),
        lower_rise_mm=rise[-1].tolist(),open_gap_mm=gap[0].tolist(),closed_gap_mm=gap[-1].tolist(),
        down_ordinal_average_max_mm_s=vel_down.max(0).tolist(),up_ordinal_average_max_mm_s=vel_up.max(0).tolist(),
        closing_reopening_speed_ratio=(vel_down.max(0)/vel_up.max(0)).tolist(),
        upper_descent_reversals=int((np.diff(descent,axis=0)<0).sum()),
        largest_upper_reverse_mm=float(np.maximum(-np.diff(descent,axis=0),0).max()),
        largest_adjacent_source_step_mm=float(np.max(np.linalg.norm(np.diff(frames[:,ids].astype(np.float64),axis=0),axis=2))*1000)),flush=True)
    for fps in FPS:
        # Peak exactly one known shutter sample. Add resting margin frames
        # without adjusting actual event times; frames sample instant only.
        start=math.floor(-float(CLOSE)*fps/1000)-1
        end=math.ceil(float(OPEN)*fps/1000)+1
        ticks=list(range(start,end+1))
        qs=[at_frame(k,fps) for k in ticks]
        out=frames[np.asarray(qs)]
        assert np.array_equal(out[0].view("<u4"),base.view("<u4")) and np.array_equal(out[-1].view("<u4"),base.view("<u4"))
        assert qs[ticks.index(0)]==60
        assert qs[0:2]==[0,0] and qs[-2:]==[0,0]
        delta=np.linalg.norm(np.diff(out[:,ids].astype(np.float64),axis=0),axis=2)*1000
        closing=[i for i,k in enumerate(ticks[:-1]) if k<0]
        opening=[i for i,k in enumerate(ticks[:-1]) if k>=0]
        vdown=np.diff(descent[qs],axis=0)*fps
        vup=np.diff(upper[qs],axis=0)*fps
        print("CLOCK_VIDEO_SAMPLE",json.dumps(dict(fps=fps,frames=ticks,ordinal=qs,
            exact_peak_frames=qs.count(60),onset_ms_relative_peak=-float(CLOSE),end_ms_relative_peak=float(OPEN),
            max_jump_mm=float(delta.max()),max_closing_jump_mm=float(delta[closing].max()),
            max_opening_jump_mm=float(delta[opening].max()),opening_entry_exit_exact=True,
            central_upper_closing_max_sampled_mm_s=vdown[closing].max(0).tolist(),
            central_upper_reopening_max_sampled_mm_s=vup[opening].max(0).tolist(),
            frontal_cornea_pixels=visibility[qs,2:4].tolist(),offset_sweep=scan_offsets(fps,visibility)),
            sort_keys=True),flush=True)
    print("CLOCK_FIXED_SAMPLE_ONLY; no geometry interpolation, no exposure/rolling shutter, no runtime cache, no live animation acceptance",flush=True)


if __name__=="__main__":
    main()
