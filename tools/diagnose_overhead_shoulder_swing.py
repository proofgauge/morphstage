"""Independent right shoulder swing failure isolation and local research views.

All output is ephemeral, official-source based and HOLD. The nominal
135 degree high pose is unchanged. No source weights/shape, rest geometry,
joint matrices, clothing pattern, runtime solver, or test policy changes.
"""
from __future__ import annotations
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
from diagnose_actual_overhead_reach import (study_inputs,overhead_pose,target_matrix,right_ids)
from diagnose_actor_arm_binding import (source_endpoints,actor_endpoints,actor_arm_binds,fixed_actor_pose,
    pose_fixture,profile_states,arm_ids,influence,unit,degree)
from diagnose_arm_source_protection import prepare_poisson_candidate,arm_weight
from diagnose_arm_raise_corrective import prepare_raise_arm_candidate
from export_gnm import _load_gnm
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.lbs import linear_blend_skin,skin_normals,recompute_normals
from lib import character,plant
from arm_source_contact import strict_skin_pairs,face_categories
from gnm.shape import gnm_common

def configure_study(official_model,source,corrected):
    """Configure a standalone research fixture, not a runtime global."""
    global C,D,model,ep,scene,profiles,J,names,tri,labels,sh,a,e,h,sp,right,alpha,w,si,sw,fullw,raw,progress,band
    C=source;D=corrected;model=official_model
    ep=source_endpoints(model,C);scene,profiles=profile_states()
    J=C["joint_bind"];names=C["manifest"]["jointNames"];tri=C["parts"]["skin"].reshape(-1,3)
    labels=face_categories(C,tri);sh,a,e,h,sp=right_ids(C)
    right=arm_ids(names,"right");alpha,_=arm_weight(model,C)
    w=influence(C,right);si=C["skin_index"];sw=C["skin_weight"]
    fullw=np.asarray(model.skinning_weights,np.float32).T;raw=ep[0]
    axis=unit(J[e]-J[a]);progress=((raw-J[a])@axis)/np.linalg.norm(J[e]-J[a])
    armw=fullw[:,a]
    focal=C["masks"]["skin"]&(raw[:,0]<0)&(armw>0)
    band=smooth(-.45,-.3,progress)*(1-smooth(.35,.55,progress))*smooth(0,.05,armw)
    band[~focal]=0
    face=np.logical_or.reduce([np.asarray(model.vertex_group_mask(g),bool) for g in model.vertex_group_names if "_region" in g or g=="hockey_mask"])
    assert not np.any((band>0)&face)
    for g in ("ears","eyes","feet_bases"):
        assert not np.any((band>0)&model.vertex_group_mask(g))
    print("source proximal support",int((band>0).sum()),"outside C",int(((band>0)&(alpha==0)).sum()),
          "head mask neck",int(((band>0)&C["masks"]["head"]).sum()),flush=True)

def svd_rotation(r):
    mat=np.einsum("nk,nkij->nij",sw.astype(np.float64),r[si].astype(np.float64))
    return np.linalg.svd(mat,compute_uv=False),np.linalg.det(mat)
def area_ratio(rest,p):
    r=rest[tri];q=p[tri]
    area=lambda x:np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1)
    return area(q)/np.maximum(area(r),1e-12)
def get_variants(state):
    actor,_,_=actor_endpoints(C,ep,state);bind=actor_arm_binds(C,actor)["B-shoulder"]
    view={**D,"joint_bind":bind};p,rr,ll,ex=overhead_pose(C,view,pose_fixture(scene))
    base={}
    for name,src,extra in [("D",D,ex),("C old raise",C,ex),("D no right raise DIAG",D,{**ex,"raise_arm_r":0.}),("D no right elbow DIAG",D,{**ex,"flex_elbow_r":0.})]:
        rest=apply_morphs(src,state,extra);pos=linear_blend_skin(rest,bind,si,sw,p,rr)
        base[name]=(pos,rest,p,rr)
    for name,param in [("clav neutral, GH target same",{"clav_elev":0.,"clav_retract":0.,"clav_roll":0.}),("no clav axial only",{"clav_roll":0.}),("no clav elevation only",{"clav_elev":0.}),("no clav retraction only",{"clav_retract":0.}),("GH minimal swing, no upper twist DIAG",{"twist":0.})]:
        j,r,_,extra=overhead_pose(C,view,pose_fixture(scene),**param);rest=apply_morphs(D,state,extra)
        base[name]=(linear_blend_skin(rest,bind,si,sw,j,r),rest,j,r)
    # Preserve actual lower scap/collar control world matrix, then solve same
    # humeral target around that anchor. No other joint/target changed.
    j,r,l,exl=fixed_actor_pose(C,view,pose_fixture(scene));rest=apply_morphs(D,state,exl)
    target=target_matrix(C,bind,135,40,105)[0]
    pp=j.copy();rot=r.copy()
    for i in right:
        par=int(C["joint_parent"][i])
        if i==sh:local_r=r[par].T@r[i]
        elif i==a:local_r=rot[par].T@r[sp]@target
        elif i==e:local_r=np.eye(3)
        else:local_r=r[par].T@r[i]
        rot[i]=rot[par]@local_r;pp[i]=pp[par]+rot[par]@(bind[i]-bind[par])
    base["lower actual shoulder held, GH target same"]=(linear_blend_skin(rest,bind,si,sw,pp,rot),rest,pp,rot)
    return base,bind

def qmul(x,y):
    s=x[...,0]*y[...,0]-np.einsum("...i,...i->...",x[...,1:],y[...,1:])
    v=x[...,:1]*y[...,1:]+y[...,:1]*x[...,1:]+np.cross(x[...,1:],y[...,1:])
    return np.concatenate((s[...,None],v),axis=-1)
def dqs(points,bind,j,r,idx=None,weights=None,return_rot=False):
    if idx is None:idx=si
    if weights is None:weights=sw
    # Independent implementation of unit DQ linear blend, using official
    # conversion of the actual control rotation matrices to axis angles.
    aa=np.asarray(gnm_common.rotation_matrix_to_axis_angles(r.astype(np.float64)),np.float64)
    lens=np.linalg.norm(aa,axis=1);half=lens/2
    scale=np.divide(np.sin(half),lens,out=np.full(len(lens),.5),where=lens>1e-12)
    q=np.concatenate((np.cos(half)[:,None],aa*scale[:,None]),axis=1)
    t=j.astype(np.float64)-np.einsum("nij,nj->ni",r.astype(np.float64),bind.astype(np.float64))
    tq=np.concatenate((np.zeros((len(q),1)),t),axis=1)
    qd=.5*qmul(tq,q)
    qr=q[idx.astype(int)];qq=qd[idx.astype(int)];weight=weights.astype(np.float64)
    ref=qr[np.arange(len(qr)),np.argmax(weight,axis=1)]
    sign=np.where(np.einsum("nki,ni->nk",qr,ref)<0,-1.,1.)
    weight=weight*sign
    pr=np.einsum("nk,nki->ni",weight,qr);pd=np.einsum("nk,nki->ni",weight,qq)
    norm=np.linalg.norm(pr,axis=1,keepdims=True)
    if np.min(norm)<1e-9:raise ValueError("Invalid DQ hemisphere blend")
    pr/=norm;pd/=norm
    pd-=pr*np.einsum("ni,ni->n",pr,pd)[:,None]
    conj=pr.copy();conj[:,1:]*=-1
    trans=2*qmul(pd,conj)[:,1:]
    v=np.asarray(points,np.float64);out=v+2*np.cross(pr[:,1:],np.cross(pr[:,1:],v)+pr[:,:1]*v)+trans
    return (out.astype(np.float32),pr) if return_rot else out.astype(np.float32)
def smooth(lo,hi,x):
    t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def masks(r):
    sv,det=svd_rotation(r);loss=np.maximum(1-sv[:,-1],0)
    return {"broad-source-prox":band,"C-prox":band*alpha,
      "contraction-prox":band*smooth(.02,.20,loss),
      "C-contraction-prox":band*alpha*smooth(.02,.20,loss),
      "light-contraction-prox":.5*band*smooth(.02,.20,loss)}
def blend_variant(old,dq,g):
    result=old.copy();active=g>0
    result[active]=old[active]+g[active,None]*(dq[active]-old[active])
    assert np.array_equal(result[~active],old[~active])
    return result

def polar_anchor(rest,bind,j,r,lbs,mode):
    # Closest proper rotation to the weighted LBS rotation matrix, with
    # the same LBS action at a physically meaningful reference pivot.
    # This is not the optimized-center-of-rotation paper's full algorithm.
    matrices=np.einsum("nk,nkij->nij",sw.astype(np.float64),r[si].astype(np.float64))
    U,S,Vh=np.linalg.svd(matrices)
    Q=U@Vh;bad=np.linalg.det(Q)<0
    if np.any(bad):
        U[bad,:,-1]*=-1;Q=U@Vh
    if mode=="GH":
        c=np.broadcast_to(bind[a],rest.shape).astype(np.float64)
    elif mode=="weighted":
        c=np.einsum("nk,nki->ni",sw.astype(np.float64),bind[si].astype(np.float64))
        c/=np.maximum(sw.sum(1)[:,None],1e-12)
    else:raise ValueError(mode)
    delta=np.einsum("nij,nj->ni",Q-matrices,np.asarray(rest,np.float64)-c)
    return (lbs+delta).astype(np.float32)

def patch_relax(rest,posed,r,tether=.1,iterations=12):
    # Independent corotational surface strain relaxation. Preserve source
    # metric and exact exterior; no collision or ray visibility is used in
    # this optimization, and no vertex is removed.
    sv,det=svd_rotation(r)
    support=band>0
    if float((1-sv[support,-1]).max())<=.02:
        return posed.copy(),{"skip":True}
    all_edges=np.unique(np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1),axis=0)
    selected=support[all_edges].any(1);edges=all_edges[selected]
    unknown=np.flatnonzero(support);remap=np.full(len(rest),-1,int);remap[unknown]=np.arange(len(unknown))
    A,B=edges[:,0],edges[:,1]
    ia,ib=remap[A],remap[B]
    both=(ia>=0)&(ib>=0);onlyA=(ia>=0)&(ib<0);onlyB=(ia<0)&(ib>=0)
    x=np.asarray(posed,np.float64).copy();p=np.asarray(rest,np.float64)
    d=p[A]-p[B];length=np.linalg.norm(d,axis=1)
    # Positive, capped inverse edge weights, independent of contacts.
    scale=float(np.median(np.maximum(length,.001)))
    ew=scale/np.maximum(length,.001)
    deg=np.zeros(len(unknown))
    np.add.at(deg,ia[ia>=0],ew[ia>=0]);np.add.at(deg,ib[ib>=0],ew[ib>=0])
    g=band[unknown]
    lam=deg*(tether+(1-g)**2/(g+.05))
    diag=deg+lam
    # Rotational estimation at every endpoint uses its complete source
    # one-ring, not merely the edges incident to the moving patch.
    near=np.unique(edges);near_map=np.full(len(rest),-1,int);near_map[near]=np.arange(len(near))
    extra=all_edges[(near_map[all_edges]>=0).any(1)]
    u,v=extra[:,0],extra[:,1];iu,iv=near_map[u],near_map[v]
    d2=p[u]-p[v];e2=scale/np.maximum(np.linalg.norm(d2,axis=1),.001)
    exA=near_map[A];exB=near_map[B]
    target=posed[unknown].astype(np.float64)
    def matvec(y):
        out=diag[:,None]*y
        np.add.at(out,ia[both],-ew[both,None]*y[ib[both]])
        np.add.at(out,ib[both],-ew[both,None]*y[ia[both]])
        return out
    def solve(rhs,guess):
        y=guess.copy();rr=rhs-matvec(y);zz=rr/diag[:,None];d=zz.copy()
        rs=np.einsum("ij,ij->j",rr,zz)
        for _ in range(100):
            ad=matvec(d);den=np.einsum("ij,ij->j",d,ad)
            step=np.divide(rs,den,out=np.zeros_like(rs),where=np.abs(den)>1e-30)
            y+=d*step;rr-=ad*step
            if np.max(np.abs(rr))<1e-9:break
            zz=rr/diag[:,None];ns=np.einsum("ij,ij->j",rr,zz)
            beta=np.divide(ns,rs,out=np.zeros_like(ns),where=np.abs(rs)>1e-30)
            d=zz+d*beta;rs=ns
        return y
    for it in range(iterations):
        dx=x[u]-x[v];outer=e2[:,None,None]*dx[:,:,None]*d2[:,None,:]
        cov=np.zeros((len(near),3,3),np.float64)
        np.add.at(cov,iu[iu>=0],outer[iu>=0]);np.add.at(cov,iv[iv>=0],outer[iv>=0])
        U,S,Vh=np.linalg.svd(cov);R=U@Vh
        bad=np.linalg.det(R)<0;U[bad,:,-1]*=-1;R=U@Vh
        vec=.5*ew[:,None]*np.einsum("nij,nj->ni",R[exA]+R[exB],d)
        rhs=lam[:,None]*target
        np.add.at(rhs,ia[ia>=0],vec[ia>=0]);np.add.at(rhs,ib[ib>=0],-vec[ib>=0])
        np.add.at(rhs,ia[onlyA],ew[onlyA,None]*x[B[onlyA]])
        np.add.at(rhs,ib[onlyB],ew[onlyB,None]*x[A[onlyB]])
        y=solve(rhs,x[unknown]);x[unknown]=y
    out=posed.copy();out[unknown]=x[unknown].astype(np.float32)
    assert np.array_equal(out[~support],posed[~support])
    error=np.linalg.norm((x[A]-x[B]),axis=1)-length
    baseline=np.linalg.norm((posed[A]-posed[B]),axis=1)-length
    metrics={"skip":False,"unknown":len(unknown),"edge_l2_old_mm":float(np.sqrt(np.mean(baseline**2))*1000),"edge_l2_new_mm":float(np.sqrt(np.mean(error**2))*1000),
             "max_delta_mm":float(np.linalg.norm(out-posed,axis=1).max()*1000)}
    return out,metrics

def virtual_scapula(rest,posed,bind,j,r,share=.333,transfer=1.,mask="broad"):
    # Anatomy-inspired split of shoulder control contribution only.
    # Actual GH, elbow, wrist and clavicle positions/rotations unchanged.
    # Treat scapular upward motion as a virtual frame about the matched GH
    # pivot. Preserve upper-arm axial rotation on the humerus, not scapula.
    sv,_=svd_rotation(r)
    support=band>0
    loss=1-sv[:,-1]
    if float(loss[support].max())<=.02:
        return posed.copy(),0.
    u=unit(bind[e]-bind[a]);fromdir=unit(r[sh]@u);todir=unit(r[a]@u)
    axis=np.cross(fromdir,todir)
    ang=degree(fromdir,todir)
    if np.linalg.norm(axis)<1e-9:return posed.copy(),0.
    axis=unit(axis);theta=np.deg2rad(ang*share)
    K=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
    Rpart=np.eye(3)+np.sin(theta)*K+(1-np.cos(theta))*K@K
    Rsc=Rpart@r[sh]
    oldshoulder=(rest-bind[sh])@r[sh].T+j[sh]
    sc=(rest-bind[a])@Rsc.T+j[a]
    if mask=="broad":g=band
    elif mask=="contraction":g=band*smooth(.02,.20,loss)
    elif mask=="C":g=band*alpha
    else:raise ValueError(mask)
    weight=influence(C,[sh])*g*transfer
    out=posed.copy();active=weight>0
    out[active]=posed[active]+(sc[active]-oldshoulder[active])*weight[active,None]
    assert np.array_equal(out[~active],posed[~active])
    return out,ang*share

def scap_context(bind,j,r,share=1/3):
    sv,_=svd_rotation(r);loss=1-sv[:,-1];support=band>0
    if float(loss[support].max())<=.02:
        return None,np.zeros(len(raw),np.float64)
    u=unit(bind[e]-bind[a]);fromdir=unit(r[sh]@u);todir=unit(r[a]@u)
    axis=unit(np.cross(fromdir,todir));theta=np.deg2rad(degree(fromdir,todir)*share)
    K=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
    Rpart=np.eye(3)+np.sin(theta)*K+(1-np.cos(theta))*K@K
    return Rpart@r[sh],influence(C,[sh])*band
def scap_layer_points(pts,base,bind,j,r,Rsc,weight):
    if Rsc is None:return base
    old=(pts-bind[sh])@r[sh].T+j[sh]
    target=(pts-bind[a])@Rsc.T+j[a]
    out=base.copy();active=weight>0
    out[active]=base[active]+(target[active]-old[active])*weight[active,None]
    return out
def scap_normal_vector(v,base,r,Rsc,weight,idx,sw):
    if Rsc is None:return base
    # Actual corresponding split linear normal transform, then normalize.
    raw_norm=np.zeros_like(v)
    for k in range(4):
        raw_norm+=sw[:,k,None]*np.einsum("nij,nj->ni",r[idx[:,k]],v)
    raw_norm=raw_norm+weight[:,None]*(v@Rsc.T-v@r[sh].T)
    out=base.copy();active=weight>0
    out[active]=(raw_norm[active]/np.maximum(np.linalg.norm(raw_norm[active],axis=1,keepdims=True),1e-8)).astype(np.float32)
    return out

def cause_report():
    u=unit(J[e]-J[a])
    progress=((raw-J[a])@u)/np.linalg.norm(J[e]-J[a])
    swing_ids=[sh,a,e,sp,names.index("neck"),h]
    target_faces=(w[tri]>0).any(1)
    for label in ("athletic","heavy"):
        state=profiles[label];cases,bind=get_variants(state)
        old,new,j,r,p,rr,rest,view=study_inputs(model,C,D,ep,state,scene)
        # Exact local broadphase selection across all right-arm affected geometry.
        allpos=[old,*[x[0] for x in cases.values()]]
        cloud=np.concatenate([p[tri[target_faces]].reshape(-1,3) for p in allpos])
        lo=cloud.min(0)-.01;hi=cloud.max(0)+.01
        sel=np.logical_or.reduce([((p[tri].max(1)>=lo)&(p[tri].min(1)<=hi)).all(1) for p in allpos])
        idx=np.flatnonzero(sel);tt=tri[sel];affected=target_faces[sel]
        related=lambda pairs:{(i,j) for i,j in pairs if affected[i] or affected[j]}
        low=related(strict_skin_pairs(old,tt))
        nom=related(strict_skin_pairs(new,tt))
        faces=np.unique([idx[i] for p in nom for i in p]);verts=np.unique(tri[faces])
        sv0,det0=svd_rotation(r);sv,det=svd_rotation(rr)
        mixed=(fullw[:,a]>.01)&(fullw[:,a]<.99)&(w>0)&C["masks"]["skin"]
        avgweights=fullw[verts][:,swing_ids].mean(0)
        print(label,"base related",len(low),"nominal",len(nom),"crossing faces/vertices",len(faces),len(verts),"raw bbox mm",np.round(raw[verts].min(0)*1000,2).tolist(),np.round(raw[verts].max(0)*1000,2).tolist(),
              "arm progress [min,p5,p50,p95,max]",np.round(np.percentile(progress[verts],[0,5,50,95,100]),4).tolist(),"dominant weights",dict(Counter(names[k] for k in si[verts,np.argmax(sw[verts],axis=1)])),
              "fullweights mean shoulder/arm/elbow/spine3/neck/hand",np.round(avgweights,4).tolist(),flush=True)
        for group,ii in [("crossings",verts),("all mixed arm",np.flatnonzero(mixed)),("all active",np.flatnonzero(w>0))]:
            print(label,group,"min singular value lower→raised",np.round(np.percentile(sv0[ii,-1],[0,5,50,95,100]),4).tolist(),np.round(np.percentile(sv[ii,-1],[0,5,50,95,100]),4).tolist(),
                  "det raised",np.round(np.percentile(det[ii],[0,5,50,95,100]),4).tolist(),
                  "raise field mm",np.round(np.percentile(np.linalg.norm(D["correctives"]["raise_arm_r"][ii],axis=1)*1000,[0,50,95,100]),3).tolist(),flush=True)
        ar0=area_ratio(rest,old);ar=area_ratio(rest,new)
        print(label,"crossing face rest→lower/raised area ratios",np.round(np.percentile(ar0[faces],[0,5,50,95,100]),4).tolist(),np.round(np.percentile(ar[faces],[0,5,50,95,100]),4).tolist(),flush=True)
        for key,(pos,rs,jt,rt) in cases.items():
            pairs=related(strict_skin_pairs(pos,tt))
            changedfaces=np.unique([idx[i] for pair in pairs for i in pair]) if pairs else np.array([],int)
            delta=np.linalg.norm(pos-new,axis=1)*1000
            print(label,key,len(pairs),"new-vs-nom",len(pairs-nom),"removed",len(nom-pairs),"wrist above crown",float((jt[h,1]-pos[C["masks"]["head"],1].max())*1000),
                  "max delta",float(delta.max()),"progress of crosses",np.round(np.percentile(progress[np.unique(tri[changedfaces])],[0,50,100]),4).tolist() if len(changedfaces) else None,flush=True)


def candidate_report():
    for label in ("athletic","heavy"):
        old,new,j,r,p,rr,rest,view=study_inputs(model,C,D,ep,profiles[label],scene)
        bind=view["joint_bind"];dq0=dqs(rest,bind,j,r);dq=dqs(rest,bind,p,rr)
        candidates={};lower={}
        for k,g in masks(rr).items():
            candidates["DQ-"+k]=blend_variant(new,dq,g);lower["DQ-"+k]=blend_variant(old,dq0,masks(r)[k])
        for mode in ("GH","weighted"):
            q0=polar_anchor(rest,bind,j,r,old,mode);q=polar_anchor(rest,bind,p,rr,new,mode)
            for k in ("contraction-prox","C-contraction-prox","light-contraction-prox"):
                name="polar-"+mode+"-"+k
                candidates[name]=blend_variant(new,q,masks(rr)[k]);lower[name]=blend_variant(old,q0,masks(r)[k])
        for t in (.02,.1,.3,1.):
            q,met=patch_relax(rest,new,rr,t,12)
            name="ARAP-"+str(t);candidates[name]=q;lower[name]=patch_relax(rest,old,r,t,12)[0]
            print(label,name,met,flush=True)
        for k in ((.25,1.,"broad"),(1/3,1.,"broad"),(.4,1.,"broad"),(1/3,.5,"broad"),(1/3,1.,"contraction"),(1/3,1.,"C")):
            q,ang=virtual_scapula(rest,new,bind,p,rr,*k)
            name="virtual-scap-"+str(k);candidates[name]=q;lower[name]=virtual_scapula(rest,old,bind,j,r,*k)[0]
            print(label,name,"virtual angle deg",ang,flush=True)
        target_faces=(w[tri]>0).any(1)
        allpos=[old,new,*candidates.values(),*lower.values()]
        cloud=np.concatenate([x[tri[target_faces]].reshape(-1,3) for x in allpos])
        lo=cloud.min(0)-.01;hi=cloud.max(0)+.01
        sel=np.logical_or.reduce([((x[tri].max(1)>=lo)&(x[tri].min(1)<=hi)).all(1) for x in allpos])
        tt=tri[sel];af=target_faces[sel];related=lambda pairs:{(i,j) for i,j in pairs if af[i] or af[j]}
        nom=related(strict_skin_pairs(new,tt));low=related(strict_skin_pairs(old,tt))
        print(label,"nominal right contact",len(nom),"lower",len(low),flush=True)
        for key,x in candidates.items():
            pp=related(strict_skin_pairs(x,tt))
            low_exact=np.array_equal(lower[key],old)
            ll=low if low_exact else related(strict_skin_pairs(lower[key],tt))
            assert np.array_equal(x[band==0],new[band==0])
            print(label,key,"lower exact",low_exact,"lower contacts",len(ll),"overhead contacts",len(pp),
                  "new vs nominal",len(pp-nom),"removed",len(nom-pp),
                  "max posed delta mm",float(np.linalg.norm(x-new,axis=1).max()*1000),flush=True)


def cloth_report():
    from copy import deepcopy
    from unittest.mock import patch
    from lib import character,plant
    from lib.collide import source_gaps,body_surface,covered_poke_count,spine_polyline
    from test_cloth_collision import _assert_outside_body,_assert_layers,_collision_normals
    from diagnose_business_sleeve import source_edges,shortest_track,arm_chain,arm_progress,skin_group,track_mm,widths_mm,SECTION_TARGETS,SECTION_HALF_WIDTH,ROOT_LIMIT,CUFF_LIMIT
    original_build=character.build_wardrobe
    def fixed_pattern(view,rest,wardrobe):return original_build(C,rest,wardrobe)

    import test_cloth_collision as gate
    orig_skin=character.linear_blend_skin;orig_layer=character.skin_layer;orig_norm=character.skin_normals;orig_collision=character.resolve_garment_collisions
    def evaluate(state,raised,virtual=False,outfit="sport_set"):
        actor,_,_=actor_endpoints(C,ep,state);b=actor_arm_binds(C,actor)["B-shoulder"];view={**D,"joint_bind":b}
        sc=deepcopy(scene)
        sc["character"].update(morphs=state,outfit=outfit,wardrobe={"sleeve_length":1.},hair="none",beard="none")
        sc["animation"]["clip"]="reach"
        sc["wind"]={"direction_deg":40,"strength":0,"gust":0,"turbulence":0};sc["weather"]={"rain_intensity":0,"wetness":0}
        ctx={};layers=[]
        def run(view,pose):
            p,r,ll,ex=overhead_pose(C,view,pose) if raised else fixed_actor_pose(C,view,pose)
            Rsc,weight=scap_context(b,p,r) if virtual else (None,np.zeros(len(raw)))
            ctx.update(j=p,r=r,Rsc=Rsc,weight=weight)
            return p,r,ll,ex
        def body_skin(pts,bind,idx,sw0,j,r):
            out=orig_skin(pts,bind,idx,sw0,j,r)
            if len(pts)==len(raw) and np.array_equal(idx,si):
                return scap_layer_points(pts,out,b,j,r,ctx["Rsc"],ctx["weight"])
            return out
        def layer_skin(layer,bind,j,r):
            out=orig_layer(layer,bind,j,r);ss=layer.get("sources")
            if ss is None or len(ss)!=len(out) or ctx["Rsc"] is None:return out
            ss=np.asarray(ss,int)
            if not np.array_equal(layer["skin_index"],si[ss]) or not np.array_equal(layer["skin_weight"],sw[ss]):
                return out
            weight=ctx["weight"][ss]
            layers.append((layer["name"],int((weight>0).sum())))
            return scap_layer_points(layer["positions"],out,b,j,r,ctx["Rsc"],weight)
        def nrm(v,idx,sw0,r):
            out=orig_norm(v,idx,sw0,r)
            return scap_normal_vector(v,out,r,ctx["Rsc"],ctx["weight"],idx,sw0) if len(v)==len(raw) else out
        def capture(body,normal,skin,layers,joints,joint_names):
            ctx["collision_normal"]=normal.copy()
            return orig_collision(body,normal,skin,layers,joints,joint_names)
        with patch.object(character,"_ASSET",view),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}),patch.object(character,"solve_pose",run),patch.object(character,"build_wardrobe",fixed_pattern),patch.object(character,"linear_blend_skin",body_skin),patch.object(character,"skin_layer",layer_skin),patch.object(character,"skin_normals",nrm),patch.object(character,"resolve_garment_collisions",capture):
            ev=character.evaluate_character(sc,.36)
        ev["_actual_collision_normals"]=ctx["collision_normal"]
        ev["_virtual_layers"]=layers
        return ev
    def report(ev):
        co=ev["_actual_collision_normals"];L={l["name"]:l for l in ev["layers"]}
        gaps={k:round(float(source_gaps(l["posed"],ev["body"],co,l["sources"]).min()*1000),5)
              for k,l in L.items() if l.get("sources") is not None and len(l["sources"])==len(l["posed"])}
        with patch.object(gate,"_collision_normals",lambda ev:ev["_actual_collision_normals"]):
            try:_assert_outside_body(ev);body="PASS"
            except AssertionError as e:body="FAIL "+str(e)
            try:_assert_layers(ev);layers="PASS"
            except AssertionError as e:layers="FAIL "+str(e)
        return gaps,body,layers
    def top(e):
        t=next(l for l in e["layers"] if l["name"]=="top")
        return {**t,"rest":t["positions"],"final":t["posed"],"positions_by_id":{int(v):i for i,v in enumerate(t["sources"])}}
    def fixed_arm_section(t):
        ids=t["sources"];aw,hw,_=skin_group(C,"right");eligible=ids[(aw[ids]>=.5)&(hw[ids]<.5)]
        progress=arm_progress(C["positions"][eligible],arm_chain(J,names,"right"))
        return eligible,progress
    def fixed_widths(ev):
        t=top(ev);eligible,progress=fixed_arm_section(t);chain=arm_chain(ev["joints"],names,"right")
        return {str(f):widths_mm(t["final"][[t["positions_by_id"][int(v)] for v in eligible[np.abs(progress-f)<=SECTION_HALF_WIDTH]]],chain,f) for f in SECTION_TARGETS}
    def material_tracks(c,d):
        aa,bb=top(c),top(d)
        if not np.array_equal(aa["sources"],bb["sources"]) or not np.array_equal(aa["indices"],bb["indices"]):return "SOURCE FAIL"
        print("rest source positions exact",np.array_equal(aa["rest"],bb["rest"]),flush=True)
        eligible,progress=fixed_arm_section(aa);ids=set(eligible.tolist());edges=[(i,j) for i,j in source_edges(aa) if i in ids and j in ids]
        roots=eligible[progress<=ROOT_LIMIT];cuffs=eligible[(progress>=CUFF_LIMIT)&(progress<=1)]
        ref_path=shortest_track(edges,aa,roots,cuffs)
        paths={"shortest":ref_path}
        # Stable angular sectors of the neutral arm. This does not define a
        # sewn seam; it is a set of distinct material paths, fixed before pose.
        chain=arm_chain(J,names,"right");arms=C["positions"][eligible].astype(np.float64)
        v=np.diff(chain,axis=0);lens=np.linalg.norm(v,axis=1)
        uv=v/lens[:,None];pp=[];dd=[]
        for i in (0,1):
            t=np.clip((arms-chain[i])@uv[i],0,lens[i]);near=chain[i]+t[:,None]*uv[i]
            pp.append(arms-near);dd.append(np.sum((arms-near)**2,axis=1))
        segment=np.where(dd[0]<=dd[1],0,1)
        radial=np.where(segment[:,None]==0,pp[0],pp[1])
        vertical=np.array([0.,0.,1.]);tangent=uv[segment]
        front=vertical-(tangent@vertical)[:,None]*tangent;front/=np.maximum(np.linalg.norm(front,axis=1,keepdims=True),1e-9)
        side=np.cross(tangent,front)
        angle=np.arctan2(np.einsum("ij,ij->i",radial,side),np.einsum("ij,ij->i",radial,front))
        for k,phase in enumerate((0,np.pi/2,np.pi,3*np.pi/2)):
            delta=np.abs((angle-phase+np.pi)%(2*np.pi)-np.pi)
            ok=delta<=np.deg2rad(65)
            rr=eligible[ok&(progress<=ROOT_LIMIT)];cc=eligible[ok&(progress>=CUFF_LIMIT)&(progress<=1)]
            pool=set(eligible[ok].tolist())
            p=shortest_track([e for e in edges if e[0] in pool and e[1] in pool],aa,rr,cc)
            if p:paths[str(k)]=p
        result={}
        for k,path in paths.items():
            if not path:continue
            ia=[aa["positions_by_id"][int(v)] for v in path];ib=[bb["positions_by_id"][int(v)] for v in path]
            result[k]=[round(track_mm(x[key][ii]),6) for x,ii in [(aa,ia),(bb,ib)] for key in ["rest","final"]]
        ii=np.asarray([[aa["positions_by_id"][i],aa["positions_by_id"][j]] for i,j in edges])
        restlen=np.linalg.norm(aa["rest"][ii[:,0]]-aa["rest"][ii[:,1]],axis=1)
        # Indices/source order exact.
        old=np.linalg.norm(aa["final"][ii[:,0]]-aa["final"][ii[:,1]],axis=1)/np.maximum(restlen,1e-9)
        new=np.linalg.norm(bb["final"][ii[:,0]]-bb["final"][ii[:,1]],axis=1)/np.maximum(restlen,1e-9)
        print("sleeve edge ratio rest→old/overhead [min,p5,p50,p95,max]",np.round(np.percentile(old,[0,5,50,95,100]),4).tolist(),np.round(np.percentile(new,[0,5,50,95,100]),4).tolist(),flush=True)
        return result

    for label,state in profiles.items():
        c=evaluate(state,False);d=evaluate(state,True);s=evaluate(state,True,True)
        assert np.array_equal(d["rest"],s["rest"])
        assert np.array_equal(d["body"][band==0],s["body"][band==0])
        assert np.array_equal(d["joints"],s["joints"])
        paird=strict_skin_pairs(d["body"],tri);pairs=strict_skin_pairs(s["body"],tri)
        arms=lambda pairs:{(i,j) for i,j in pairs if labels[i].endswith("_arm") or labels[j].endswith("_arm")}
        print("VIRTUAL SPORT",label,"nominal full/arm",len(paird),len(arms(paird)),"virtual full/arm",len(pairs),len(arms(pairs)),"new",len(pairs-paird),"removed",len(paird-pairs),
              "actual layer support",s["_virtual_layers"],"lower/nom/virtual gates",report(c),report(d),report(s),"lower→virtual tracks",material_tracks(c,s),
              "nom widths",fixed_widths(d),"virtual width",fixed_widths(s),flush=True)
    for label in ("athletic","heavy"):
        c=evaluate(profiles[label],False,outfit="business_suit");d=evaluate(profiles[label],True,outfit="business_suit");s=evaluate(profiles[label],True,True,outfit="business_suit")
        print("VIRTUAL BUSINESS",label,"layer support",s["_virtual_layers"],"lower/nom/virtual",report(c),report(d),report(s),"lower→virtual tracks",material_tracks(c,s),"nom widths",fixed_widths(d),"virtual widths",fixed_widths(s),flush=True)


def residual_report():
    for label in ("athletic","heavy"):
        old,new,j,r,p,rr,rest,view=study_inputs(model,C,D,ep,profiles[label],scene)
        q,theta=virtual_scapula(rest,new,view["joint_bind"],p,rr,1/3,1.,"broad")
        pairs=strict_skin_pairs(q,tri)
        arms={(i,k) for i,k in pairs if labels[i].endswith("_arm") or labels[k].endswith("_arm")}
        if not arms:continue
        faces=np.unique(list(arms));verts=np.unique(tri[faces])
        ww=influence(C,[sh])*band
        print(label,"virtual residual",len(arms),"raw xyz bbox",np.round(raw[verts].min(0)*1000,2).tolist(),np.round(raw[verts].max(0)*1000,2).tolist(),
              "progress",np.round(np.percentile(progress[verts],[0,5,50,95,100]),4).tolist(),
              "band",np.round(np.percentile(band[verts],[0,5,50,95,100]),4).tolist(),
              "transfer weight",np.round(np.percentile(ww[verts],[0,5,50,95,100]),4).tolist(),
              "source mix",np.round(fullw[verts][:,[sh,a,sp]].mean(0),4).tolist(),
              "post-candidate area ratio p5/50/95/max",np.round(np.percentile(area_ratio(rest,q)[faces],[5,50,95,100]),4).tolist(),flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights",type=Path,required=True)
    parser.add_argument("--asset-dir",type=Path,required=True)
    parser.add_argument("--only",choices=("cause","candidates","cloth","residual"),default=None)
    args=parser.parse_args()
    old=load_gnm_asset(args.asset_dir);model=_load_gnm(args.weights)
    source,_,_=prepare_poisson_candidate(model,old)
    corrected,_,meta=prepare_raise_arm_candidate(model,source)
    print("independent D corrective hash",meta["sha256_le_f32"],flush=True)
    configure_study(model,source,corrected)
    if args.only in (None,"cause"):cause_report()
    if args.only in (None,"candidates"):candidate_report()
    if args.only in (None,"cloth"):cloth_report()
    if args.only in (None,"residual"):residual_report()
    print("HOLD: actual shoulder swing has measured skin and material failures. No candidate is a production fix.")

if __name__=="__main__":
    main()
