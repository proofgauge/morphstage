"""Source-only plantar geometry/pressure gap audit, no new foot solver.

Fixed material regions are coarse anatomical proxies from the neutral GNM
mesh and its ankle/toe-base joints. A geometric height band is not pressure,
a finite point contact is not a force-bearing area, and no skin is flattened
or moved. Outputs are aggregates; no mesh or original BVH is saved.
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import FLOOR,FLOOR_TOL_L,SOURCE_WEIGHTS,_source_frames
from lib.hold_support_roll_diagnostic import diagnose_support_roll
from lib.gnm_io import load_gnm_asset, apply_morphs
from lib.plant import foot_masks

SIDES=("left","right")
REGIONS=("posterior_third_proxy","midfoot_third_proxy","anterior_third_before_toe_base_proxy","toe_distal_proxy")
DEPTHS_M=np.array([0.,.0001,.0005,.001,.002,.004,.008,.016,.032,.064])
TARGET_AREAS_CM2=(1.,5.,10.,20.) # geometric probes, NOT clinical requirements


def clip_barycentric(poly,s,limit,keep_above):
    """Clip material-coordinate affine field in triangle barycentric space."""
    out=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0),strict=True):
        sa,sb=float(a@s-limit),float(b@s-limit)
        ia,ib=(sa>=0,sb>=0) if keep_above else (sa<=0,sb<=0)
        if ia:out.append(a.copy())
        if ia!=ib:out.append(a+(b-a)*(sa/(sa-sb)))
    return np.asarray(out).reshape(-1,3)


def split_material_triangles(tri,along,bounds):
    """Fan-triangulate once in fixed source material coordinates.

    The four longitudinal bins partition every original triangle; only
    zero-area shared boundaries may be counted twice. In the degenerate
    case of a triangle exactly on an internal cut, assign it to one bin.
    """
    tri=np.asarray(tri,dtype=np.int64);along=np.asarray(along,dtype=np.float64);bounds=np.asarray(bounds,dtype=np.float64)
    if (tri.ndim!=2 or tri.shape[1]!=3 or along.ndim!=1 or bounds.shape!=(5,) or
        not np.isfinite(along).all() or not np.isfinite(bounds).all() or np.any(np.diff(bounds)<=0) or
        np.any(tri<0) or np.any(tri>=len(along))):
        raise ValueError("invalid fixed region geometry")
    refs=[];weights=[];regions=[];source_tri=[]
    I=np.eye(3)
    for k,ids in enumerate(tri):
        s=along[ids]
        if s.min()<bounds[0]-1e-12 or s.max()>bounds[-1]+1e-12:
            raise ValueError("material field outside bounds")
        if s.min()==s.max():
            q=min(3,max(0,int(np.searchsorted(bounds,s[0],side="right")-1)))
            refs.append(ids);weights.append(I);regions.append(q);source_tri.append(k)
            continue
        for q in range(4):
            if s.max()<=bounds[q] or s.min()>=bounds[q+1]:continue
            poly=clip_barycentric(I,s,bounds[q],True)
            poly=clip_barycentric(poly,s,bounds[q+1],False)
            for j in range(1,len(poly)-1):
                b=poly[[0,j,j+1]]
                # Barycentric determinant equals signed fractional area.
                if np.linalg.det(b)>1e-14:
                    refs.append(ids);weights.append(b);regions.append(q);source_tri.append(k)
    return (np.asarray(refs,dtype=np.int64).reshape(-1,3),
            np.asarray(weights,dtype=np.float64).reshape(-1,3,3),
            np.asarray(regions,dtype=np.int64),np.asarray(source_tri,dtype=np.int64))


def area_fraction_below(sorted_y,h):
    """Exact fraction of linear triangle geometry below a scalar plane.

    Projected area scales by this same barycentric fraction, independent
    of triangle slope. Fully flat at h is included; no pseudo-area for a
    lone vertex or line. y sorted row-wise, h a finite scalar.
    """
    y=np.asarray(sorted_y,dtype=np.float64)
    if (y.ndim!=2 or y.shape[1]!=3 or not np.isfinite(y).all() or
        np.any(np.diff(y,axis=1)<0) or not np.isfinite(h)):
        raise ValueError("invalid triangle height field")
    a,b,c=y.T
    f=np.zeros(len(y))
    f[h>=c]=1.;i=(a<h)&(h<b);f[i]=(h-a[i])**2/((b[i]-a[i])*(c[i]-a[i]))
    i=(b<=h)&(h<c)&(a<c);f[i]=1.-(c[i]-h)**2/((c[i]-a[i])*(c[i]-b[i]))
    return np.clip(f,0.,1.)


def band_fraction(sorted_y,lower,upper):
    if not np.isfinite([lower,upper]).all() or lower>upper:raise ValueError("invalid height interval")
    # Include the lower plane if it is an exactly coplanar face.
    return np.maximum(0.,area_fraction_below(sorted_y,upper)-
                      area_fraction_below(sorted_y,np.nextafter(lower,-np.inf)))


class PlantarRegionGeometry:
    """Fixed coarse region partition based on *source neutral*, not pose."""
    def __init__(self,asset,raw,neutral,side,mask):
        self.side=side;self.ids=np.flatnonzero(mask)
        if len(self.ids)<50:raise ValueError("missing source foot region")
        gn=asset["rig"]["jointNames"];names={s:i for i,s in enumerate(gn)}
        # GNM has no individual labelled toe-pad/heel-pad tissue or metatarsal heads;
        # the native toe-base is only a longitudinal proxy.
        f,t=names[side+"_foot"],names[side+"_toe_base"]
        self.toe=t; self.ankle=f
        bind=asset["joint_bind"].astype(np.float64)
        axis=bind[t]-bind[f];axis[1]=0;axis/=np.linalg.norm(axis)
        self.axis=axis;self.along=(raw[self.ids].astype(np.float64)-bind[f])@axis
        lo,hi=float(self.along.min()),float(self.along.max())
        mid=float((bind[t]-bind[f])@axis)
        if not lo<mid<hi:raise ValueError("toe-base outside foot bounds")
        self.bounds=np.r_[np.linspace(lo,mid,4),hi]
        self.full_tri_global=asset["indices"].reshape(-1,3)
        self.full_tri_global=self.full_tri_global[np.all(mask[self.full_tri_global],axis=1)]
        if not np.all(asset["masks"]["skin"][self.full_tri_global]):raise ValueError("not skin exterior")
        remap=np.full(len(mask),-1,dtype=np.int64);remap[self.ids]=np.arange(len(self.ids))
        self.tri=remap[self.full_tri_global]
        rest=raw[self.ids].astype(np.float64)[self.tri]
        normal=np.cross(rest[:,1]-rest[:,0],rest[:,2]-rest[:,0])
        self.rest_down=normal[:,1]<0
        self.ref,self.weight,self.region,self.source_face=split_material_triangles(self.tri,self.along,self.bounds)
        self.material_down=self.rest_down[self.source_face]
        if not self.material_down.any():raise ValueError("source has no oriented plantar surface")
        # Independent conservation of projected facet area in the partition.
        p=self.geometry(raw[self.ids])
        orig=.5*np.abs(normal[:,1])
        sf=p["projected"]
        rec=np.bincount(self.source_face,weights=sf,minlength=len(orig))
        if np.max(np.abs(rec-orig))>1e-12:raise ValueError("material partition lost projected area")
        self.toe_weight=np.sum(asset["skin_weight"][self.ids]*(asset["skin_index"][self.ids]==t),axis=1)
        self.summary={
            "foot_vertices":len(self.ids),"full_skin_triangles":len(self.tri),
            "source_downward_skin_triangles":int(self.rest_down.sum()),"split_material_triangles":len(self.ref),
            "projected_area_conservation_max_m2":float(np.max(np.abs(rec-orig))),
            "raw_longitudinal_length_m":hi-lo,
            "raw_max_transverse_width_m":float(np.ptp(raw[self.ids].astype(np.float64)@np.array([-axis[2],0.,axis[0]]))),
            "toe_base_longitudinal_fraction":(mid-lo)/(hi-lo),
            "material_boundaries_as_foot_length_fraction":((self.bounds-lo)/(hi-lo)).tolist(),
            "raw_runtime_neutral_foot_position_delta_max_m":float(np.linalg.norm(
                raw[self.ids].astype(np.float64)-neutral[self.ids].astype(np.float64),axis=1).max()),
            "official_has_leaf_toe_only":bool(asset["joint_parent"][t]==f and not np.any(asset["joint_parent"]==t)),
            "declared_toe_ROM_exists":side+"_toe_base" in asset["rig"]["rom"]}

    def geometry(self,positions):
        v=np.asarray(positions,dtype=np.float64)
        if v.shape!=(len(self.ids),3) or not np.isfinite(v).all():raise ValueError("invalid fixed material positions")
        posed=np.einsum("fij,fjk->fik",self.weight,v[self.ref])
        n=np.cross(posed[:,1]-posed[:,0],posed[:,2]-posed[:,0])
        y=np.sort(posed[:,:,1],axis=1)
        projected=.5*np.abs(n[:,1])
        return {"y":y,"projected":projected,"down_now":n[:,1]<0,"min_y":float(v[:,1].min())}

    def measure(self,positions,strict_floor,tol):
        q=self.geometry(positions);y=q["y"];pr=q["projected"];m=q["min_y"]
        down=self.material_down&q["down_now"]
        all_mem=np.ones(len(y),dtype=bool)
        def bins(values,mask):
            return np.bincount(self.region,weights=values*mask,minlength=4)
        def min_by_region(mask):
            return np.array([float(y[(self.region==i)&mask,0].min()) if np.any((self.region==i)&mask)
                else np.inf for i in range(4)])
        def band(lo,hi,mask):
            return bins(pr*band_fraction(y,lo,hi),mask)
        def prox(depth,mask):
            return bins(pr*area_fraction_below(y,m+depth),mask)
        regmin=min_by_region(down)
        if not np.isfinite(regmin).all():raise ValueError('missing downward surface in one fixed anatomical proxy')
        depths=np.vstack([prox(d,down) for d in DEPTHS_M])
        strict=band(strict_floor-tol,strict_floor+tol,down)
        strict_any=band(strict_floor-tol,strict_floor+tol,all_mem)
        # Hypothetical geometric height depth for reference cm², independent
        # of physical pressure. The full facet sum is an upper bound on
        # unique projected area, so this is an optimistic depth requirement.
        # No deformation is generated or imposed.
        req=[]
        for region in range(4):
            ss=down&(self.region==region);tr=y[ss];ar=pr[ss]
            vals=[]
            for target in TARGET_AREAS_CM2:
                a=target*1e-4
                if ar.sum()<a:vals.append(None);continue
                lo,hi=0.,float(max(tr[:,2].max()-m,0.))
                for _ in range(38):
                    mid=.5*(lo+hi)
                    if float(np.sum(ar*area_fraction_below(tr,m+mid)))>=a:hi=mid
                    else:lo=mid
                vals.append(hi)
            req.append(vals)
        tri=positions[self.tri]
        tri_n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        strict_full_tri=np.all(np.abs(tri[:,:,1]-strict_floor)<=tol,axis=1)
        # Exact finite planar region requires a full nondegenerate face
        # coplanar with the plane. Float bit equality is NOT pressure.
        strict_coplanar=np.all(tri[:,:,1]==strict_floor,axis=1)
        # Geometry-derived support for a non-penetrating vertically moved
        # copy at its global minimum: any truly coplanar triangle?
        min_coplanar=np.all(tri[:,:,1]==m,axis=1)
        return {
            "actual_min_floor_m":m-strict_floor,
            "region_plantar_min_height_above_surface_min_m":(regmin-m).tolist(),
            "region_projected_facet_sum_m2":bins(pr,down).tolist(),
            "strict_floor_band_region_projected_sum_m2":strict.tolist(),
            "strict_floor_band_any_skin_upper_sum_m2":strict_any.tolist(),
            "strict_legacy_whole_triangle_count":int(np.sum(strict_full_tri)),
            "strict_legacy_whole_triangle_projected_sum_m2":float(np.sum(.5*np.abs(tri_n[strict_full_tri,1]))),
            "exact_floor_coplanar_face_count":int(np.sum(strict_coplanar&(np.abs(tri_n[:,1])>0))),
            "exact_minimum_coplanar_face_count":int(np.sum(min_coplanar&(np.abs(tri_n[:,1])>0))),
            "depths_above_actual_min_region_projected_sum_m2":depths.tolist(),
            "optimistic_depth_m_for_region_probe_areas_cm2":req}

    def material(self,local_id):
        s=float(self.along[local_id])
        region=min(3,max(0,int(np.searchsorted(self.bounds,s,side="right")-1)))
        return {"region":REGIONS[region],
                "longitudinal_fraction":(s-self.bounds[0])/(self.bounds[-1]-self.bounds[0]),
                "official_toe_base_skin_weight":float(self.toe_weight[local_id])}


def phase_summary(rows):
    """Bounded phase aggregates only; no per-frame source geometry."""
    def ranges(x):
        a=np.asarray(x,dtype=np.float64)
        return np.stack((a.min(axis=0),a.max(axis=0)),axis=-1).tolist()
    req=[]
    for j in range(4):
        rr=[]
        for k in range(len(TARGET_AREAS_CM2)):
            vals=[x["optimistic_depth_m_for_region_probe_areas_cm2"][j][k] for x in rows]
            finite=[v for v in vals if v is not None]
            rr.append({"reachable_probes":len(finite),"range_m":[min(finite),max(finite)] if finite else None})
        req.append(rr)
    strict=np.array([x["strict_floor_band_region_projected_sum_m2"] for x in rows])
    any_skin=np.array([x["strict_floor_band_any_skin_upper_sum_m2"] for x in rows])
    dep=np.array([x["depths_above_actual_min_region_projected_sum_m2"] for x in rows])
    return {
        "sample_count":len(rows),
        "surface_floor_min_max_m":ranges([x["actual_min_floor_m"] for x in rows]),
        "region_plantar_min_height_above_global_min_range_m":ranges(
            [x["region_plantar_min_height_above_surface_min_m"] for x in rows]),
        "strict_floor_band_plantar_projected_region_range_m2":ranges(strict),
        "strict_floor_band_plantar_projected_total_range_m2":ranges(strict.sum(axis=1)),
        "strict_floor_band_all_skin_total_upper_range_m2":ranges(any_skin.sum(axis=1)),
        "whole_triangle_count_range":ranges([x["strict_legacy_whole_triangle_count"] for x in rows]),
        "exact_minimum_coplanar_face_count_range":ranges([x["exact_minimum_coplanar_face_count"] for x in rows]),
        "whole_projected_plantar_facet_area_range_m2":ranges(
            [np.sum(x["region_projected_facet_sum_m2"]) for x in rows]),
        "region_near_minimum_depth_curve_ranges_m2":ranges(dep),
        "total_near_minimum_depth_curve_ranges_m2":ranges(dep.sum(axis=2)),
        "optimistic_required_depth_ranges_by_region_and_probe":req}


def official_raw(weights,asset):
    path=Path(weights)
    if not path.is_file():raise ValueError("missing official verified weights")
    with path.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("official weights hash mismatch")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(path))
    raw=np.asarray(model(identity=np.zeros(model.identity_dim,np.float32),
                         expression=np.zeros(model.expression_dim,np.float32)),dtype=np.float32)
    if (raw.shape!=asset["positions"].shape or not np.isfinite(raw).all() or
        not np.array_equal(np.asarray(model.triangles).reshape(-1),asset["indices"]) or
        not np.array_equal(np.asarray(model.template_joint_positions,dtype=np.float32),asset["joint_bind"])):
        raise ValueError("official runtime topology/bind mismatch")
    return raw,model.pose_correctives_regressor is not None


def diagnose(clip,asset,raw,official_trained_pose_correctives):
    if asset["manifest"]["sourceWeightsSha256"]!=SOURCE_WEIGHTS:raise ValueError("wrong runtime source")
    neutral=apply_morphs(asset,{})
    data=_source_frames(clip,asset,"right")
    masks=dict(zip(SIDES,foot_masks(neutral),strict=True))
    geometry={s:PlantarRegionGeometry(asset,raw,neutral,s,masks[s]) for s in SIDES}
    rest={};phases={};anchors={}
    for s,g in geometry.items():
        tol=FLOOR_TOL_L*data["lengths"][s]
        rest[s]={"fixed_anatomical_proxy":g.summary,"strict_floor_tolerance_m":tol}
        for k,v in (("official_unloaded_neutral",raw),("runtime_unloaded_neutral",neutral)):
            pts=v[g.ids].astype(np.float64);floor=float(pts[:,1].min())
            rest[s][k]=g.measure(pts,floor,tol)
    # Every one of the original exact measured poses is checked by the old
    # full gated pipeline; no source interval changes or extra measured
    # samples. Unknown receives descriptive geometry only, not contact.
    visited=[]
    def measure(i,t,root,feet,ankles,state):
        visited.append(i)
        for s in SIDES:
            g=geometry[s];tol=FLOOR_TOL_L*data["lengths"][s]
            row=g.measure(feet[s],FLOOR,tol)
            if state is not None and s==state[1]:
                anchor=state[0];mat=g.material(state[2])
                if anchor in anchors and anchors[anchor]!=mat:raise ValueError("old material anchor changed")
                anchors[anchor]=mat
                if s=="left":phase="left_ambiguous_conditional_2913_2919"
                elif 2931<=i<=2934:phase="right_unanimous_estimated_heel_2931_2934"
                elif 2941<=i<=2948:phase="right_unanimous_estimated_toe_2941_2948"
                else:phase="right_ambiguous_conditional_other"
            elif state is None:phase="unknown_no_contact_inferred_"+s
            else:phase="opposite_foot_descriptive_only_"+s
            phases.setdefault(phase,[]).append(row)
    old=diagnose_support_roll(clip,asset,support_trace_callback=measure)
    if not old["conditional_discrete_and_one_subtick_numeric_pass"] or visited!=list(range(2913,2949)):
        return {"accepted":False,"baseline_pass":False,"prior":old}
    return {"accepted":False,"baseline_pass":True,"source_sha256":clip.sha256,
            "old_36_measured_frames_unchanged":len(visited),
            "source_uncertainty":old["marker_uncertainty"],
            "region_definition":list(REGIONS),"depths_above_own_minimum_m":DEPTHS_M.tolist(),
            "geometric_area_probes_cm2":list(TARGET_AREAS_CM2),
            "official_trained_pose_correctives_present":bool(official_trained_pose_correctives),
            "no_force_or_load_model":True,"no_foot_deformation_applied":True,
            "rest":rest,"fixed_anchors_anatomical_proxy":anchors,
            "phase_aggregate":{k:phase_summary(v) for k,v in phases.items()}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file",type=Path);p.add_argument("verified_gnm_pack",type=Path)
    p.add_argument("official_weights",type=Path)
    a=p.parse_args();size=HOLD_REFERENCES["004"][0]
    if a.reference_file.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    asset=load_gnm_asset(a.verified_gnm_pack)
    raw,trained=official_raw(a.official_weights,asset)
    print(json.dumps(diagnose(clip,asset,raw,trained),indent=2,allow_nan=False))
if __name__=="__main__":main()
