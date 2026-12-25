"""Finite local thigh overlap audit: exact cross sections + numerical Y integral.

One unchanged actual 17cm quiet-stance world pose. No deformation, resize,
penetration repair, shape/foot/root edits, pressure or tissue model.
Sections must close by original topology; incomplete/ambiguous contours
are refused rather than welded or filled. Numerical volume is a geometric
overlap estimate, not tissue compression or a clinical contact area.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import SOURCE_WEIGHTS
from lib.gnm_io import load_gnm_asset
from lib.retarget_math_prototype import RetargetError
from diagnose_registered_reach_height import source_configuration,setup_registered_route
from diagnose_lateral_transfer_probe import assemble,fit_all
from diagnose_station_width_probe import registered_width_geometry,build_skin
from diagnose_quiet_stance_width import shift_quiet_pair
from arm_source_contact import strict_skin_pairs,face_categories

SIDES=("left","right")


class SectionError(ValueError):pass


def cross2(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]


def section_loops(mesh,tri,y):
    """Plane Y=y, topology-edge keyed contours; no coordinate welding."""
    v=np.asarray(mesh,float);f=np.asarray(tri,dtype=np.int64)
    if not np.isfinite(y) or v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3:
        raise SectionError("invalid section geometry")
    heights=v[f,1];active=np.flatnonzero((heights.min(1)<y)&(heights.max(1)>y))
    if not len(active):raise SectionError("empty section")
    active_f=f[active];h=heights[active]-y
    if np.any(h==0.):raise SectionError("plane on vertex")
    graph={};pts={}
    for face,hh in zip(active_f,h,strict=True):
        ends=[]
        for i,j in ((0,1),(1,2),(2,0)):
            if (hh[i]<0.)==(hh[j]<0.):continue
            e=tuple(sorted((int(face[i]),int(face[j]))));ends.append(e)
            if e not in pts:
                a,b=v[list(e)];u=(y-a[1])/(b[1]-a[1]);pts[e]=a[[0,2]]+u*(b-a)[[0,2]]
        if len(ends)!=2 or ends[0]==ends[1]:raise SectionError("non-generic section face")
        a,b=ends;graph.setdefault(a,[]).append(b);graph.setdefault(b,[]).append(a)
    if any(len(p)!=2 or p[0]==p[1] for p in graph.values()):
        raise SectionError("open or nonmanifold section topology")
    unseen=set(graph);loops=[]
    while unseen:
        start=min(unseen);cur=start;prev=None;loop=[]
        for _ in range(len(graph)+1):
            if cur==start and loop:break
            if cur not in unseen:raise SectionError("section reused node")
            unseen.remove(cur);loop.append(pts[cur])
            a,b=graph[cur];nxt=a if a!=prev else b;prev,cur=cur,nxt
        else:raise SectionError("section cycle not closed")
        p=np.asarray(loop)
        if len(p)<3 or not np.isfinite(p).all():raise SectionError("invalid closed contour")
        if np.any(np.linalg.norm(np.roll(p,-1,axis=0)-p,axis=1)==0):
            raise SectionError("zero section edge")
        loops.append(p)
    return loops


def polygon_edges(p):
    v=np.asarray(p,float)
    if v.ndim!=2 or v.shape[1]!=2 or len(v)<3 or not np.isfinite(v).all():raise SectionError("invalid polygon")
    return v,np.roll(v,-1,axis=0)


def edge_crossings(a,b,other=False):
    """Vectorized nonparallel segment intersections. Endpoint heights
    are already breakpoints. Strict self crossing/collinar ambiguity
    are refused by the per-section validator as applicable."""
    p,q=polygon_edges(a);r,s=polygon_edges(b)
    d=q-p;e=s-r;v=r[None,:,:]-p[:,None,:]
    den=cross2(d[:,None,:],e[None,:,:]);ok=np.abs(den)>1e-20
    t=np.divide(cross2(v,e[None,:,:]),den,out=np.zeros_like(den),where=ok)
    u=np.divide(cross2(v,d[:,None,:]),den,out=np.zeros_like(den),where=ok)
    hit=ok&(t>0.)&(t<1.)&(u>0.)&(u<1.)
    i,j=np.nonzero(hit)
    if not other and np.any((i!=j)&(abs(i-j)!=1)&(abs(i-j)!=len(p)-1)):raise SectionError("self-intersecting section contour")
    return (p[i]+t[i,j,None]*d[i])[:,1] if len(i) else np.empty(0)


def one_loop(mesh,tri,y):
    ss=section_loops(mesh,tri,y)
    if len(ss)!=1:raise SectionError("expected one separately closed contour")
    p=ss[0];edge_crossings(p,p)
    return p


def area(p):
    u,v=polygon_edges(p)
    return abs(float(np.sum(cross2(u,v)))*.5)


def active_lines(p,z):
    """Odd-even X interval endpoints and their affine line values."""
    a,b=polygon_edges(p);active=((a[:,1]<z)&(b[:,1]>z))|((a[:,1]>z)&(b[:,1]<z))
    a,b=a[active],b[active];m=(b[:,0]-a[:,0])/(b[:,1]-a[:,1]);x=a[:,0]+m*(z-a[:,1])
    i=np.argsort(x,kind="stable")
    if len(i)%2:raise SectionError("odd line-section parity")
    return x[i],m[i],a[i,1],a[i,0]


def overlap_section(left,right):
    """Exact area of intersection of the polygon interiors in one Y plane.

    All Z vertex levels and proper cross-boundary intersections split
    the plane into slabs. Between consecutive cuts, X intersections
    are affine and their order is fixed. Midpoint width integral
    is exact on each slab. Y integration remains numerical.
    """
    L,R=np.asarray(left,float),np.asarray(right,float)
    cut=np.unique(np.r_[L[:,1],R[:,1],edge_crossings(L,R,True)])
    total=projection=wid=clear=0.;witness=None
    for z0,z1 in zip(cut[:-1],cut[1:],strict=True):
        if z1-z0<=1e-15:continue
        z=(z0+z1)*.5;a,am,az,ax=active_lines(L,z);b,bm,bz,bx=active_lines(R,z)
        if not len(a) or not len(b):continue
        la=a+am*(z0-z);lb=a+am*(z1-z);ra=b+bm*(z0-z);rb=b+bm*(z1-z)
        # Stronger ordered inequality (all left material X >= all right
        # material X at fixed Y/Z), not unrestricted signed distance.
        clear=max(clear,float(ra[-1]-la[0]),float(rb[-1]-lb[0]))
        slab=0.
        for i in range(0,len(a),2):
            for j in range(0,len(b),2):
                lo=max(a[i],b[j]);hi=min(a[i+1],b[j+1]);width=hi-lo
                if width<=0.:continue
                slab+=width
                # Order is fixed inside the slab, so endpoint overlap
                # limits follow the same active lines.
                llo0=la[i] if a[i]>=b[j] else ra[j]
                llo1=lb[i] if a[i]>=b[j] else rb[j]
                hi0=min(la[i+1],ra[j+1]);hi1=min(lb[i+1],rb[j+1])
                wid=max(wid,float(hi0-llo0),float(hi1-llo1))
                if witness is None or width>witness[0]:witness=(float(width),float((lo+hi)*.5),float(z))
        total+=slab*(z1-z0)
        if slab>0.:projection+=z1-z0
    if not np.isfinite([total,projection,wid,clear]).all() or min(total,projection,wid,clear)<0:
        raise SectionError("invalid overlap integration")
    if total>min(area(L),area(R))+1e-12:raise SectionError("overlap exceeds contour area")
    return dict(area_m2=float(total),overlap_Z_span_measure_m=float(projection),max_overlap_X_width_m=float(wid),
        ordered_X_separation_required_m=float(clear),witness=witness)


def point_inside(p,poly):
    """Parity in a separately closed, simple section; boundary uncertain."""
    q=np.asarray(p,float);a,b=polygon_edges(poly);d=b-a
    r=np.clip(np.sum((q-a)*d,axis=1)/np.sum(d*d,axis=1),0.,1.)
    dist=float(np.linalg.norm(q-a-r[:,None]*d,axis=1).min())
    if dist<=1e-10:return None
    z=q[1];ok=(a[:,1]>z)!=(b[:,1]>z)
    hits=a[ok,0]+(z-a[ok,1])*(b[ok,0]-a[ok,0])/(b[ok,1]-a[ok,1])
    return bool(np.sum(hits>q[0])%2)


def closest_triangle_distance(p,xyz):
    """Exact closest point to the finite triangle union (interior/edges).
    Return unsigned Euclidean distance, not a collision approximation.
    """
    q=np.asarray(p,float);v=np.asarray(xyz,float)
    if q.shape!=(3,) or v.ndim!=3 or v.shape[1:]!=(3,3) or not len(v) or not np.isfinite(q).all() or not np.isfinite(v).all():
        raise SectionError("invalid closest point inputs")
    a,b,c=v[:,0],v[:,1],v[:,2];u=b-a;w=c-a;n=np.cross(u,w)
    n2=np.sum(n*n,axis=1);off=q-a
    signed=np.sum(off*n,axis=1)
    dot=lambda x,y:np.sum(x*y,axis=1)
    # Orthogonal projection barycentric coordinates from dot products.
    U=dot(u,u);V=dot(u,w);W=dot(w,w);D=U*W-V*V
    e=dot(off,u);f=dot(off,w)
    x=np.divide(W*e-V*f,D,out=np.zeros_like(D),where=D>0.)
    y=np.divide(U*f-V*e,D,out=np.zeros_like(D),where=D>0.)
    inside=(D>0.)&(n2>0.)&(x>=0.)&(y>=0.)&(x+y<=1.)
    plane=np.divide(signed*signed,n2,out=np.full_like(n2,np.inf),where=n2>0.)
    value=float(plane[inside].min()) if np.any(inside) else math.inf
    for a,b in ((a,b),(b,c),(c,a)):
        d=b-a;den=dot(d,d);z=q-a;t=np.clip(np.divide(dot(z,d),den,out=np.zeros_like(den),where=den>0.),0.,1.)
        value=min(value,float(np.sum((z-t[:,None]*d)**2,axis=1).min()))
    return math.sqrt(value)


def fixed_section_summary(mesh,tri_by_side,low,high,n,witnesses=None):
    stats=[];bad=[];best=None;dy=(high-low)/n
    for i in range(n):
        y=low+(i+.5)*dy
        try:
            L,R=[one_loop(mesh,tri_by_side[s],y) for s in SIDES]
            a=overlap_section(L,R)
        except SectionError as exc:
            bad.append({"index":i,"reason":str(exc)});continue
        stats.append((y,a,area(L),area(R)))
        if a["witness"] is not None:
            w,x,z=a["witness"]
            if witnesses is not None:witnesses.append((w,x,y,z))
            if best is None or w>best[0]:best=(w,x,y,z)
    if not stats:return {"samples":n,"invalid":bad,"valid":0},None
    valid=len(stats);positive=sum(a["area_m2"]>0. for _,a,_,_ in stats)
    # Do not claim an integral over missing sections.
    row={"samples":n,"valid":valid,"invalid":bad,"positive_overlap_samples":positive,"dy_m":dy,
        "sampled_max_cross_section_intersection_area_m2":max(a["area_m2"] for _,a,_,_ in stats),
        "sampled_max_overlap_X_width_m":max(a["max_overlap_X_width_m"] for _,a,_,_ in stats),
        "sampled_max_ordered_X_separation_required_m":max(a["ordered_X_separation_required_m"] for _,a,_,_ in stats),
        "midpoint_numerical_volume_intersection_m3":sum(a["area_m2"]*dy for _,a,_,_ in stats) if valid==n else None,
        "midpoint_numerical_overlap_YZ_projection_m2":sum(a["overlap_Z_span_measure_m"]*dy for _,a,_,_ in stats) if valid==n else None,
        "left_right_section_volume_over_band_m3":{s:sum(q[2+j]*dy for q in stats) if valid==n else None for j,s in enumerate(SIDES)},
        "positive_center_Y_range_m":[min(y for y,a,_,_ in stats if a["area_m2"]>0.),max(y for y,a,_,_ in stats if a["area_m2"]>0.)] if positive else None}
    return row,best


def boundary_free_prefix(mesh,tri_by_side,low,high):
    """First Y intersecting an original categorical boundary edge.
    Not a cap/weld or a claim of simple topology everywhere: all
    integration slices in the resulting prefix still must close.
    """
    caps={};end=high
    for s in SIDES:
        f=tri_by_side[s];e=np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1)
        edge,count=np.unique(e,axis=0,return_counts=True);q=edge[count!=2]
        lo=mesh[q,1].min(1);hi=mesh[q,1].max(1)
        hit=(hi>low)&(lo<high)&(hi>lo)
        first=max(low,float(lo[hit].min())) if hit.any() else high
        end=min(end,first)
        caps[s]={"non_two_incident_edges_crossing_observed_Y_band":int(hit.sum()),
                 "first_boundary_crossing_Y_m":first if hit.any() else None}
    return end,caps


def disjoint_witness_balls(mesh,tri_by_side,low,high,witnesses):
    """Finite positive set-theoretic lower bound in the closed subband.

    One precomputed overlap midpoint from each of the 64 sections.
    Radius is actual minimum distance to either surface or either cap,
    minus a numerical 1nm allowance. Keep only disjoint balls.
    """
    xyz={s:mesh[tri_by_side[s]] for s in SIDES};cand=[]
    for _,x,y,z in witnesses:
        p=np.array([x,y,z])
        if not all(point_inside(p[[0,2]],one_loop(mesh,tri_by_side[s],y)) is True for s in SIDES):continue
        d=[closest_triangle_distance(p,xyz[s]) for s in SIDES]
        r=min(*d,y-low,high-y)-1e-9
        if r>0.:cand.append((r,p))
    chosen=[]
    for r,p in sorted(cand,key=lambda k:-k[0]):
        if all(float(np.linalg.norm(p-q))>=r+s+1e-9 for s,q in chosen):chosen.append((r,p))
    return {"candidate_inside_balls":len(cand),"pairwise_disjoint_balls":len(chosen),
        "radius_min_max_m":[min(r for r,p in chosen),max(r for r,p in chosen)] if chosen else None,
        "sum_disjoint_inscribed_volume_m3":sum(4.*math.pi*r**3/3. for r,p in chosen),
        "conditional_on_closed_local_surface_between_caps":True}


def diagnose(clip,asset,model):
    new,raw,shape=source_configuration(clip,asset,model);d=setup_registered_route(asset,new)
    if shape["single_coefficient"]!=-0.025362037122249603:raise RetargetError("registered identity changed")
    root,g0,s0,_,_=assemble(d);root=root[:1].copy();g0={s:g0[s][:1].copy() for s in SIDES};s0={s:s0[s][:1].copy() for s in SIDES}
    geom,*_=registered_width_geometry(d,new,raw,g0,s0);goal,site,delta,W=shift_quiet_pair(geom,g0,s0)
    if not np.array_equal(root[0],[0.,.8823470768407092,0.]) or delta!=-.08606208205223083 or W!=.20097350150346757:
        raise RetargetError("fixed quiet stance changed")
    seq,info=fit_all(d,root,goal)
    if not all(seq[s][0] is not None for s in SIDES):raise RetargetError("fixed ROM changed")
    mesh=build_skin(d,new,root,seq,0).astype(float)
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)];labels=np.asarray(face_categories(new,tri))
    pairs=strict_skin_pairs(mesh,tri);cross=[(i,j) for i,j in pairs if {labels[i],labels[j]}=={"left_leg","right_leg"}]
    if len(pairs)!=279 or len(cross)!=38:raise RetargetError("prior exact crossing count does not reproduce")
    tri_by_side={s:tri[labels==s+"_leg"] for s in SIDES}
    # Only the finite Y band enclosing all source faces in observed
    # strict cross-leg pairs; no claim about unobserved containment.
    vertex=np.unique(tri[np.array(cross).reshape(-1)])
    low,high=float(mesh[vertex,1].min()),float(mesh[vertex,1].max())
    if high<=low:raise RetargetError("no finite crossing band")
    out={"accepted":False,"no_pose_or_shape_changes":True,"root_XYZ_m":root[0].tolist(),"neutral_foot_width_m":W,
        "fixed_rated_ROM":info,"strict_cross_leg_pairs":len(cross),"all_skin_strict_pairs":len(pairs),
        "strict_cross_pair_vertex_band_Y_m":[low,high],"not_all_body_volume_or_force_measurement":True,"refinement":[]}
    best=None
    for n in (32,64,128,256):
        a,b=fixed_section_summary(mesh,tri_by_side,low,high,n);out["refinement"].append(a)
        if b is not None:best=b
    end,bounds=boundary_free_prefix(mesh,tri_by_side,low,high)
    out["boundary_free_subband"]={"Y_bounds_m":[low,end],"boundary_diagnosis":bounds,"refinement":[]}
    if end>low:
        witnesses=[]
        for n in (32,64,128,256):
            a,b=fixed_section_summary(mesh,tri_by_side,low,end,n,witnesses if n==64 else None)
            out["boundary_free_subband"]["refinement"].append(a)
        if all(r["valid"]==r["samples"] for r in out["boundary_free_subband"]["refinement"]):
            out["boundary_free_subband"]["disjoint_ball_witness"] = disjoint_witness_balls(mesh,tri_by_side,low,end,witnesses)
    # Signed 3D closest values on only the actual final cross-leg
    # triangle material vertices; inside/outside by closed opposite
    # plane at the corresponding Y. No extrapolation across open loops.
    ids={s:set() for s in SIDES}
    for i,j in cross:
        for f in (i,j):ids[str(labels[f]).removesuffix("_leg")].update(map(int,tri[f]))
    out["sampled_vertex_signed_closest_distance_m"]={}
    for s,t in (("left","right"),("right","left")):
        values=[];unknown=0;unsigned=[]
        for i in sorted(ids[s]):
            q=mesh[i];dist=closest_triangle_distance(q,mesh[tri_by_side[t]]);unsigned.append(dist)
            try:
                p=one_loop(mesh,tri_by_side[t],q[1]);inside=point_inside(q[[0,2]],p)
                if inside is None:unknown+=1;continue
            except SectionError:unknown+=1;continue
            values.append(-dist if inside else dist)
        out["sampled_vertex_signed_closest_distance_m"][s]={"sample_count":len(ids[s]),"unknown":unknown,
            "inside_count":sum(x<0. for x in values),"all_unsigned_min_max_m":[min(unsigned),max(unsigned)],"min_signed_m":min(values) if values else None,
            "max_signed_m":max(values) if values else None,"most_negative_NOT_global_penetration_depth":True}
    # A local interior-ball witness, conservative relative to closed
    # sections and the triangle-union/caps. This establishes actual
    # finite positive overlap independently of numerical Y quadrature
    # if the selected interior and both closed contours are available.
    if best:
        _,x,y,z=best;q=np.array([x,y,z]);within=[];dist=[]
        for s in SIDES:
            p=one_loop(mesh,tri_by_side[s],y);within.append(point_inside(q[[0,2]],p))
            dist.append(closest_triangle_distance(q,mesh[tri_by_side[s]]))
        r=max(0.,min(*dist,y-low,high-y)-1e-9) if all(within) else 0.
        out["local_interior_ball_witness"]={"both_inside_closed_contours":all(within),
            "unsigned_surface_distances_m":dist,"radius_minus_roundoff_m":r,"inscribed_volume_m3":4.*math.pi*r**3/3.,
            "conditional_on_local_section_interior_no_missing_boundary":True}
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file_for_rest_geometry_only",type=Path);p.add_argument("verified_gnm_pack",type=Path)
    p.add_argument("official_weights",type=Path);a=p.parse_args();size=HOLD_REFERENCES["004"][0]
    if a.reference_file_for_rest_geometry_only.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file_for_rest_geometry_only.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    with a.official_weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("official weights hash mismatch")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(a.official_weights))
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack),model),indent=2,allow_nan=False))
if __name__=="__main__":main()
