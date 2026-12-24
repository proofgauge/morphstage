"""One stateful numerical patch fixture on genuine GNM; not a material fit or cloth solver."""
from __future__ import annotations
import argparse, copy, hashlib, itertools, json, math, time
from pathlib import Path
from unittest.mock import patch
import numpy as np
import diagnose_knee_hem as k
from diagnose_fixed_pose_wind_pulse import EXPECTED
ROOT=Path(__file__).resolve().parents[1]
d=k.d
FPS=24
# All invented fixture parameters, chosen once, not actual linen properties.
RHO=.18             # kg/m^2, lumped using original material face area
K_STRETCH=12.      # N/m, increment about the initial posed edge length
K_REGULARIZE=1.2     # N/m, edge-displacement difference, numerical not physical bend
DAMP_RATE=10.       # 1/s, mass proportional
PRESSURE_SCALE=.05  # Pa per existing dimensionless force projection
STRAIN_TOL=1.e-5    # existing per-edge log non-worsening numerical allowance
GAP_PAD=11.e-6      # existing finite distance query subtracts 10um; 1um extra
DIRECTION=np.array([math.sin(math.radians(40)),0,math.cos(math.radians(40))])
NFRAMES=12
SUBSTEPS=(128,256)

def load_case(accel):
    for name,want in EXPECTED.items():
        assert hashlib.sha256((ROOT/"assets/gnm"/name).read_bytes()).hexdigest()==want
    a=d.load_gnm_asset();assert a["joint_morphs"]
    s=k.make_scene("athletic",a,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    oracle=k.use_diagnostic_acceleration(4096) if accel else None
    with patch.object(d.character,"get_asset",lambda:a),patch.object(d.character,"_WIND_STATE",{}),patch.object(d.plant,"_STATE",{}):
        e=d.character.evaluate_character(s,2/FPS)
    assert np.array_equal(e["wind_force"],np.zeros(3,np.float32)),e["wind_force"]
    return e,oracle

def lengths(p,E):
    return np.linalg.norm(p[E[:,1]]-p[E[:,0]],axis=1)

def cross(p,T):
    a,b,c=p[T[:,0]],p[T[:,1]],p[T[:,2]]
    return np.cross(b-a,c-a)

def norm(x):
    return np.linalg.norm(x,axis=-1)

def bernstein(coeff):
    # Power basis, last axis coefficients; Bernstein coefficients bound p(t) on [0,1].
    degree=coeff.shape[-1]-1
    out=np.empty_like(coeff)
    for j in range(degree+1):
        out[...,j]=sum(coeff[...,i]*math.comb(j,i)/math.comb(degree,i) for i in range(j+1))
    return out

def edge_bounds(p,q,E):
    a=p[E[:,1]]-p[E[:,0]]
    b=q[E[:,1]]-q[E[:,0]]-a
    dot=lambda x,y:np.einsum("ij,ij->i",x,y)
    t=np.clip(np.divide(-dot(a,b),dot(b,b),out=np.zeros(len(a)),where=dot(b,b)>0),0,1)
    lo=norm(a+t[:,None]*b);hi=np.maximum(norm(a),norm(a+b))
    return np.maximum(0,lo-1.e-10),hi+1.e-10

def area_and_orientation_bounds(p,q,T,reference_normal):
    e=p[T[:,1]]-p[T[:,0]];f=p[T[:,2]]-p[T[:,0]]
    de=q[T[:,1]]-q[T[:,0]]-e;df=q[T[:,2]]-q[T[:,0]]-f
    a=np.cross(e,f);b=np.cross(de,f)+np.cross(e,df);c=np.cross(de,df)
    dot=lambda x,y:np.einsum("ij,ij->i",x,y)
    sq=bernstein(np.stack([dot(a,a),2*dot(a,b),dot(b,b)+2*dot(a,c),2*dot(b,c),dot(c,c)],axis=1))
    ori=bernstein(np.stack([dot(a,reference_normal),dot(b,reference_normal),dot(c,reference_normal)],axis=1))
    return np.maximum(0,.5*np.sqrt(np.maximum(0,sq.min(1)))-1.e-12),.5*np.sqrt(np.maximum(0,sq.max(1)))+1.e-12,ori.min(1)-1.e-12

def separator_for_vertex(p,common,A,B,D):
    # A separating plane through the shared vertex. Find nearest point to
    # zero on convex hull of the four signed, normalized rays, then verify
    # the actual raw rays with displacement bounds (no reliance on LS tolerance).
    ids=np.array(A+B);sg=np.array([1,1,-1,-1],float)
    rays=(p[ids]-p[common])*sg[:,None]
    V=rays/norm(rays)[:,None]
    candidates=[]
    for size in range(1,5):
        for ii in itertools.combinations(range(4),size):
            W=V[np.array(ii)];G=W@W.T
            M=np.block([[G,np.ones((size,1))],[np.ones((1,size)),np.zeros((1,1))]])
            rhs=np.r_[np.zeros(size),1.]
            w,_,_,_=np.linalg.lstsq(M,rhs,rcond=None)
            ww=w[:-1]
            if np.all(ww>=-1.e-10) and abs(ww.sum()-1)<1.e-9:
                candidates.append(ww@W)
    if not candidates:return -1.
    axis=min(candidates,key=lambda v:np.linalg.norm(v))
    if np.linalg.norm(axis)<1.e-10:return -1.
    axis/=np.linalg.norm(axis)
    return float(np.min(rays@axis-D[ids]-D[common]-1.e-9))

def separator_for_edge(p,common,A,B,D):
    i,j=common; a=A[0];b=B[0]
    e=p[j]-p[i];v=p[a]-p[i];w=p[b]-p[i]
    na=np.cross(e,v);nb=np.cross(e,w);axis=na-nb
    if np.linalg.norm(axis)<1.e-10:return -1.
    axis/=np.linalg.norm(axis)
    de=D[i]+D[j];dv=D[i]+D[a];dw=D[i]+D[b]
    err=lambda u,du:np.linalg.norm(e)*du+np.linalg.norm(u)*de+de*du
    return float(min(na@axis-err(v,dv),-nb@axis-err(w,dw))-1.e-12)

def contact_certificate(e,p,T,affected,D):
    # Every point on a linearly interpolated triangle moves by no more than
    # the largest displacement of its vertices. Static baseline finite
    # distances larger than that bound + clearance certify separation.
    A=p[T[affected]];mx=float(D.max());res={}
    def external(label,B,gap):
        _,cl,hi,npairs=k.contact_pairs(A,B,minimum=False,threshold=gap+mx+GAP_PAD)
        res[label]=dict(required_mm=gap*1000,initial_bad_for_all_time_bound=len(cl),initial_strict_cross=len(hi),broad_pairs=npairs)
    skin=e["asset"]["parts"]["skin"].reshape(-1,3)
    external("body8",e["body"][skin],d.collide.BODY_CLEARANCE)
    target_rank=d.collide.garment_rank("chiton_lower")
    for L in e["layers"]:
        name=L["name"]
        if name=="chiton_lower":continue
        rank=d.collide.garment_rank(name)
        if rank is None:continue
        eligible=(rank>target_rank and d.collide.stays_under_outer("chiton_lower")) or (rank<target_rank and d.collide.stays_under_outer(name))
        label=("layer6_gate_" if eligible else "layer6_descriptive_")+name
        external(label,L["posed"][L["indices"].reshape(-1,3)],d.collide.LAYER_CLEARANCE)
    _,cl,hi,npairs=k.contact_pairs(A,p[T],minimum=False,threshold=2*mx+GAP_PAD)
    fs=[set(x.tolist()) for x in T]
    nonadj=lambda pairs:{tuple(sorted((int(affected[i]),int(j)))) for i,j in pairs if not fs[int(affected[i])].intersection(fs[int(j)])}
    adj=set()
    for i in affected:
        for j,t in enumerate(T):
            if i==j:continue
            sh=fs[int(i)].intersection(fs[j])
            if sh:adj.add(tuple(sorted((int(i),j))))
    vertex=[];edge=[]
    for i,j in sorted(adj):
        sh=sorted(fs[i]&fs[j]);a=sorted(fs[i]-fs[j]);b=sorted(fs[j]-fs[i])
        if len(sh)==1:
            vertex.append(separator_for_vertex(p,sh[0],a,b,D))
        elif len(sh)==2:
            edge.append(separator_for_edge(p,sh,a,b,D))
        else:raise RuntimeError("duplicate face")
    result=dict(finite_external=res,nonadjacent_close=len(nonadj(cl)),nonadjacent_strict_cross=len(nonadj(hi)),self_broad_pairs=npairs,
       adjacent_vertex_pairs=len(vertex),adjacent_vertex_uncertified=int(np.count_nonzero(np.array(vertex)<=0)),adjacent_vertex_margin_m=min(vertex,default=None),
       adjacent_edge_pairs=len(edge),adjacent_edge_uncertified=int(np.count_nonzero(np.array(edge)<=0)),adjacent_edge_cross_margin_m2=min(edge,default=None),
       all_trajectory_max_displacement_mm=mx*1000)
    result["all_time_bound_pass"]=not any(x["initial_bad_for_all_time_bound"] or x["initial_strict_cross"] for x in res.values()) and not any(result[z] for z in ("nonadjacent_close","nonadjacent_strict_cross","adjacent_vertex_uncertified","adjacent_edge_uncertified"))
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--accelerated-nearest",action="store_true")
    args=ap.parse_args();start=time.monotonic();e,oracle=load_case(args.accelerated_nearest)
    L=k.extract_layer(e,"chiton_lower")
    p=L["posed"].astype(float);r=L["positions"].astype(float);T=L["indices"].reshape(-1,3).astype(int)
    assert len(p)==520 and len(T)==960
    assert d.wardrobe.CHITON_LOWER_SPEC["segments"]==40
    # Predetermined tiny patch at free hem: rows 10,11,12; columns 3..7.
    ids=np.array([40*i+j for i in range(10,13) for j in range(3,8)])
    free=np.array([40*i+j for i in (11,12) for j in (4,5,6)])
    fixed=~np.isin(np.arange(len(p)),free)
    affected=np.flatnonzero(np.isin(T,free).any(1))
    assert np.isin(T[affected],ids).all()
    E=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1),axis=0)
    E=E[np.isin(E,free).any(1)]
    rim=np.arange(480,520);RE=np.stack([rim,np.roll(rim,-1)],axis=1)
    ref_l=lengths(p,E);mat_l=lengths(r,E);mat_a=.5*norm(cross(r,T[affected]));base_c=cross(p,T[affected]);base_a=.5*norm(base_c)
    assert min(ref_l.min(),mat_l.min(),base_a.min(),mat_a.min())>1.e-9
    ref_n=base_c/norm(base_c)[:,None]
    e0=np.abs(np.log(ref_l/mat_l));a0=np.abs(np.log(base_a/mat_a))
    elo=mat_l*np.exp(-e0-STRAIN_TOL);ehi=mat_l*np.exp(e0+STRAIN_TOL)
    alo=mat_a*np.exp(-a0-STRAIN_TOL);ahi=mat_a*np.exp(a0+STRAIN_TOL)
    old_rim=lengths(p,RE).sum()
    areas=.5*norm(cross(r,T));m=np.zeros(len(p));F=np.zeros_like(p)
    face_n=cross(p,T);normal=face_n/norm(face_n)[:,None]
    # Normal projection, pressure and all material constants are ours.
    # Orientation sign reverses with stimulus; baseline face normals held fixed.
    on_vector=.8*.65*DIRECTION
    pressure=PRESSURE_SCALE*(normal@on_vector)[:,None]*normal
    for col in range(3):
        np.add.at(m,T[:,col],areas*RHO/3)
        np.add.at(F,T[:,col],pressure*areas[:,None]/3)
    assert np.all(m[free]>0) and np.isfinite(F[free]).all()
    degree=np.bincount(E.ravel(),minlength=len(p))
    omega=math.sqrt(float(np.max(2*degree[free]*(K_STRETCH+K_REGULARIZE)/m[free])))
    mu=m[free]
    # Existing point-side heuristic sampled once at the old geometry; the
    # all-time finite surface bound below is different from point sampling.
    surf=d.collide.body_surface(e["body"],d._collision_normals(e),e["asset"]["masks"]["skin"])
    points,_=d.samples(p,T,np.isin(np.arange(len(T)),affected))
    inside_old,worst_old=d.collide.penetration_stats(points,surf,0.0)
    signed_grid=d.SkinFaceGrid(e["body"],e["asset"]["parts"]["skin"],d.recompute_normals(e["body"],e["asset"]["parts"]["skin"]))
    valid=np.flatnonzero(signed_grid.used);bp=e["body"][valid].astype(float)
    signs={"positive":0,"negative":0,"ambiguous":0,"missing":0}
    for q in points:
        j=int(np.argmin(norm(bp-q)));hit=signed_grid.nearest(q,int(valid[j]),float(norm(bp[j]-q))+1.e-9)
        key="missing" if hit is None else "ambiguous" if hit.signed is None or hit.signed==0 else "negative" if hit.signed<0 else "positive"
        signs[key]+=1
    out=dict(meta=dict(ours=dict(areal_mass_kg_m2=RHO,stretch_N_m=K_STRETCH,displacement_regularizer_N_m=K_REGULARIZE,damping_rate_per_s=DAMP_RATE,pressure_pa_per_dimensionless_wind=PRESSURE_SCALE),
      pulse="sample-and-hold +/−40deg direction magnitude .8*.65 from [1/24, 2/24) s; zero throughout controls. No measured wind or linen.",old_pose_frame=2,old_wind_force=e["wind_force"].tolist(),patch_rows=ids.tolist(),free_rows=free.tolist(),affected_faces=affected.tolist(),mass_g=(mu*1000).tolist(),max_stiffness_omega_bound_rad_s=omega,
      source_pack=EXPECTED,nearest_oracle=oracle,old_sample_points=len(points),old_point_inside=int(inside_old),old_point_worst_m=float(worst_old),old_exact_skin_signs=signs,
      old_edge_max_abs_log=float(e0.max()),old_area_max_abs_log=float(a0.max()),rim_mm=old_rim*1000,slack_log=STRAIN_TOL,scope="only piecewise linear paths of the six free nodes; no body/other cloth motion, no contact correction, no global garment claim"),
      runs={},time_resolution={},status="HOLD")
    maxD=np.zeros(len(p));histories={}
    def simulate(substeps,sign):
        dt=1/(FPS*substeps);assert dt*omega<.5,dt*omega
        x=p.copy();v=np.zeros_like(p);D=np.zeros(len(p));dvmax=0.;frames=[]
        worst=dict(edge_upper_over_log=0.,edge_lower_over_log=0.,area_upper_over_log=0.,area_lower_over_log=0.,rim_delta_fraction=0.,orientation_lower_m2=float("inf"))
        bad=dict(edge_segments=0,area_segments=0,rim_segments=0,orientation_segments=0)
        def sample(i):
            dis=x[free]-p[free]
            energy=.5*float(np.sum(mu[:,None]*v[free]**2))+.5*K_STRETCH*float(np.sum((lengths(x,E)-ref_l)**2))+.5*K_REGULARIZE*float(np.sum(((x[E[:,1]]-x[E[:,0]])-(p[E[:,1]]-p[E[:,0]]))**2))
            return dict(frame=i,time_s=i/FPS,energy_J=energy,rim_signed_mm=float(np.mean((x[free[3:]]-p[free[3:]])@DIRECTION)*1000),
                max_displacement_mm=float(norm(dis).max()*1000),max_speed_mps=float(norm(v[free]).max()))
        frames.append(sample(0))
        for it in range(NFRAMES*substeps):
            dx=x[E[:,1]]-x[E[:,0]];ll=norm(dx)
            Fe=(K_STRETCH*(ll-ref_l)/ll)[:,None]*dx+K_REGULARIZE*(dx-(p[E[:,1]]-p[E[:,0]]))
            force=np.zeros_like(p)
            np.add.at(force,E[:,0],Fe);np.add.at(force,E[:,1],-Fe)
            if substeps<=it<2*substeps:force+=sign*F
            v[free]+=dt*(force[free]/mu[:,None]-DAMP_RATE*v[free])
            q=x.copy();q[free]+=dt*v[free]
            assert np.isfinite(q).all() and np.isfinite(v).all() and np.array_equal(q[fixed],p[fixed])
            lo,hi=edge_bounds(x,q,E);al,ah,ori=area_and_orientation_bounds(x,q,T[affected],ref_n)
            realrimlo,realrimhi=edge_bounds(x,q,RE)
            def excess(l,h,low,high):
                return max(0.,float(np.log(np.maximum(h,1e-30)/high).max())),max(0.,float(np.log(low/np.maximum(l,1e-30)).max()))
            eu,el=excess(lo,hi,elo,ehi);au,aa=excess(al,ah,alo,ahi)
            rc=max(abs(realrimlo.sum()-old_rim),abs(realrimhi.sum()-old_rim))/old_rim
            omin=float(ori.min())
            for key,value in (("edge_upper_over_log",eu),("edge_lower_over_log",el),("area_upper_over_log",au),("area_lower_over_log",aa),("rim_delta_fraction",rc)):
                worst[key]=max(worst[key],value)
            worst["orientation_lower_m2"]=min(worst["orientation_lower_m2"],omin)
            for key,fail in (("edge_segments",eu>0 or el>0),("area_segments",au>0 or aa>0),("rim_segments",rc>.005),("orientation_segments",omin<=0)):
                bad[key]+=int(fail)
            x=q;D=np.maximum(D,norm(x-p));dvmax=max(dvmax,float(norm(v[free]).max()))
            if (it+1)%substeps==0:frames.append(sample((it+1)//substeps))
        return dict(dt=dt,frames=frames,max_speed_mps=dvmax,max_displacement_mm=float(D.max()*1000),bounds=worst,failures=bad,
            all_nonregional_points_fixed=True,exact_no_input_zero=bool(np.array_equal(x,p) and not D.any() and not v.any()) if sign==0 else None),D,x
    for n in SUBSTEPS:
        for label,sgn in (("zero",0.),("positive",1.),("opposite",-1.)):
            res,disp,end=simulate(n,sgn)
            out["runs"][f"{n}_{label}"]=res;maxD=np.maximum(maxD,disp);histories[(n,label)]=end
    # No-pulse separate rerun, and deterministic repeat of one actual sign.
    again,ad,ax=simulate(SUBSTEPS[-1],0.);re,rd,rx=simulate(SUBSTEPS[-1],1.)
    fine=SUBSTEPS[-1];coarse=SUBSTEPS[0]
    out["no_pulse_held_repeat_exact"]=bool(again==out["runs"][f"{fine}_zero"] and not ad.any() and np.array_equal(ax,p))
    out["positive_same_step_repeat_exact"]=bool(re==out["runs"][f"{fine}_positive"] and np.array_equal(rx,histories[(fine,"positive")]))
    for label in ("positive","opposite"):
        c=out["runs"][f"{coarse}_{label}"];f=out["runs"][f"{fine}_{label}"]
        metrics=("rim_signed_mm","max_displacement_mm","max_speed_mps")
        out["time_resolution"][label]={key:max(abs(x[key]-y[key]) for x,y in zip(c["frames"],f["frames"],strict=True)) for key in metrics}
    out["causality"]={}
    for label,sgn in (("positive",1.),("opposite",-1.)):
        f=out["runs"][f"{fine}_{label}"];frames=f["frames"]
        out["causality"][label]=dict(before_input_exact=all(z["max_displacement_mm"]==0 and z["energy_J"]==0 for z in frames[:2]),
            signed_first_off_correct=sgn*frames[2]["rim_signed_mm"]>0,
            first_off_state_nonzero=frames[2]["max_displacement_mm"]>0,
            next_off_state_nonzero=frames[3]["max_displacement_mm"]>0,
            final_energy_lower_than_first_off=frames[-1]["energy_J"]<frames[2]["energy_J"],
            output_dt_agreement=out["time_resolution"][label]["max_displacement_mm"]<=max(.001,.05*f["max_displacement_mm"]))
    out["contact"]=contact_certificate(e,p,T,affected,maxD)
    out["all_material_checks_pass"]=not any(sum(x["failures"].values()) for x in out["runs"].values())
    out["sample_exterior_warning"]=bool(inside_old or signs["negative"] or signs["missing"] or signs["ambiguous"])
    # Outcome remains HOLD for the actual garment; bounded mathematical
    # fixture certificate depends on all gates, including known side ambiguity.
    out["fixture_all_gates_pass"]=bool(out["contact"]["all_time_bound_pass"] and out["all_material_checks_pass"] and not out["sample_exterior_warning"] and out["positive_same_step_repeat_exact"] and out["no_pulse_held_repeat_exact"] and all(all(c.values()) for c in out["causality"].values()))
    out["seconds"]=time.monotonic()-start
    print(json.dumps(out,allow_nan=False),flush=True)
if __name__=="__main__":main()
