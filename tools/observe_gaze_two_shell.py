"""Two nested GNM shells: actual containment, finite face witnesses, local feasibility.
Uses the ONE pinned prior gaze/lid fixture. No asset/eye/target change.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np

BARY=np.array([[1,0,0],[0,1,0],[0,0,1],[.5,.5,0],[.5,0,.5],[0,.5,.5],[1/3,1/3,1/3]],np.float64)
# Our limited geometric study, not a measured human motion range.
TANGENT_BOUND_M=.0005

def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def setup():
    p=argparse.ArgumentParser()
    for name in ("runtime","weights","asset-dir","ray-source","fixture","helper","lid-context","lid-support"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--lighting-source",type=Path);p.add_argument("--scene-source",type=Path)
    p.add_argument("--observe",action="store_true")
    a=p.parse_args()
    for f,want in ((a.lid_context,"90ae979b76fdef3d8360088836cc260bb698e932"),(a.lid_support,"b3f4a08f69500d948a74acff5d099b53a8f37c80")):
        if blob(f.read_bytes())!=want:raise ValueError("Unexpected prior lid source")
    if a.lid_context.parent.resolve()!=a.lid_support.parent.resolve() or a.lid_context.name!="gaze_lid_fixture_context.py" or a.lid_support.name!="diagnose_gaze_lid_follow.py":
        raise ValueError("Exact colocated prior lid files required")
    sys.path.insert(0,str(a.lid_context.resolve().parent))
    from gaze_lid_fixture_context import load_fixture
    from diagnose_gaze_lid_follow import support,deform
    c=load_fixture(a);S,movable,_=support(c)
    return a,c,S,movable,deform

def topology(f):
    e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);u,n=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    # For a consistently wound closed mesh, oriented edge counts cancel.
    packed={}
    for i,j in e.tolist():
        p=(min(i,j),max(i,j));packed[p]=packed.get(p,0)+(1 if i<j else -1)
    return dict(vertices=len(np.unique(f)),faces=len(f),edges=len(u),euler=len(np.unique(f))-len(u)+len(f),
      non_two_face_edges=int(np.sum(n!=2)),oriented_edge_imbalance=sum(x!=0 for x in packed.values()))

def winding(points,tri):
    # Solid-angle winding, directly on actual finite triangles; no external
    # containment dependency. Closed consistently wound shell required.
    T=np.asarray(tri,np.float64);out=[]
    for k in range(0,len(points),64):
        q=T[None]-np.asarray(points[k:k+64],np.float64)[:,None,None,:]
        a,b,c=q[:,:,0],q[:,:,1],q[:,:,2]
        na=np.linalg.norm(a,axis=2);nb=np.linalg.norm(b,axis=2);nc=np.linalg.norm(c,axis=2)
        num=np.sum(a*np.cross(b,c),axis=2)
        den=na*nb*nc+np.sum(a*b,axis=2)*nc+np.sum(b*c,axis=2)*na+np.sum(c*a,axis=2)*nb
        v=np.sum(2*np.arctan2(num,den),axis=1)/(4*np.pi)
        out.extend(v.tolist())
    return np.asarray(out)

def roles(c,g):
    print("TWO_SHELL_SOURCE_ROLES",json.dumps(dict(
        group_counts={n:int(c["mask"](n).sum()) for n in ("eye_interiors","eye_exteriors","scleras","irises","pupils","eye_sockets","skin_exterior")},
        sclera_interior=int((c["mask"]("scleras")&c["mask"]("eye_interiors")).sum()),
        sclera_exterior=int((c["mask"]("scleras")&c["mask"]("eye_exteriors")).sum()),
        iris_interior=int((c["mask"]("irises")&c["mask"]("eye_interiors")).sum()),
        included_runtime_eye_mask_equal=bool(np.array_equal(c["mask"]("eye_interiors"),c["a"]["masks"]["eye"])),
        included_runtime_cornea_mask_equal=bool(np.array_equal(c["mask"]("eye_exteriors"),c["a"]["masks"]["cornea"])),
        two_masks_disjoint=not bool(np.any(c["mask"]("eye_exteriors")&c["mask"]("eye_interiors")))),sort_keys=True),flush=True)
    for side,(outer,inner) in enumerate(c["subsets"]):
        # Actual triangulation closed and nested, not assumed from names.
        o=topology(outer);i=topology(inner)
        # Official source tests inner VERTICES inside the exterior, not
        # manifold validity of the inner shell itself. Keep and report the
        # failed first "both-closed" assumption; don't call an open mesh a solid.
        oc=not (o["non_two_face_edges"] or o["oriented_edge_imbalance"])
        ic=not (i["non_two_face_edges"] or i["oriented_edge_imbalance"])
        ctr=c["fit_center"](g[np.unique(outer)])
        inner_pts=g[np.unique(inner)].astype(np.float64)
        outer_w=winding(inner_pts,g[outer]) if oc else None
        co=winding(ctr[None],g[outer])[0] if oc else None
        ci=winding(ctr[None],g[inner])[0] if ic else None
        rr=c["ray"](ctr,g[outer]);v=inner_pts-ctr;gap=rr.radii(v)-np.linalg.norm(v,axis=1)
        hits=c["exact_pairs"](g,outer,inner)
        print("TWO_SHELL_NESTED",side,json.dumps(dict(outer_topology=o,inner_topology=i,
           earlier_both_closed_assumption_valid=bool(oc and ic),outer_certified_closed_oriented=bool(oc),inner_certified_closed_oriented=bool(ic),
           inner_vertex_count=len(inner_pts),outer_abs_winding_minmax=None if outer_w is None else [float(np.abs(outer_w).min()),float(np.abs(outer_w).max())],
           inner_vertices_inside_outer=None if outer_w is None else int((np.abs(outer_w)>.5).sum()),
           center_winding=[None if co is None else float(co),None if ci is None else float(ci)],
           inner_vertex_outer_radial_gap_mm=[float(gap.min()*1000),float(gap.max()*1000)],
           finite_shell_crossings_strict_sensitive=[len(h) for h in hits]),sort_keys=True),flush=True)

def radial(index,ctr,v):
    q=np.asarray(v,np.float64)-ctr
    r=index.radii(q.reshape(-1,3)).reshape(q.shape[:-1])
    if not np.isfinite(r).all():raise ValueError("Unresolved exact ocular radius")
    return np.linalg.norm(q,axis=-1)-r

def witnesses(p,q):
    """Original strict edge-triangle predicate, retained witness points.
    No coplanar/swept contact claim.
    """
    pts=[]
    for a,b in ((p,q),(q,p)):
        e1,e2=b[1]-b[0],b[2]-b[0]
        for i,j in ((0,1),(1,2),(2,0)):
            start=a[i];d=a[j]-start;cross=np.cross(d,e2);det=float(e1@cross)
            if abs(det)<=1e-12:continue
            off=start-b[0];u=float(off@cross)/det;k=np.cross(off,e1)
            v=float(k@d)/det;s=float(e2@k)/det;e=1e-6
            if u>e and v>e and u+v<1-e and s>e and s<1-e:pts.append(start+d*s)
    return np.asarray(pts).reshape(-1,3)

def barycentric(point,face):
    q=np.linalg.lstsq(np.stack((face[1]-face[0],face[2]-face[0]),1),point-face[0],rcond=None)[0]
    return np.r_[1-q.sum(),q]

def fixture(c,S,deform):
    full=c["full"];skim=c["skinning"];key=min(full,key=lambda t:abs(t-.1471));assert abs(key-.1471)<1e-9
    p,j,R,jh,Rh,target=full[key];g=skim(j,R);ref=skim(jh,Rh);lid,_=deform(c,g,ref,S)
    assert np.array_equal(lid[~c["nonocular"]],g[~c["nonocular"]])
    p0,j0,R0,jh0,Rh0,_=full[min(full)];P0,C0=c["contacts"](skim(j0,R0))
    P,clear=c["contacts"](lid);Q,refclear=c["contacts"](ref)
    side=1 # independently observed worst right eye
    outer,inner=c["subsets"][side]
    c0=c["fit_center"](ref[np.unique(outer)]);c1=c["fit_center"](g[np.unique(outer)])
    io0=c["ray"](c0,ref[inner]);io1=c["ray"](c1,g[inner])
    oo0=c["ray"](c0,ref[outer]);oo1=c["ray"](c1,g[outer])
    sk=c["sk"]
    new=(c["hitset"](P[side][1][0])-c["hitset"](Q[side][1][0])) | (c["hitset"](P[side][1][0])-c["hitset"](P0[side][1][0]))
    assert len(new)==9
    ids=np.array(sorted(new),dtype=int);fs=sk[ids]
    r0=np.einsum("ij,fjk->fik",BARY,ref[fs].astype(np.float64));r1=np.einsum("ij,fjk->fik",BARY,lid[fs].astype(np.float64))
    old=radial(io0,c0,r0);cur=radial(io1,c1,r1)
    changes=cur-old;rank=np.lexsort((ids,changes.min(1)))[:3]
    chosen=ids[rank];weights=np.zeros(len(g));weights[S[side]["ids"]]=S[side]["w"]
    assert np.all(weights[sk[chosen]]==1)
    print("TWO_SHELL_SITE_RANK",json.dumps(dict(t=key,side=side,all_residual_faces=len(ids),selection="3 largest inner radial first-hit clearance decreases, min over seven deterministic barycentric probes, skin face ID tie break",
        chosen=chosen.tolist(),all_min_changes_mm={str(int(i)):float(v*1000) for i,v in zip(ids,changes.min(1))}),sort_keys=True),flush=True)
    for idx in chosen:
        f=sk[idx];a=ref[f].astype(np.float64);b=lid[f].astype(np.float64)
        q0=BARY@a;q1=BARY@b
        outer0=radial(oo0,c0,q0);outer1=radial(oo1,c1,q1);inner0=radial(io0,c0,q0);inner1=radial(io1,c1,q1)
        W=[]
        for si,oi in P[side][1][0]:
            if si!=idx:continue
            for x in witnesses(b,lid[inner[oi]].astype(np.float64)):
                bar=barycentric(x,b);oldp=bar@a
                W.append([radial(oo1,c1,x[None])[0],radial(io1,c1,x[None])[0],
                    radial(oo0,c0,oldp[None])[0],radial(io0,c0,oldp[None])[0]])
        W=np.asarray(W,np.float64)
        if not len(W):raise ValueError("Previously strict hit lacks witness")
        record=dict(face_id=int(idx),source_vertices=f.tolist(),socket_face=bool(c["socket"][f].any()),
          all_source_exterior=bool(c["outside"][f].all()),actual_old_outer_signed_mm=(outer0*1000).tolist(),
          passive_outer_signed_mm=(outer1*1000).tolist(),actual_old_inner_signed_mm=(inner0*1000).tolist(),
          passive_inner_signed_mm=(inner1*1000).tolist(),old_outer_minus_inner_radial_gap_mm=((inner0-outer0)*1000).tolist(),
          current_outer_minus_inner_radial_gap_mm=((inner1-outer1)*1000).tolist(),
          strict_witness_count=len(W),witness_outer_inner_old_outer_old_inner_minmax_mm=[(W.min(0)*1000).tolist(),(W.max(0)*1000).tolist()])
        print("TWO_SHELL_SITE",json.dumps(record,sort_keys=True),flush=True)
    return dict(key=key,p=p,j=j,R=R,jh=jh,Rh=Rh,target=target,original=g,ref=ref,passive=lid,P=P,Q=Q,P0=P0,
        clear=clear,refclear=refclear,initialclear=C0,outer=outer,inner=inner,c0=c0,c1=c1,io0=io0,io1=io1,oo0=oo0,oo1=oo1,chosen=chosen,weights=weights,side=side)

def main():
    args,c,S,movable,deform=setup();D=fixture(c,S,deform)
    roles(c,D["original"])

if __name__=="__main__":main()
