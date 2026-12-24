"""Two-free-vertex fixed-boundary necessity, actual chiton frame 2.

Take the unique minimum-cardinality boundary release from the one-vertex
proof (308) together with original 307. Hold all remaining old fixed-reference
vertices in place. Check every fixed edge of the union star before any other
local analysis. No new cloth response, geometry proposal or runtime change.
"""
from pathlib import Path
import argparse,itertools,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
import diagnose_chiton_local_finite_necessary as L
I=L.I;m=L.m;q=L.q;d=L.d;c=L.c
EPS=L.EPS;BODY=L.BODY
FREE=np.array([307,308],np.int32)
def patch_edges(T,free):
    moving=np.isin(T,free).any(1)
    ids=np.flatnonzero(moving);faces=T[moving]
    edge=L.edges(faces)
    fixed=edge[~np.isin(edge,free).any(1)]
    boundary=np.unique(fixed)
    assert not np.isin(fixed,free).any()
    assert len(ids)>0 and len(fixed)>0
    return ids,faces,fixed,boundary,edge

def release_sets(items):
    bad=[set(x["edge"]) for x in items if x["below"]>0]
    if not bad:return [],[]
    nodes=sorted(set.union(*bad));minimal=[]
    for k in range(1,len(nodes)+1):
        for C in itertools.combinations(nodes,k):
            if all(set(C)&e for e in bad) and not any(set(z)<=set(C) for z in minimal):
                minimal.append(list(C))
    size=min(map(len,minimal));return [x for x in minimal if len(x)==size],minimal


def orient_boxes(X,faces,free,boxes,area_budget):
    # Tighten conservative axis boxes by every one-free-vertex face
    # orientation halfspace. For the two-free faces use a bilinear
    # area-vector variation bound. These are necessary relaxations.
    boxes={k:(a.copy(),b.copy()) for k,(a,b) in boxes.items()}
    normals=L.normals(X,faces);unit=normals/np.linalg.norm(normals,axis=1)[:,None]
    planes={int(v):[] for v in free}
    for local,tri in enumerate(faces):
        which=tri[np.isin(tri,free)]
        if len(which)!=1:continue
        v=int(which[0])
        def value(pos):
            p=X[tri].copy();p[np.flatnonzero(tri==v)[0]]=pos
            return float(unit[local]@np.cross(p[1]-p[0],p[2]-p[0]))
        offset=value(np.zeros(3));coeff=np.array([value(e)-offset for e in np.eye(3)])
        planes[v].append((coeff,offset))
    # Conservative floating margins: area-vector halfspace relaxes
    # strict orientation to >=0, then expands by 1e-12 square metres.
    for v,pl in planes.items():
        lo,hi=boxes[v]
        for _ in range(12):
            oldlo,oldhi=lo.copy(),hi.copy()
            for a,b in pl:
                for k in range(3):
                    if abs(a[k])<1e-12:continue
                    others=np.arange(3)!=k
                    best_other=float(np.maximum(a[others]*lo[others],a[others]*hi[others]).sum())
                    cut=(-1e-12-b-best_other)/a[k]
                    if a[k]>0:lo[k]=max(lo[k],cut-1e-10)
                    else:hi[k]=min(hi[k],cut+1e-10)
            if np.array_equal(lo,oldlo) and np.array_equal(hi,oldhi):break
        assert np.all(lo<=hi) and ((X[v]>=lo)&(X[v]<=hi)).all()
    # For actual faces, evaluate only the box-center area-vector and an
    # outer variation radius. No candidate cloth position is generated.
    orientation_upper=[];area_lower=[];area_upper=[]
    for i,tri in enumerate(faces):
        p=X[tri].copy();is_free=np.isin(tri,free)
        radii=[]
        for k,v in enumerate(tri):
            if is_free[k]:
                a,b=boxes[int(v)];p[k]=.5*(a+b);radii.append(float(np.linalg.norm(.5*(b-a))))
        n=np.cross(p[1]-p[0],p[2]-p[0])
        if len(radii)==1:
            e=p[~is_free];variation=float(np.linalg.norm(e[1]-e[0]))*radii[0]
        else:
            # Triangle with two movable points, one fixed pivot. A cyclic
            # rotation preserves normal sign. Bound dN as
            # dx cross (y-p) + (x-p) cross dy + dx cross dy.
            x,y=p[is_free];pivot=p[~is_free][0];r,s=radii
            variation=r*np.linalg.norm(y-pivot)+s*np.linalg.norm(x-pivot)+r*s
        orientation_upper.append(float(unit[i]@n+variation+1e-12))
        a=float(np.linalg.norm(n));area_lower.append(max(0.,a-variation-1e-12));area_upper.append(a+variation+1e-12)
    area_lower=np.array(area_lower);area_upper=np.array(area_upper)
    orientation_possible=bool(min(orientation_upper)>=0)
    area_possible=bool(L.fits_interval(area_lower,area_upper,area_budget).all() and L.p95_possible(area_lower,area_upper,area_budget))
    assert orientation_possible and area_possible # old reference point is inside and meets those gates
    return boxes,dict(one_free_orientation_halfspaces=sum(map(len,planes.values())),
        two_free_bilinear_orientation_bounds=int((np.isin(faces,free).sum(1)==2).sum()),
        all_orientation_upper_bounds_nonnegative=orientation_possible,
        all_area_necessary_intervals_overlap=area_possible,
        orientation_box_widths_mm={str(v):((hi-lo)*1000).tolist() for v,(lo,hi) in boxes.items()})
def bounds(X,R,T,free):
    # Global existing max+p95 neutral edge and double-area log criteria,
    # unchanged. These give necessary intervals, not real cloth elasticity.
    X=np.asarray(X,float);R=np.asarray(R,float)
    E=L.edges(T);aff=np.isin(E,free).any(1);af=np.isin(T,free).any(1)
    leng=lambda V:np.linalg.norm(V[E[:,1]]-V[E[:,0]],axis=1)
    area=lambda V:np.linalg.norm(L.normals(V,T),axis=1)
    U=L.allowance(leng(X),leng(R),aff);V=L.allowance(area(X),area(R),af)
    pairs=E[aff];faces=T[af];boxes={}
    for v in free:
        mask=(pairs==v).any(1)&(~np.isin(pairs,free).all(1))
        neighbors=np.array([b if a==v else a for a,b in pairs[mask]],np.int32)
        upper=U["hi"][mask];lower=U["lo"][mask]
        assert len(neighbors)>0
        lo=np.max(X[neighbors]-upper[:,None],axis=0);hi=np.min(X[neighbors]+upper[:,None],axis=0)
        boxes[int(v)]=(lo,hi)
        assert ((X[v]>=lo)&(X[v]<=hi)).all()
    before_orient={str(v):((hi-lo)*1000).tolist() for v,(lo,hi) in boxes.items()}
    boxes,orientation_info=orient_boxes(X,faces,free,boxes,V)
    all_free=np.isin(pairs,free).all(1);assert int(all_free.sum())==1
    v,w=map(int,pairs[all_free][0]);a,b=boxes[v];p,z=boxes[w]
    low=float(np.linalg.norm(np.maximum(0,np.maximum(a-z,p-b))))
    high=float(np.linalg.norm(np.maximum(abs(a-z),abs(b-p))))
    needlo=float(U["lo"][all_free][0]);needhi=float(U["hi"][all_free][0])
    edge_possible=bool(low<=needhi and high>=needlo)
    N=L.normals(X,faces);dot=np.einsum("ij,ij->i",N,N)
    old_area=np.linalg.norm(N,axis=1);old_edge=leng(X)[aff]
    return dict(phase="fixed_material_and_orientation_necessary",
         affected_material_edges=int(aff.sum()),affected_faces=int(af.sum()),faces_with_two_free=int((np.isin(faces,free).sum(1)==2).sum()),
         global_edge_max_log_limit=U["limit"],global_edge_p95_log_limit=U["p95"],incidence_needed_below_global_p95=U["need"],
         global_double_area_max_log_limit=V["limit"],global_double_area_p95_log_limit=V["p95"],face_count_needed_below_global_p95=V["need"],
         old_center_pair_inside_max_material_and_positive_orientation=bool((old_edge>=U["lo"]).all() and (old_edge<=U["hi"]).all() and (old_area>=V["lo"]).all() and (old_area<=V["hi"]).all() and (dot>0).all()),
         free_vertex_axis_box_widths_mm=before_orient,**orientation_info,
         shared_edge=list(map(int,pairs[all_free][0])),shared_edge_required_length_interval_mm=[needlo*1000,needhi*1000],
         shared_edge_box_distance_interval_mm=[low*1000,high*1000],shared_edge_necessary_intervals_overlap=edge_possible,
         orientation_reference_old_normal=True,material_bounds_global_not_fabric_physics=True),boxes

def oracles():
    # Two adjacent triangles share the sole free-free edge; fixed-only
    # triangle edges remain part of the union patch when either free
    # point moves. Include two triangles with one free vertex to exercise
    # all boundary extraction paths.
    T=np.array([[0,1,2],[1,0,3],[0,2,4],[1,5,2]],np.int32)
    free=np.array([0,1]);ids,faces,F,B,E=patch_edges(T,free)
    assert ids.tolist()==[0,1,2,3] and F.tolist()==[[2,4],[2,5]]
    X=np.array([[0,.025,.025],[.1,.025,.025],[.05,.05,.025],[.05,-.05,.025],[-.02,.05,.025],[.12,.05,.025]])
    body=np.array([[[-.2,-.2,0],[.4,-.2,0],[-.2,.4,0]]])
    positive=L.boundary_checks(X,F,body,BODY);assert not any(x["below"] for x in positive)
    X[2,2]=-.02
    negative=L.boundary_checks(X,F,body,BODY)
    assert all(x["strict_crossings"]==1 for x in negative)
    shortest,all_min=release_sets(negative)
    assert shortest==[[2]] and all_min==[[2],[4,5]]
    # Verify the exact old material/orientation point of the same topology fits all interval bounds.
    X[2,2]=.025
    info,boxes=bounds(X,X,T,free)
    assert info["one_free_orientation_halfspaces"]==2 and info["all_area_necessary_intervals_overlap"]
    print(json.dumps(dict(phase="two_vertex_boundary_oracles",closed_fixed_edges=F.tolist(),positive_all_fixed_edges_clear=True,
        negative_strict_crossing_edges=len(negative),minimum_release=shortest,all_minimal_release=all_min)),flush=True)


def intersection_witnesses(A,B):
    # Independent closed-surface line/plane and barycentric least-squares
    # reconstruction, with the same strict margin as the body pair oracle.
    A=np.asarray(A,float);B=np.asarray(B,float)
    def one(a,b,T):
        e=T[1:]-T[0];n=np.cross(e[0],e[1]);den=float(n@(b-a))
        if abs(den)<=1e-12:return None
        t=float(n@(T[0]-a)/den)
        if not 1e-6<t<1-1e-6:return None
        p=a+t*(b-a);uv=np.linalg.lstsq(e.T,p-T[0],rcond=None)[0]
        beta=np.array([1-uv.sum(),*uv],float)
        if beta.min()<=1e-6:return None
        err=float(np.linalg.norm(beta@T-p))
        assert err<1e-10
        return t,beta,err
    out=[]
    for edge in range(3):
        other=(edge+1)%3
        hit=one(A[edge],A[other],B)
        if hit:
            t,_,err=hit;beta=np.zeros(3);beta[edge]=1-t;beta[other]=t
            out.append((beta,err,"cloth_edge"))
        hit=one(B[edge],B[other],A)
        if hit:
            _,beta,err=hit;out.append((beta,err,"body_edge"))
    return out

def clip_poly(poly,n,rhs):
    # Closed conservative halfspace n dot movement_magnitudes >= rhs.
    # Inflate by tiny floating arithmetic margin, never exclude a
    # physically feasible point on the boundary of this relaxation.
    rhs=float(rhs)-1e-12;n=np.asarray(n,float)
    if not len(poly):return poly
    out=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        av=float(n@a-rhs);bv=float(n@b-rhs);pa=av>=0;pb=bv>=0
        if pa:out.append(a)
        if pa!=pb:
            s=float(np.clip(av/(av-bv),0,1));out.append(a+s*(b-a))
    return np.asarray(out,float).reshape(-1,2)
def lower_magnitudes(U,w,rhs,shared_limit):
    u,v=U
    poly=np.array([[0.,0.],[u,0.],[u,v],[0.,v]],float)
    for wi,r in zip(w,rhs):
        poly=clip_poly(poly,wi,r)
        if not len(poly):break
    if len(poly):
        poly=clip_poly(poly,np.array([1.,-1.]),-shared_limit)
        poly=clip_poly(poly,np.array([-1.,1.]),-shared_limit)
    if not len(poly):return dict(nonempty=False)
    # On each linear boundary edge, max(u,v) has a minimum at an endpoint
    # or where u=v. No 3D point positions or displacement directions
    # are found or suggested.
    points=list(poly)
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        fa=float(a[0]-a[1]);fb=float(b[0]-b[1])
        if fa*fb<0:points.append(a+(fa/(fa-fb))*(b-a))
    points=np.asarray(points,float);vmax=points.max(1)
    return dict(nonempty=True,at_least_max_displacement_mm=float(vmax.min()*1000),
                individual_lower_mm=(poly.min(0)*1000).tolist(),
                magnitude_polygon_vertex_count=len(poly))

def magnitude_oracles():
    # A barycentric witness with only .25 weight on a movable vertex
    # requires nearly 32 mm of movement for an 8 mm gap. A 20 mm upper
    # bound cannot suffice, a 40 mm bound is not excluded. This is a
    # necessary scalar bound, not a physical solution.
    rhs=np.array([BODY-EPS])
    w=np.array([[.25,0.]])
    ok=lower_magnitudes(np.array([.04,.04]),w,rhs,.1)
    bad=lower_magnitudes(np.array([.02,.04]),w,rhs,.1)
    both=lower_magnitudes(np.array([.04,.04]),np.array([[.2,.3]]),rhs,.1)
    assert ok["nonempty"] and abs(ok["at_least_max_displacement_mm"]-31.96)<1e-6
    assert not bad["nonempty"] and both["nonempty"] and abs(both["at_least_max_displacement_mm"]-15.98)<1e-6
    print(json.dumps(dict(phase="finite_intersection_barycentric_oracles",one_vertex_required_mm=ok["at_least_max_displacement_mm"],
        insufficient_20mm_bound_empty=True,two_vertex_max_required_mm=both["at_least_max_displacement_mm"])),flush=True)

def finite_witness_bounds(X,R,T,body,free,old,info,orientation_boxes):
    face_mask=np.isin(T,free).any(1);crosses=sorted((i,j) for i,j in old[2] if face_mask[i])
    records=[];W=[];b=[]
    for i,j in crosses:
        hits=intersection_witnesses(X[T[i]],body[j])
        assert hits,("Unreproduced strict finite crossing pair",i,j)
        for beta,residual,kind in hits:
            weights=np.array([beta[np.flatnonzero(T[i]==v)[0]] if v in T[i] else 0. for v in free])
            assert weights.sum()>0
            # Same-material point follows barycentric correspondence; its
            # distance to the fixed original intersection point on body
            # must be >= clearance. Subtract exact witness reconstruction
            # error conservatively from the existing numerical margin.
            needed=BODY-EPS-residual-1e-10
            W.append(weights);b.append(needed)
            records.append(dict(cloth_face=int(i),body_face=int(j),kind=kind,free_weights=weights.tolist(),
                free_weight_sum=float(weights.sum()),reconstruction_error_mm=residual*1000,
                required_max_vertex_motion_mm=float(needed/weights.sum()*1000)))
    assert len(W)>0;W=np.asarray(W,float);b=np.asarray(b,float)
    # Displacement magnitudes are bounded above by intersection of old
    # material edge upper balls about actual fixed neighbors, and by the
    # boxes enclosing those balls. Upper bounds deliberately relax all
    # direction, area and orientation restrictions: no false exclusion.
    E=L.edges(T);M=np.isin(E,free).any(1);pairs=E[M]
    rest=np.linalg.norm(R[pairs[:,1]].astype(float)-R[pairs[:,0]].astype(float),axis=1)
    oldlen=np.linalg.norm(X[pairs[:,1]].astype(float)-X[pairs[:,0]].astype(float),axis=1)
    U_edge=rest*math.exp(info["global_edge_max_log_limit"]);U=[]
    for v in free:
        mask=(pairs==v).any(1)&(~np.isin(pairs,free).all(1))
        neigh=np.array([j if i==v else i for i,j in pairs[mask]])
        r=U_edge[mask];lo,hi=orientation_boxes[int(v)]
        box_upper=float(np.linalg.norm(np.maximum(abs(lo-X[v]),abs(hi-X[v]))))
        ball_upper=float(np.min(r+oldlen[mask]))
        U.append(min(box_upper,ball_upper))
    U=np.array(U,float)
    both=np.isin(pairs,free).all(1);assert both.sum()==1
    shared_limit=float((U_edge[both]+oldlen[both])[0])
    scalar=lower_magnitudes(U,W,b,shared_limit)
    single={str(f):max([0.]+[float(req/w[k]*1000) for w,req in zip(W,b) if w[k]>0 and w[1-k]==0]) for k,f in enumerate(free)}
    hardest=max(records,key=lambda x:x["required_max_vertex_motion_mm"])
    print(json.dumps(dict(phase="finite_body_crossing_magnitude_necessity",
          crossed_pairs_in_local_patch=len(crosses),exact_intersection_witnesses=len(records),
          strongest_single_free_lower_mm=single,worst_intersection=hardest,
          global_max_displacement_lower_mm=float(max(b/W.sum(1))*1000),
          relaxed_material_upper_displacement_mm=(U*1000).tolist(),relaxed_shared_magnitude_difference_upper_mm=shared_limit*1000,
          magnitude_only_intersection=scalar,
          note="Magnitude-only outer relaxation; no directions, true non-crossing mesh, physically admissible material, or positive orientation of a new point is proved")),flush=True)
    return scalar

def actual():
    asset=d.load_gnm_asset();assert asset["joint_morphs"]
    scene=m.make_scene("athletic",asset,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    # Re-read the verified OLD fixed-reference lower garment only, not the
    # rejected fixed-slot candidate, no new projection/consumer.
    A=I.run_case(asset,scene,False,True)
    X=A["final"];R=A["material"];T=A["indices"];body=A["body"][asset["parts"]["skin"].reshape(-1,3)]
    assert q.hash_value(R)=="320886b44f1bc62507e8bb21da10e9e1319a26a85e3b90d56ffbe1faf6a1fda9"
    ids,faces,F,B,E=patch_edges(T,FREE)
    checks=L.boundary_checks(X,F,body,BODY)
    # Verify original old path and prior one-vertex witnesses. This uses
    # actual finite body contact, not the rejected candidate or a new solver.
    old=q.pairs(X[T],body,BODY)
    assert (len(old[1]),len(old[2]))==(212,80)
    old_edges=L.boundary_checks(X,np.array([[268,308],[308,347]]),body,BODY)
    assert abs(old_edges[0]["min_if_near_mm"]-7.84267910078454)<1e-8
    assert old_edges[1]["strict_crossings"]==2
    print(json.dumps(dict(phase="actual_old_replay",old_body_deficits=len(old[1]),old_body_crossings=len(old[2]),
        material_reference_sha=q.hash_value(R),free_material_ids=FREE.tolist(),incident_faces=ids.tolist(),
        fixed_boundary_ids=B.tolist(),fixed_edges=F.tolist(),patch_edge_count=len(E),
        faces_with_two_free=int((np.isin(faces,FREE).sum(1)==2).sum()),prior_obstructing_edges_now_moving=True,
        old_material_and_body_path_exact_previous_witness=True,body_triangle_count=len(body),target_only=True)),flush=True)
    print(json.dumps(dict(phase="all_fixed_edges_exact_finite_body",edges=checks,
        clearance_mm=BODY*1000,numeric_margin_mm=EPS*1000,deficient_fixed_edges=sum(x["below"]>0 for x in checks),
        strict_crossings=sum(x["strict_crossings"] for x in checks),all_fixed_edges_clear=not any(x["below"] for x in checks))),flush=True)
    material_info,orientation_boxes=bounds(X,R,T,FREE);print(json.dumps(material_info),flush=True)
    shortest,all_min=release_sets(checks)
    if shortest:
        print(json.dumps(dict(phase="decision",result="EMPTY_TWO_VERTEX_LOCAL_ABSOLUTE_MODEL",
            reason="At least one fixed segment belongs to the closed incident triangles and is below the 8mm body clearance for every free pair position",
            minimum_additional_free_boundary_count=len(shortest[0]),minimum_cardinality_release_sets=shortest,
            all_inclusion_minimal_release_sets=all_min,release_necessary_not_sufficient=True,
            other_layers6_and_source_shell14_remain_requirements=True,layer_checks_not_needed_to_prove_empty_body_necessary_region=True,
            relative_no_new_and_global_impossibility_not_inferred=True,full_cloth_solver_or_new_displacements=False)),flush=True)
    else:
        # Use actual finite intersections of the old affected triangles
        # to obtain a stronger lower bound than fixed boundary alone.
        # Only a magnitude-space outer relaxation is computed.
        scalar=finite_witness_bounds(X,R,T,body,FREE,old,material_info,orientation_boxes)
        print(json.dumps(dict(phase="decision",result="MAGNITUDE_NECESSITY_ONLY_PASSED_UNRESOLVED" if scalar["nonempty"] else "EMPTY_MAGNITUDE_OUTER_RELAXATION",
            old_material_edge_bounds_necessary_only=True,free_triangle_orientation_and_finite_body_not_proved=True,
            other_layers6_and_source_shell14_remain_requirements=True,full_cloth_solver_or_new_displacements=False)),flush=True)

def main():
    arg=argparse.ArgumentParser(description=__doc__);arg.add_argument("--numeric-only",action="store_true");arg.add_argument("--accelerated-nearest",action="store_true");args=arg.parse_args()
    L.oracles();oracles();magnitude_oracles()
    if args.numeric_only:return
    if args.accelerated_nearest:m.use_diagnostic_acceleration()
    actual()

if __name__=="__main__":main()
