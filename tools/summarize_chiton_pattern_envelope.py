"""Aggregate the compact 25-frame envelope study and one budget-only idea.

The one optional study is a uniform circumferential distribution of
extra meridional arc-length *budget*, cumulative monotone from waist
to hem, using the fixed reference-frame0 material. It does not generate
a sewing pattern or geometry, change any waist or hem circumference,
or choose measured body support as actual cloth. It is a conditional
necessary planar-plane study only.
"""
from pathlib import Path
import argparse,json

def summarize(packet):
    frames=packet["frames"]
    if [f["frame"] for f in frames]!=list(range(25)):raise ValueError("Require exactly 25 ordered samples")
    fields=packet["schema"]["row_fields"];sf=packet["schema"]["section_fields"];rf=packet["schema"]["reach_fields"]
    out={"frames":len(frames),"pose_pattern_rest_variation":{},"rows":[]}
    for key in ("max_rest_edge_drift_from_frame0_mm","max_rest_ring_circumference_drift_from_frame0_mm","max_rest_waist_to_hem_meridian_drift_from_frame0_mm"):
        w=max(frames,key=lambda f:f[key]);out["pose_pattern_rest_variation"][key]=dict(mm=w[key],frame=w["frame"])
    knee=[]
    for f in frames:
        for k in f["actual_knee_height_sections"]:
            knee.append(dict(frame=f["frame"],**k,nearest_row_spare_mm=k["nearest_row_rest_circumference_mm"]-k["required_planar_perimeter_lb_mm"]))
    out["actual_knee_plane_nearest_row_spare_descriptive"]=min(knee,key=lambda x:x["nearest_row_spare_mm"])
    B=0.;budget=[]
    for idx in range(12):
        row=idx+1
        data=[]
        for f in frames:
            b,nom,obs=f["compact_rows"][idx];v=dict(zip(fields,b,strict=True))
            assert v["row"]==row
            if nom is None or obs is None:raise ValueError("Incomplete actual section")
            def plane(s):
                sec=dict(zip(sf,s[0],strict=True))
                reach=[dict(zip(rf,a,strict=True)) for a in s[1:]]
                return dict(section=sec,reference_reach=reach[0],rest_reach=reach[1],generous_reach=reach[2])
            data.append(dict(frame=f["frame"],base=v,nominal=plane(nom),observed_mean=plane(obs)))
        p=dict(row=row,reference_circumference_mm=data[0]["base"]["reference_frame0_perimeter_mm"])
        for key in ("nominal","observed_mean"):
            z=[dict(frame=v["frame"],**v[key]) for v in data]
            maxa=lambda group,field:max(z,key=lambda v:v[group][field])
            fields_p={
                "perimeter_shortfall_frames":[v["frame"] for v in z if v["section"]["reference_circumference_shortfall_mm"]>.01],
                "perimeter_shortfall_current_rest_frames":[v["frame"] for v in z if v["section"]["current_rest_circumference_shortfall_mm"]>.01],
                "perimeter_shortfall_generous_old_upper_frames":[v["frame"] for v in z if v["section"]["generous_old_upper_perimeter_shortfall_mm"]>.01],
                "worst_reference_perimeter_shortfall_mm":maxa("section","reference_circumference_shortfall_mm")["section"]["reference_circumference_shortfall_mm"],
                "worst_reference_perimeter_frame":maxa("section","reference_circumference_shortfall_mm")["frame"],
                "extra_reference_arc_witness_frames":[v["frame"] for v in z if v["reference_reach"]["extra_material_arc_lower_bound_mm"]>.01],
                "extra_current_rest_arc_witness_frames":[v["frame"] for v in z if v["rest_reach"]["extra_material_arc_lower_bound_mm"]>.01],
                "extra_generous_upper_arc_witness_frames":[v["frame"] for v in z if v["generous_reach"]["extra_material_arc_lower_bound_mm"]>.01],
                "largest_reference_uniform_arc_lower_bound_mm":maxa("reference_reach","extra_material_arc_lower_bound_mm")["reference_reach"]["extra_material_arc_lower_bound_mm"],
                "largest_reference_uniform_arc_frame":maxa("reference_reach","extra_material_arc_lower_bound_mm")["frame"],
                "largest_current_rest_arc_lower_bound_mm":maxa("rest_reach","extra_material_arc_lower_bound_mm")["rest_reach"]["extra_material_arc_lower_bound_mm"],
                "largest_generous_arc_lower_bound_mm":maxa("generous_reach","extra_material_arc_lower_bound_mm")["generous_reach"]["extra_material_arc_lower_bound_mm"]}
            p[key]=fields_p
        # Exact actual endpoints (not necessarily planar) held relative
        # to the actual fixed waist: chord lower bound for material arc.
        w=max(data,key=lambda x:x["base"]["actual_pose_chord_over_reference_max_mm"])
        p["actual_chord_over_reference_frames"]=[v["frame"] for v in data if v["base"]["actual_pose_chord_over_reference_count"]]
        p["actual_chord_over_reference_max_mm"]=w["base"]["actual_pose_chord_over_reference_max_mm"]
        p["actual_chord_over_reference_worst_frame"]=w["frame"]
        w=max(data,key=lambda x:x["base"]["actual_pose_chord_over_rest_max_mm"])
        p["actual_chord_over_current_rest_max_mm"]=w["base"]["actual_pose_chord_over_rest_max_mm"]
        p["actual_chord_over_current_rest_worst_frame"]=w["frame"]
        p["worst_nonplanarity_mm"]=max(v["base"]["observed_y_range_mm"] for v in data)
        Bnew=max(B,p["nominal"]["largest_reference_uniform_arc_lower_bound_mm"])
        budget.append(dict(row=row,uniform_cumulative_reserve_mm=Bnew,increment_in_this_band_mm=Bnew-B,
                           nominal_sampled_arc_residual_mm=max(0.,p["nominal"]["largest_reference_uniform_arc_lower_bound_mm"]-Bnew),
                           observed_sampled_arc_residual_mm=max(0.,p["observed_mean"]["largest_reference_uniform_arc_lower_bound_mm"]-Bnew),
                           unchanged_reference_perimeter_mm=p["reference_circumference_mm"],
                           unchanged_nominal_perimeter_failing_frames=p["nominal"]["perimeter_shortfall_frames"]))
        B=Bnew;out["rows"].append(p)
    out["single_abstract_uniform_longitudinal_reserve_study"]={"rows":budget,"final_uniform_extra_material_arc_mm":B,
        "model":"Nominal sampled level rings, each meridian has common nonnegative cumulative reference material-length reserve, no change to fixed waist/nominal levels/ring perimeters",
        "decision":"HOLD if any nominal circumference condition still fails; even passing all reach inequalities would not establish cloth shape or admissible finite contact"}
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("json",type=Path);x=p.parse_args()
    data=json.loads(x.json.read_text())
    print(json.dumps(summarize(data),indent=2,allow_nan=False))
if __name__=="__main__":main()
