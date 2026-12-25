"""One fixed-material geometric projection, real GNM lower/135 degrees.

Independent material chart; fixed .20 and opposite cuff only; exact neutral
edge constraints, no skin projection or constitutive/fabric constants.
Finite contact is a separate unchanged audit; not a cloth simulation.
"""
from pathlib import Path
import argparse,json,sys,time,inspect
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_material_panel_freedom as G
import diagnose_rigid_material_yoke_seam as Y
import diagnose_independent_armhole_strip as U
import diagnose_overhead_local_material as M
import diagnose_actual_overhead_reach as H
import diagnose_finite_triangle_fast as Q
from lib.gnm_io import load_gnm_asset
from export_gnm import _load_gnm

EPS=1e-5 # identical numeric edge-length target, not fabric allowance
SWEEPS=1024

def color_edges(E,n):
    """Deterministic greedy proper edge coloring: no shared vertex in a batch."""
    used=[0]*n;groups=[]
    for k,(a,b) in enumerate(E):
        mask=used[a]|used[b];c=0
        while mask>>c&1:c+=1
        if c==len(groups):groups.append([])
        groups[c].append(k);used[a]|=1<<c;used[b]|=1<<c
    out=[np.array(g,int) for g in groups]
    assert sum(map(len,out))==len(E)
    for g in out:assert len(np.unique(E[g]))==2*len(g)
    return out

def metric_project(P,V,T,fixed,sweeps=SWEEPS):
    E=np.array(sorted(U.mesh_edges(T)),int)
    L=np.linalg.norm(V[E[:,1]]-V[E[:,0]],axis=1);assert (L>1e-12).all()
    area=U.area(V,T);assert (area>0).all()
    m=np.zeros(len(V));np.add.at(m,T.ravel(),np.repeat(area/3,3))
    active=np.unique(T);mobile=np.setdiff1d(active,fixed)
    w=np.zeros(len(V));w[mobile]=1/m[mobile]
    X=P.copy();rest_length=L
    allgroups=color_edges(E,len(V));groups=[]
    for g in allgroups:
        a,b=E[g].T;den=w[a]+w[b];ok=den>0
        if ok.any():
            a,b=a[ok],b[ok];groups.append((a,b,w[a]/den[ok],w[b]/den[ok],L[g[ok]]))
    def residual():
        d=np.linalg.norm(X[E[:,1]]-X[E[:,0]],axis=1)-L
        return float(abs(d).max()),float(np.sqrt(np.mean(d*d))),int((abs(d)>EPS).sum())
    history=[];start=time.process_time()
    for k in range(sweeps+1):
        if k==0 or k%32==0 or k==sweeps:
            a,b,c=residual();history.append(dict(sweep=k,max_mm=a*1000,rms_mm=b*1000,edges_outside_band=c))
            if a<=EPS:break
        if k==sweeps:break
        # Exact local distance projection for each pair with geometric
        # inverse lumped-area weights. No stiffness/damping multiplier.
        # Fixed anchors correspond to zero inverse weight. This is a
        # numerical feasibility iteration, not forces/cloth dynamics.
        for i,j,wa,wb,l in groups:
            d=X[j]-X[i];n=np.linalg.norm(d,axis=1)
            if (n<=1e-12).any():raise ValueError("zero dynamic edge; fail closed")
            correction=d*((n-l)/n)[:,None]
            X[i]+=correction*wa[:,None];X[j]-=correction*wb[:,None]
    assert np.array_equal(X[fixed],P[fixed]);assert np.array_equal(X[np.setdiff1d(np.arange(len(V)),active)],P[np.setdiff1d(np.arange(len(V)),active)])
    assert np.isfinite(X).all()
    return X,dict(sweeps=k,batch_colors=len(groups),material_edges=len(E),mobile=int(len(mobile)),
        exact_metric_target_met=history[-1]["edges_outside_band"]==0,history=history,cpu_seconds=float(time.process_time()-start),
        no_contact_projection=True,no_material_coefficients=True)

def mesh_metric(P,V,T,old):
    E=np.array(sorted(U.mesh_edges(T)),int);l=np.linalg.norm(V[E[:,1]]-V[E[:,0]],axis=1);d=np.linalg.norm(P[E[:,1]]-P[E[:,0]],axis=1)
    A=U.area(V,T);B=U.area(P,T);ratio=B/A
    n=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]])
    n0=np.cross(old[T[:,1]]-old[T[:,0]],old[T[:,2]]-old[T[:,0]])
    return dict(edges=len(E),edge_max_abs_mm=float(abs(d-l).max()*1000),edge_rms_mm=float(np.sqrt(np.mean((d-l)**2))*1000),
        edge_outside_numeric_band=int((abs(d-l)>EPS).sum()),edge_ratio_min=float((d/l).min()),edge_ratio_max=float((d/l).max()),
        edge_abs_log_p95=float(np.percentile(abs(np.log(np.maximum(d/l,1e-300))),95)),
        rest_area_m2=float(A.sum()),area_m2=float(B.sum()),triangle_area_ratio_min=float(ratio.min()),triangle_area_ratio_max=float(ratio.max()),
        triangle_area_abs_log_p95=float(np.percentile(abs(np.log(np.maximum(ratio,1e-300))),95)),
        opposed_to_legacy_normals=int((np.einsum("ij,ij->i",n,n0)<0).sum()),
        normal_opposition_not_an_inversion_proof=True)
def capped_volume(P,T):
    # Cloth surface is open and has no modeled thickness. Artificially
    # cap each boundary with oriented centroid fan to report a signed
    # enclosed-air proxy only; intersections can invalidate it.
    edges={}
    for a,b,c in T:
        for i,j in ((a,b),(b,c),(c,a)):edges.setdefault(U.key(i,j),[]).append((int(i),int(j)))
    if any(len(v)>2 or len(v)==2 and v[0]!=v[1][::-1] for v in edges.values()):
        return dict(valid_oriented_topology=False,signed_liters=None)
    loops=G.boundaries(T);V=P.tolist();F=T.tolist()
    for loop in loops:
        k=len(V);V.append(P[loop].mean(0).tolist())
        for a,b in zip(loop,np.roll(loop,-1)):
            x,y=edges[U.key(a,b)][0];F.append((y,x,k))
    X=np.asarray(V,float);F=np.asarray(F,int);Z=X[F]-X.mean(0)
    c=np.einsum("ij,ij->i",Z[:,0],np.cross(Z[:,1],Z[:,2])).sum()/6
    return dict(valid_oriented_topology=True,artificial_caps=len(loops),signed_liters=float(c*1000),
        not_material_volume=True,self_intersection_may_invalidate=True)
def finite_compare(old,new,T,skin,skinT,bottom,botT,selected):
    out={}
    for lab,P,R,U0,clear,same in (
        ("body_old",old,skin,skinT,.008,False),("body_candidate",new,skin,skinT,.008,False),
        ("bottom_old",old,bottom,botT,.006,False),("bottom_candidate",new,bottom,botT,.006,False)):
        start=time.process_time();r,q=Q.audit(P,T,R,U0,clear,selected=selected,same_mesh=same)
        def ids(k,v):return {i for i,a in r.items() if a[k]==v}
        out[lab]=(q,ids("contact","strict_interior_cross"),ids("clearance","deficit"))
        print(json.dumps(dict(phase="audit",label=lab,summary=q,cpu_seconds=float(time.process_time()-start)),allow_nan=False),flush=True)
    ans={}
    for lab in ("body","bottom"):
        a,b=out[lab+"_old"],out[lab+"_candidate"]
        ans[lab]=dict(old=a[0],candidate=b[0],new_strict_pairs=len(b[1]-a[1]),new_deficit_pairs=len(b[2]-a[2]),
            old_strict_pairs=len(a[1]),candidate_strict_pairs=len(b[1]),old_deficit_pairs=len(a[2]),candidate_deficit_pairs=len(b[2]))
    return ans
def legacy_source_gate(e,P,original_count):
    # Source vertex-index diagnostics only: original source vertices
    # retain identity; the exact cut faces are checked separately.
    q=dict(e);layers=[]
    for layer in e["layers"]:
        z=dict(layer)
        if z["name"]=="top":z["posed"]=P[:original_count].astype(layer["posed"].dtype)
        layers.append(z)
    q["layers"]=layers
    return M.assert_gate(q)
def projection(e,P,T,yaw,width=400,height=480):
    # Existing diagnostic orthographic renderer, same rasterization,
    # expose its existing layer_at buffer. No change to renderer file.
    import test_gnm_visual_diagnostic as A
    s=inspect.getsource(A._project);assert s.count("return image")==1
    s=s.replace("return image","return image, layer_at")
    namespace=dict(A.__dict__);exec(compile(s,A.__file__,"exec"),namespace)
    meshes=[(1,e["body"],e["asset"]["indices"],(191,180,160))]
    for layer in e["layers"]:
        name=layer["name"]
        if name=="top":meshes.append((2,P,T,A._LAYER_COLORS["top"]))
        else:meshes.append((4,layer["posed"],layer["indices"],A._LAYER_COLORS.get(name,(111,143,171))))
    for name in ("hair","beard"):
        if len(e[name]):meshes.append((3,e[name],e[f"{name}_indices"],(58,50,43)))
    return namespace["_project"](meshes,yaw,width,height)
def coverage(old,new):
    o=old==2;c=new==2
    return dict(old_top_pixels=int(o.sum()),candidate_top_pixels=int(c.sum()),
        old_top_reveals_skin=int((o&(new==1)).sum()),old_top_reveals_lower=int((o&(new==4)).sum()),
        old_top_reveals_background=int((o&(new==0)).sum()),candidate_top_occludes_old_skin=int((c&(old==1)).sum()),
        camera_specific_not_world_coverage=True)

def controls():
    V=np.array([[0.,0.,0.],[.1,0.,0.],[.1,.1,0.]])
    T=np.array([[0,1,2]])
    X=V.copy();X[1]+=[.02,.01,0.];X[2]+=[.03,.02,0.]
    P,q=metric_project(X,V,T,np.array([0]),64)
    assert q["exact_metric_target_met"] and np.array_equal(P[0],V[0])
    # Open triangle capped with coplanar fan has zero volume proxy.
    assert abs(capped_volume(V,T)["signed_liters"])<1e-12
    print(json.dumps({"phase":"controls","triangle_fixed_metric":True,"open_plane_volume_proxy_zero":True}),flush=True)

def run(source,D0,ep,scene,state,draw):
    lo=M.evaluate(source,D0,ep,scene,state,False);hi=M.evaluate(source,D0,ep,scene,state,True)
    a,b,bind,frame,ring,aug,nodes,Tp,dist,L,seam,metric=Y.chart(source,lo,hi)
    orig=len(a["positions"]);T=a["indices"].reshape(-1,3).astype(int)
    Taug,full,src,nodes2,cuts,area=U.split_ring(T,{"rest":a["positions"],"lower":a["posed"],"raised":b["posed"]},ring)
    assert np.array_equal(nodes,nodes2) and np.array_equal(aug["rest"],Taug["rest"])
    # Exact affected faces: same split triangle IDs before/after.
    topkeys={tuple(f) for f in Tp};selected=np.array([i for i,f in enumerate(full) if tuple(f) in topkeys],int)
    assert len(selected)==len(Tp)
    loops=sorted([z for z in G.boundaries(Tp) if set(z)!=set(nodes)],key=lambda z:float(aug["rest"][z,1].mean()))
    hem,opp,neck=loops;assert (len(hem),len(opp),len(neck))==(80,39,110)
    fixed=np.r_[nodes,opp];assert len(fixed)==122
    V=Taug["rest"];skinT=source["parts"]["skin"].reshape(-1,3).astype(int)
    out={};visuals={}
    for lab,e in (("lower",lo),("raised",hi)):
        old=Taug[lab];P,info=metric_project(old,V,Tp,fixed)
        row=dict(projection=info,legacy_proximal_metric=mesh_metric(old,V,Tp,old),candidate_proximal_metric=mesh_metric(P,V,Tp,old),
            legacy_source_vertex_gate=M.assert_gate(e),candidate_original_vertex_gate=legacy_source_gate(e,P,orig),
            boundaries={k:dict(old=Y.measure(old[z],V[z]),candidate=Y.measure(P[z],V[z])) for k,z in (("right_ring",nodes),("opp",opp),("hem",hem),("neck",neck))},
            volume_proxy=dict(old=capped_volume(old,full),candidate=capped_volume(P,full)),
            candidate_max_vertex_move_mm=float(np.linalg.norm(P-old,axis=1).max()*1000))
        print(json.dumps({"phase":"metric","pose":lab,"row":row},allow_nan=False),flush=True)
        bottom=next(l for l in e["layers"] if l["name"]=="bottom")
        row["finite"]=finite_compare(old,P,full,e["body"],skinT,bottom["posed"],bottom["indices"].reshape(-1,3).astype(int),selected)
        # Self full triangle contact only if prerequisites pass; no claim
        # of self clearance if the existing/body/layer/metric gate fails.
        fail=(not info["exact_metric_target_met"] or any(x!="PASS" for x in row["candidate_original_vertex_gate"].values())
              or any(r["candidate_strict_pairs"] or r["candidate_deficit_pairs"] for r in row["finite"].values()))
        if fail:row["self_finite"]="not run: independent prior gates already failed; no self-contact pass"
        else:
            rr,ss=Q.audit(P,full,P,full,0.,selected=selected,same_mesh=True);row["self_finite"]=ss
        if draw:
            views=[]
            for yaw in (0.,-45.):
                o,om=projection(e,old,full,yaw);p,pm=projection(e,P,full,yaw)
                views.append((o,p,coverage(om,pm)))
            row["occlusion"]={str(k):z[2] for k,z in zip((0.,-45.),views)}
            visuals[lab]=views
        out[lab]=row
    result=dict(phase="result",decision="HOLD_GEOMETRIC_METRIC_PROJECTION_NOT_CLOTH_SOLVER",
       exact_source_pose_unchanged=True,full_top_faces=len(full),affected_faces=len(selected),fixed_material_points=len(fixed),poses=out)
    print(json.dumps(result,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64,hashlib
        # same viewport and light; initial and projected in adjacent columns.
        W=400;H0=340
        im=Image.new("RGB",(4*W,2*H0+54),(31,36,45));d=ImageDraw.Draw(im)
        d.text((12,8),"NATIVE MATERIAL EDGE PROJECTION | ACTUAL GNM | NO CONTACT SOLVER | HOLD",fill="white")
        d.text((12,26),"LOWER old / candidate | RAISED old / candidate. Identical body, other layers, camera and flat diagnostic light.",fill="white")
        for li,lab in enumerate(("lower","raised")):
            for j,(o,p,_) in enumerate(visuals[lab]):
                for k,rgb in enumerate((o,p)):
                    x=(2*li+k)*W;y=44+j*H0
                    im.paste(Image.fromarray(rgb[:H0-18]),(x,y))
                    d.text((x+4,y+H0-15),f"{lab} {'old' if k==0 else 'candidate'} / {0 if j==0 else -45} deg",fill="white")
        im.thumbnail((1200,600));buf=BytesIO();im.save(buf,format="JPEG",quality=77,optimize=True);data=buf.getvalue()
        print(json.dumps({"phase":"visual","width":im.width,"height":im.height,"sha256":hashlib.sha256(data).hexdigest(),"jpeg_base64":base64.b64encode(data).decode()}),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    controls()
    old=load_gnm_asset(a.asset_dir);model=_load_gnm(a.weights);source,_,_=H.prepare_poisson_candidate(model,old);D0,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]=="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    run(source,D0,ep,scene,profiles["athletic"],a.draw)
if __name__=="__main__":main()
