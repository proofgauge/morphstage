"""Global material load-reach and one vertical hem freedom on actual GNM.

Fixed only established right .20 material ring and opposite cuff.
All other native proximal material vertices are free. No skin attachment
map, fabric constants or source/pose change. Necessary graph bounds,
plus at most one metric-exact hem-only vertical translation witness.
"""
from pathlib import Path
import argparse,json,sys,time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_material_panel_freedom as G
import diagnose_rigid_material_yoke_seam as Y
import diagnose_independent_armhole_strip as U
import diagnose_overhead_local_material as M
import diagnose_actual_overhead_reach as H
from export_gnm import _load_gnm
from lib.gnm_io import load_gnm_asset

EPS=1e-5

def axes_bounds(A,D,P):
    lo=(A[:,None,:]-D[:,:,None]).max(0);hi=(A[:,None,:]+D[:,:,None]).min(0)
    # Hard necessary component bounds regardless of how other axes move.
    up=np.maximum(lo-P,0.);down=np.maximum(P-hi,0.)
    return lo,hi,up,down

def vertical_intersection(A,R,B):
    # Deliberately single vertical-translation family. B is an exact
    # neutral material hem rigidly carried by thorax, independently free
    # to translate vertically. No stretched edge or arbitrary extra ease.
    dx=A[:,None,0]-B[None,:,0];dz=A[:,None,2]-B[None,:,2]
    radial=np.hypot(dx,dz);h=R-radial
    if (h < -EPS).any():
        i,j=np.unravel_index(int(np.argmin(h)),h.shape)
        return None,dict(possible=False,reason="horizontal_reach_impossible",bad_pairs=int((h < -EPS).sum()),
          worst_horizontal_gap_mm=float(-h[i,j]*1000),pair=[int(i),int(j)])
    # Exact interval if nonnegative discriminant. Small roundoff negatives
    # do not become physical passes: they are classified as unresolved.
    if (h<0).any():return None,dict(possible=False,reason="horizontal_numeric_boundary_unresolved",pairs=int((h<0).sum()))
    half=np.sqrt(np.maximum(0,(R-radial)*(R+radial)))
    y=A[:,None,1]-B[None,:,1]
    lower=y-half;upper=y+half
    l=float(lower.max());u=float(upper.min())
    li,lj=np.unravel_index(int(np.argmax(lower)),lower.shape);ui,uj=np.unravel_index(int(np.argmin(upper)),upper.shape)
    q=dict(interval_mm=[l*1000,u*1000],lower_witness=[int(li),int(lj)],upper_witness=[int(ui),int(uj)])
    if l>u:
        q.update(possible=False,reason="simultaneous_vertical_interval_empty",empty_gap_mm=(l-u)*1000)
        return None,q
    # Minimum norm translation, chosen before observing contact.
    # Not a fitted gravity/cloth equilibrium.
    t=min(max(0.,l),u);P=B+np.array([0.,t,0.])
    max_violation=float((np.linalg.norm(A[:,None,:]-P[None,:,:],axis=2)-R).max())
    assert max_violation<1e-10
    q.update(possible=True,translation_mm=t*1000,max_path_violation_mm=max(0.,max_violation)*1000)
    return P,q

def components(adj,mask):
    rem=set(np.flatnonzero(mask).tolist());sizes=[]
    while rem:
        seed=min(rem);rem.remove(seed);q=[seed];n=0
        while q:
            i=q.pop();n+=1
            for j,_ in adj[i]:
                if j in rem:rem.remove(j);q.append(j)
        sizes.append(n)
    return sorted(sizes,reverse=True)

def summarize(D,A,P,active,adj):
    C=np.linalg.norm(A[:,None,:]-P[None,:,:],axis=2);diff=C-D
    u=np.maximum(diff.max(0),0.);i,j=np.unravel_index(int(np.argmax(diff)),diff.shape)
    l,h,up,down=axes_bounds(A,D,P)
    # Axes bands are necessary, not a complete intersection test.
    return dict(points=len(P),anchor_path_pairs=int(diff.size),mandatory_points=int((u>EPS).sum()),violating_pairs=int((diff>EPS).sum()),
        minimum_relocation_max_mm=float(u.max()*1000),worst_pair=[int(i),int(j)],worst_chord_mm=float(C[i,j]*1000),path_budget_mm=float(D[i,j]*1000),
        upward_required_points=int((up[:,1]>EPS).sum()),upward_required_max_mm=float(up[:,1].max()*1000),
        downward_required_points=int((down[:,1]>EPS).sum()),downward_required_max_mm=float(down[:,1].max()*1000),
        empty_axis_interval_points=int(((l-h)>EPS).any(1).sum())),u,up,down

def controls():
    # Feasible positive independent hem lift, exact perimeter-preserving
    # translation; and impossible conflicting intervals.
    A=np.array([[0.,.2,0.]])
    B=np.array([[0.,0.,0.],[.03,0.,0.]])
    R=np.array([[.1,.1]])
    P,q=vertical_intersection(A,R,B);assert q["possible"]
    assert abs(np.linalg.norm(P[1]-P[0])-.03)<1e-12 and q["translation_mm"]>100
    P,q=vertical_intersection(np.array([[0.,.2,0.],[0.,-.2,0.]]),np.array([[.1],[.1]]),B[:1]);assert P is None and q["reason"]=="simultaneous_vertical_interval_empty"
    P,q=vertical_intersection(A,np.array([[.01]]),B[1:]);assert P is None and q["reason"]=="horizontal_reach_impossible"
    print(json.dumps({"phase":"controls","exact_metric_translation":True,"empty_vertical_band":True,"horizontal_reach_failure":True}),flush=True)

def inspect(source,D0,ep,scene,state,draw):
    start=time.process_time()
    lo=M.evaluate(source,D0,ep,scene,state,False);hi=M.evaluate(source,D0,ep,scene,state,True)
    a,b,bind,frame,ring,aug,nodes,Tp,dist,L,seam,metric=Y.chart(source,lo,hi)
    loops=G.boundaries(Tp)
    free=[z for z in loops if set(z)!=set(nodes)]
    assert len(free)==3
    ordered=sorted(free,key=lambda z:float(aug["rest"][z,1].mean()))
    hem,opp,neck=ordered
    assert (len(hem),len(opp),len(neck))==(80,39,110)
    V,ids,adj=G.add_seam_graph(aug["rest"],Tp,seam)
    posed={lab:np.vstack([P,U.curve(seam,P)]) for lab,P in aug.items()}
    active=np.unique(np.r_[Tp.ravel(),ids]);fixed=np.r_[nodes,opp]
    assert len(np.unique(fixed))==122
    mobile=np.setdiff1d(active,fixed);R=[];pred=[]
    for i in fixed:
        d,p=G.distances(adj,int(i));assert np.isfinite(d[active]).all()
        R.append(d);pred.append(p)
    R=np.array(R);pred=np.array(pred)
    assert np.max(abs(R[:,fixed]-R[:,fixed].T))<1e-10
    skin=source["parts"]["skin"].reshape(-1,3).astype(int);names=source["manifest"]["jointNames"];sp=names.index("spine_3")
    out={};images={}
    for lab,e in (("lower",lo),("raised",hi)):
        P=posed[lab];A=P[fixed]
        bottom=next(v for v in e["layers"] if v["name"]=="bottom")
        bt=bottom["indices"].reshape(-1,3).astype(int)
        D0=R[:,fixed];pair=np.linalg.norm(A[:,None,:]-A[None,:,:],axis=2)-D0
        fcnt=int((pair>EPS).sum());assert np.max(abs(pair-pair.T))<1e-10
        fixed_contact={}
        for k,z in (("right_distal_ring",nodes),("opposite_cuff",opp)):
            fixed_contact[k]=dict(metric=Y.measure(P[z],V[z]),body=Y.finite_curve(P[z],e["body"],skin,Y.BODY),
                layer=Y.finite_curve(P[z],bottom["posed"],bt,Y.LAYER))
        # all mobile material vertices; actual path witness per region.
        allrow,u,up,down=summarize(R[:,mobile],A,P[mobile],mobile,adj)
        mask=np.zeros(len(V),bool);mask[mobile]=u>EPS
        allrow["forced_components"]=components(adj,mask)
        allrow["forced_material_fraction"]=float(mask.sum()/len(mobile))
        # Material distance bands from the .20 ring; not physical
        # distances to body or guessed weights.
        bands=[]
        for l,h in ((0.,.1),(.1,.2),(.2,.3),(.3,.4),(.4,.6),(.6,1.0),(1.,np.inf)):
            native_distance=R[:len(nodes),mobile].min(0)
            take=(native_distance>=l)&(native_distance<h)
            bands.append(dict(lower_mm=l*1000,upper_mm=None if not np.isfinite(h) else h*1000,
                points=int(take.sum()),mandatory=int(((u>EPS)&take).sum()),
                max_relocation_mm=None if not take.any() else float(u[take].max()*1000)))
        allrow["native_material_distance_bands_from_right_ring"]=bands
        def witness(row,z):
            i,j=row["worst_pair"];q=G.path_witness(pred[i],int(fixed[i]),int(z[j]))
            assert abs(np.linalg.norm(np.diff(V[q],axis=0),axis=1).sum()-row["path_budget_mm"]/1000)<1e-10
            row["native_path_witness_nodes"]=q
        witness(allrow,mobile)
        row=dict(fixed_anchor_pairs=int(pair.size),fixed_anchor_violating_pairs=fcnt,fixed_anchor_max_positive_gap_mm=float(max(0.,pair.max())*1000),
            fixed_anchor_metrics_and_contact=fixed_contact,mobile=allrow,regions={},legacy_gates=M.assert_gate(e))
        for name,z in (("neck",neck),("cap",ids),("hem",hem)):
            r,s,upz,dnz=summarize(R[:,z],A,P[z],z,adj);witness(r,z)
            if name=="hem":
                # Right/left/front/back neutral extrema markers; label using
                # actual rig side from fixed .20 centroid, not skin labels.
                side=float(np.sign(V[nodes,0].mean()));assert side!=0.
                anterior=float(np.sign(frame["u"][2]));assert anterior!=0.
                landmark=[("right",int(np.argmax(side*V[hem,0]))),("left",int(np.argmin(side*V[hem,0]))),
                    ("front",int(np.argmax(anterior*V[hem,2]))),("back",int(np.argmin(anterior*V[hem,2])))]
                r["neutral_hem_landmark_lower_bounds"]={k:dict(vertex=int(hem[j]),mandatory_relocation_mm=float(s[j]*1000),
                    mandatory_upward_mm=float(upz[j,1]*1000),mandatory_downward_mm=float(dnz[j,1]*1000)) for k,j in landmark}
            row["regions"][name]=r
        # Only if the two anchor loops are mutually consistent and
        # the point-wise necessary check did not discover an empty band.
        # No new triangle surface constructed.
        Q=None
        if fcnt==0 and allrow["empty_axis_interval_points"]==0:
            B,roundoff=Y.rigid_yoke(V[hem],e,bind,sp)
            Q,q=vertical_intersection(A,R[:,hem],B)
            q["numeric_rigid_projection_roundoff"]=roundoff
            if Q is not None:
                q["material_metric"]=Y.measure(Q,V[hem])
                q["body_finite_segments"]=Y.finite_curve(Q,e["body"],skin,Y.BODY)
                q["layer_finite_segments"]=Y.finite_curve(Q,bottom["posed"],bt,Y.LAYER)
                q["old_hem_metric"]=Y.measure(P[hem],V[hem])
                q["old_hem_body_finite_segments"]=Y.finite_curve(P[hem],e["body"],skin,Y.BODY)
                q["old_hem_layer_finite_segments"]=Y.finite_curve(P[hem],bottom["posed"],bt,Y.LAYER)
                q["boundary_finite_candidate_pass"]=bool(not q["body_finite_segments"]["deficit_pairs"] and not q["body_finite_segments"]["strict_pairs"] and not q["layer_finite_segments"]["deficit_pairs"] and not q["layer_finite_segments"]["strict_pairs"])
            row["single_vertical_hem_mode"]=q
        else:
            row["single_vertical_hem_mode"]=dict(possible=False,reason="two_anchor_or_mobile_necessary_band_prerequisite_failed")
        out[lab]=row;images[lab]=(mobile,u,Q)
    result=dict(phase="result",decision="HOLD_ONLY_NECESSARY_MATERIAL_FREEDOM",
      actual_source_and_pose_unchanged=True,all_native_proximal_material_points=len(active),
      anchor_count=len(fixed),right_ring_nodes=len(nodes),opposite_cuff_nodes=len(opp),mobile_count=len(mobile),
      rigid_hem_not_cloth_solver=True,poses=out,cpu_seconds=float(time.process_time()-start))
    print(json.dumps(result,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64,hashlib
        from test_gnm_visual_diagnostic import _meshes,_project
        im=Image.new("RGB",(1000,790),(31,36,45));d=ImageDraw.Draw(im)
        d.text((12,8),"TWO MATERIAL SUPPORT LOOPS | ACTUAL GNM LOWER / 135° | NECESSARY ONLY",fill="white")
        d.text((12,25),"cyan: fixed supports; orange: old material points that must relocate; green: vertical hem witness, if any",fill="white")
        for i,(lab,e) in enumerate((("lower",lo),("raised",hi))):
            P=posed[lab];z,u,Q=images[lab]
            for j,yaw in enumerate((0.,-45.)):
                x=i*500;y=48+j*365
                rgb=_project(_meshes(e),yaw,width=500,height=600)[:340]
                im.paste(Image.fromarray(rgb),(x,y));d.text((x+5,y+342),f"{lab} / {yaw:.0f} deg",fill="white")
                angle=np.deg2rad(yaw);C=np.cos(angle);S=np.sin(angle);view=np.array([[C,0,-S],[0,1,0],[S,0,C]])
                scale=(600-16)/2
                def coord(B):
                    T=B@view.T;return [(float(x+250+v[0]*scale),float(y+600-8-v[1]*scale)) for v in T]
                def valid(q):return x<=q[0]<x+500 and y<=q[1]<y+340
                def line(B,color):
                    X=coord(B)
                    for k in range(len(X)):
                        a,b=X[k],X[(k+1)%len(X)]
                        if valid(a) and valid(b):d.line((a,b),fill=color,width=2)
                # Overlay points from entire mesh; intentionally diagnostic
                # and not a visibility/contact or rendering claim.
                for p,shift in zip(coord(P[z]),u):
                    if shift>EPS and valid(p):
                        r=1+min(2,float(shift*30));d.ellipse((p[0]-r,p[1]-r,p[0]+r,p[1]+r),fill=(255,133,48))
                line(P[nodes],(48,235,240));line(P[opp],(48,235,240))
                line(P[hem],(170,170,170))
                if Q is not None:line(Q,(115,250,102))
        im.thumbnail((960,760));buf=BytesIO();im.save(buf,format="JPEG",quality=76,optimize=True);data=buf.getvalue()
        print(json.dumps({"phase":"visual","width":im.width,"height":im.height,"sha256":hashlib.sha256(data).hexdigest(),"jpeg_base64":base64.b64encode(data).decode()}),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    controls()
    old=load_gnm_asset(a.asset_dir);model=_load_gnm(a.weights);source,_,_=H.prepare_poisson_candidate(model,old);D0,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]=="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    inspect(source,D0,ep,scene,profiles["athletic"],a.draw)
if __name__=="__main__":main()
