"""Independent actual overhead reach fixture on the C/B/D research views.

Only the right shoulder/arm/elbow/wrist subgroup receives explicit matrices.
No runtime or rest source changes. This is a static diagnostic, not a new
legacy clip, learned scapular rig, or anatomical/visual pass.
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
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.lbs import linear_blend_skin
from lib import character,plant
from export_gnm import _load_gnm
from diagnose_arm_source_protection import arm_weight,prepare_poisson_candidate
from diagnose_arm_raise_corrective import prepare_raise_arm_candidate
from diagnose_actor_arm_binding import (source_endpoints,actor_endpoints,actor_arm_binds,fixed_actor_pose,
    pose_fixture,profile_states,arm_ids,influence,unit,degree,transport_frame)
from arm_source_contact import strict_skin_pairs,face_categories

T=.36
THETA=135.
PLANE=40.
TRANSPORT_TWIST=105.


def rotation(axis,deg):
    x=unit(np.asarray(axis,np.float64));t=np.deg2rad(deg)
    K=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]])
    return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K


def to_euler(matrix):
    y=np.arcsin(np.clip(-matrix[2,0],-1,1))
    if abs(np.cos(y))>1e-8:
        return [np.arctan2(matrix[2,1],matrix[2,2]),y,np.arctan2(matrix[1,0],matrix[0,0])]
    return [np.arctan2(-matrix[1,2],matrix[1,1]),y,0.]


def right_ids(source):
    names=source["manifest"]["jointNames"]
    return tuple(names.index(k) for k in ("right_shoulder","right_arm","right_elbow","right_hand","spine_3"))


def target_matrix(source,bind,theta=THETA,plane=PLANE,twist=TRANSPORT_TWIST):
    _,a,e,_,_=right_ids(source)
    th,ph=np.deg2rad([theta,plane])
    target=np.array([-np.sin(th)*np.cos(ph),-np.cos(th),np.sin(th)*np.sin(ph)])
    swing=transport_frame(np.eye(3),bind[e]-bind[a],target)
    return rotation(target,twist)@swing,target


def clavicle_proxy(source,bind,elevation=4.,retraction=10.,posterior_twist=25.):
    """Modest proxy increments, NOT a real clavicle/scapula model.

    Reference bone-pin data motivate small elevation, retraction and axial
    posterior rotation. Do not apply the larger true scapulothoracic
    upward rotation directly to this clavicle-like control.
    """
    sh,a,_,_,_=right_ids(source)
    v=bind[a]-bind[sh]
    R=rotation([0,0,1],-elevation)@rotation([0,1,0],-retraction)
    return rotation(R@v,posterior_twist)@R


def overhead_pose(source,view,pose,theta=THETA,plane=PLANE,twist=TRANSPORT_TWIST,
                  clav_elev=4.,clav_retract=10.,clav_roll=25.,fore_twist=0.,hand_twist=0.):
    j,r,local,extras=fixed_actor_pose(source,view,pose)
    bind=view["joint_bind"];sh,a,e,h,sp=right_ids(source)
    names=source["manifest"]["jointNames"]
    right=arm_ids(names,"right")
    Rsh=clavicle_proxy(source,bind,clav_elev,clav_retract,clav_roll)
    Rarm,_=target_matrix(source,bind,theta,plane,twist)
    rr=r.copy();pp=j.copy();local=local.copy()
    for i in right:
        parent=int(source["joint_parent"][i])
        if i==sh:
            local_r=rr[parent].T@r[sp]@Rsh
        elif i==a:
            local_r=rr[parent].T@r[sp]@Rarm
        elif i==e:
            # Neutral elbow bend is retained; optional experimental axial
            # forearm motion does not change the elbow/hand translation.
            local_r=rotation(bind[h]-bind[e],fore_twist)
        elif i==h:
            local_r=rotation(bind[h]-bind[e],hand_twist)@(r[parent].T@r[i])
        else:
            local_r=r[parent].T@r[i]
        rr[i]=rr[parent]@local_r
        pp[i]=pp[parent]+rr[parent]@(bind[i]-bind[parent])
        local[i]=to_euler(local_r)
    outside=np.ones(len(bind),bool);outside[right]=False
    assert np.array_equal(pp[outside],j[outside]) and np.array_equal(rr[outside],r[outside])
    # Preserve legacy lower-pose corrective coefficients exactly: this
    # isolates pose geometry, not a fabricated high-elevation muscle model.
    return pp,rr,local,extras


def signed_angle(u,v,axis):
    u=unit(u-axis*(u@axis));v=unit(v-axis*(v@axis))
    return float(np.rad2deg(np.arctan2(np.cross(u,v)@axis,u@v)))


def study_inputs(model,source,D,endpoints,state,scene,**parameters):
    actor,_,_=actor_endpoints(source,endpoints,state)
    bind=actor_arm_binds(source,actor)["B-shoulder"]
    view={**D,"joint_bind":bind}
    j,r,_,ex=fixed_actor_pose(source,view,pose_fixture(scene))
    rest=apply_morphs(view,state,ex)
    old=linear_blend_skin(rest,bind,source["skin_index"],source["skin_weight"],j,r)
    p,rr,_,ee=overhead_pose(source,view,pose_fixture(scene),**parameters)
    assert ex==ee
    new=linear_blend_skin(rest,bind,source["skin_index"],source["skin_weight"],p,rr)
    w=influence(source,arm_ids(source["manifest"]["jointNames"],"right"))
    assert np.array_equal(old[w==0],new[w==0])
    return old,new,j,r,p,rr,rest,view


def geometry_report(model,source,D,endpoints,**parameters):
    scene,profiles=profile_states()
    tri=source["parts"]["skin"].reshape(-1,3);labels=face_categories(source,tri)
    sh,a,e,h,sp=right_ids(source);names=source["manifest"]["jointNames"];hm=source["masks"]["head"]
    thumb=names.index("right_hand_thumb_1");middle=names.index("right_hand_middle_1")
    alpha,_=arm_weight(model,source);w=influence(source,arm_ids(names,"right"))
    face=np.logical_or.reduce([np.asarray(model.vertex_group_mask(g),bool) for g in model.vertex_group_names if "_region" in g or g=="hockey_mask"])
    groups=[face,*(np.asarray(model.vertex_group_mask(g),bool) for g in ("eyes","ears","feet_bases"))]
    edges=np.unique(np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1),axis=0)
    source_seam=(alpha[edges]>0).any(1)&~(alpha[edges]>0).all(1)&(w[edges]>0).any(1)
    right_seam=(w[edges]>0).any(1)&~(w[edges]>0).all(1)
    shared=(w[edges]>0).any(1)&~(w[edges]>.999).all(1)
    def arm(pairs):return {(i,j) for i,j in pairs if labels[i].endswith("_arm") or labels[j].endswith("_arm")}
    def ratio(rest,p,sel):
        ed=edges[sel];q=np.linalg.norm(p[ed[:,0]]-p[ed[:,1]],axis=1)/np.maximum(np.linalg.norm(rest[ed[:,0]]-rest[ed[:,1]],axis=1),1e-9)
        return np.round(np.percentile(q,[0,5,50,95,100]),4).tolist(),int((q<.5).sum()),int((q>1.5).sum())
    for label,state in profiles.items():
        old,p,j,r,nj,nr,rest,view=study_inputs(model,source,D,endpoints,state,scene,**parameters)
        for g in groups:
            assert np.array_equal(old[g],p[g])
        po=strict_skin_pairs(old,tri);pn=strict_skin_pairs(p,tri)
        delta=np.linalg.norm(p-old,axis=1)*1000
        bind=view["joint_bind"]
        ids=[sh,a,e,h]
        u=(nj[e]-nj[a])@nr[sp];v=(nj[h]-nj[e])@nr[sp]
        hd=unit((nj[middle]-nj[h])@nr[sp]);tv=(nj[thumb]-nj[h])@nr[sp]
        print(label,"full lower/overhead",len(po),len(pn),"arm",len(arm(po)),len(arm(pn)),
              "new/removed",len(pn-po),len(po-pn),"new family",dict(Counter(tuple(sorted((labels[i],labels[k]))) for i,k in pn-po)),
              "bone lengths bind/lower/overhead mm",*[np.round(np.linalg.norm(np.diff(x[ids],axis=0),axis=1)*1000,5).tolist() for x in (bind,j,nj)],
              "actual humeral elevation",degree(u,np.array([0.,-1.,0.])),"elbow bend",degree(u,v),
              "wrist above GH/crown mm",float((nj[h,1]-nj[a,1])*1000),float((nj[h,1]-p[hm,1].max())*1000),
              "thumb-up angular error",signed_angle(tv,np.array([0.,1.,0.]),hd),
              "movement outside C arm mask / broad head-neck max mm",float(delta[alpha==0].max()),float(delta[hm].max()),flush=True)
        print("source seam rest→lower/overhead",ratio(rest,old,source_seam),ratio(rest,p,source_seam),
              "right influence seam",ratio(rest,old,right_seam),ratio(rest,p,right_seam),
              "shared",ratio(rest,old,shared),ratio(rest,p,shared),flush=True)


def cloth_report(source,D,endpoints,**parameters):
    from lib.collide import source_gaps
    from test_cloth_collision import _assert_outside_body,_assert_layers,_collision_normals
    from diagnose_business_sleeve import (source_edges,shortest_track,arm_chain,arm_progress,skin_group,track_mm,
        widths_mm,SECTION_TARGETS,SECTION_HALF_WIDTH,ROOT_LIMIT,CUFF_LIMIT)
    scene,profiles=profile_states();J=source["joint_bind"];names=source["manifest"]["jointNames"]
    original_build=character.build_wardrobe
    w=influence(source,arm_ids(names,"right"))
    def fixed_pattern(view,rest,wardrobe):return original_build(source,rest,wardrobe)
    def evaluate(state,raised,outfit="sport_set"):
        actor,_,_=actor_endpoints(source,endpoints,state)
        view={**D,"joint_bind":actor_arm_binds(source,actor)["B-shoulder"]}
        sc=deepcopy(scene)
        sc["character"].update(morphs=state,outfit=outfit,wardrobe={"sleeve_length":1.},hair="none",beard="none")
        sc["animation"]["clip"]="reach"
        sc["wind"]={"direction_deg":40,"strength":0,"gust":0,"turbulence":0}
        sc["weather"]={"rain_intensity":0,"wetness":0}
        def run(view,pose):
            return overhead_pose(source,view,pose,**parameters) if raised else fixed_actor_pose(source,view,pose)
        with patch.object(character,"_ASSET",view),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}),patch.object(character,"solve_pose",run),patch.object(character,"build_wardrobe",fixed_pattern):
            return character.evaluate_character(sc,T)
    def report(ev):
        co=_collision_normals(ev);layers={l["name"]:l for l in ev["layers"]}
        gaps={k:float(source_gaps(l["posed"],ev["body"],co,l["sources"]).min()*1000)
              for k,l in layers.items() if l.get("sources") is not None and len(l["sources"])==len(l["posed"])}
        try:_assert_outside_body(ev);body="PASS"
        except AssertionError as e:body="FAIL "+str(e)
        try:_assert_layers(ev);layer="PASS"
        except AssertionError as e:layer="FAIL "+str(e)
        return gaps,body,layer
    def top(ev):
        t=next(l for l in ev["layers"] if l["name"]=="top")
        return {**t,"rest":t["positions"],"final":t["posed"],"positions_by_id":{int(v):i for i,v in enumerate(t["sources"])}}
    def arm_section(t):
        ids=t["sources"];aw,hw,_=skin_group(source,"right");eligible=ids[(aw[ids]>=.5)&(hw[ids]<.5)]
        progress=arm_progress(source["positions"][eligible],arm_chain(J,names,"right"))
        return eligible,progress
    def widths(ev):
        t=top(ev);eligible,progress=arm_section(t);chain=arm_chain(ev["joints"],names,"right")
        return {str(f):widths_mm(t["final"][[t["positions_by_id"][int(v)] for v in eligible[np.abs(progress-f)<=SECTION_HALF_WIDTH]]],chain,f) for f in SECTION_TARGETS}
    def tracks(c,d):
        aa,bb=top(c),top(d)
        assert np.array_equal(aa["sources"],bb["sources"]) and np.array_equal(aa["indices"],bb["indices"])
        assert np.array_equal(aa["rest"],bb["rest"])
        eligible,progress=arm_section(aa);ids=set(eligible.tolist())
        edges=[(i,j) for i,j in source_edges(aa) if i in ids and j in ids]
        roots=eligible[progress<=ROOT_LIMIT];cuffs=eligible[(progress>=CUFF_LIMIT)&(progress<=1)]
        paths={"shortest":shortest_track(edges,aa,roots,cuffs)}
        # Four fixed source angular sectors. These are material path proxies,
        # not literal tailored seam measurements.
        chain=arm_chain(J,names,"right");arms=source["positions"][eligible].astype(np.float64)
        v=np.diff(chain,axis=0);lens=np.linalg.norm(v,axis=1);uv=v/lens[:,None];pp=[];dd=[]
        for i in (0,1):
            t=np.clip((arms-chain[i])@uv[i],0,lens[i]);near=chain[i]+t[:,None]*uv[i]
            pp.append(arms-near);dd.append(np.sum((arms-near)**2,axis=1))
        seg=np.where(dd[0]<=dd[1],0,1);radial=np.where(seg[:,None]==0,pp[0],pp[1]);tangent=uv[seg]
        z=np.array([0.,0.,1.]);front=z-(tangent@z)[:,None]*tangent
        front/=np.maximum(np.linalg.norm(front,axis=1,keepdims=True),1e-9)
        angle=np.arctan2(np.einsum("ij,ij->i",radial,np.cross(tangent,front)),np.einsum("ij,ij->i",radial,front))
        for k,phase in enumerate((0,np.pi/2,np.pi,3*np.pi/2)):
            ok=np.abs((angle-phase+np.pi)%(2*np.pi)-np.pi)<=np.deg2rad(65)
            rr=eligible[ok&(progress<=ROOT_LIMIT)];cc=eligible[ok&(progress>=CUFF_LIMIT)&(progress<=1)]
            pool=set(eligible[ok].tolist())
            path=shortest_track([edge for edge in edges if edge[0] in pool and edge[1] in pool],aa,rr,cc)
            if path:paths[str(k)]=path
        result={}
        for k,path in paths.items():
            if not path:continue
            ia=[aa["positions_by_id"][int(v)] for v in path];ib=[bb["positions_by_id"][int(v)] for v in path]
            result[k]=[track_mm(x[key][ii]) for x,ii in ((aa,ia),(bb,ib)) for key in ("rest","final")]
        ii=np.asarray([[aa["positions_by_id"][i],aa["positions_by_id"][j]] for i,j in edges])
        restlen=np.maximum(np.linalg.norm(aa["rest"][ii[:,0]]-aa["rest"][ii[:,1]],axis=1),1e-9)
        old=np.linalg.norm(aa["final"][ii[:,0]]-aa["final"][ii[:,1]],axis=1)/restlen
        new=np.linalg.norm(bb["final"][ii[:,0]]-bb["final"][ii[:,1]],axis=1)/restlen
        return result,np.percentile(old,[0,5,50,95,100]).tolist(),np.percentile(new,[0,5,50,95,100]).tolist()
    for label,state in profiles.items():
        c=evaluate(state,False);d=evaluate(state,True)
        assert np.array_equal(c["body"][w==0],d["body"][w==0])
        assert np.array_equal(c["rest"],d["rest"])
        print("SPORT",label,"lower",report(c),"overhead",report(d),"tracks/edge strain",tracks(c,d),
              "width lower/overhead",widths(c),widths(d),flush=True)
    for label in ("athletic","heavy"):
        c=evaluate(profiles[label],False,"business_suit");d=evaluate(profiles[label],True,"business_suit")
        print("BUSINESS",label,"lower",report(c),"overhead",report(d),"tracks/edge strain",tracks(c,d),
              "width lower/overhead",widths(c),widths(d),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights",type=Path,required=True)
    parser.add_argument("--asset-dir",type=Path,required=True)
    parser.add_argument("--only",choices=("geometry","cloth"),default=None)
    parser.add_argument("--upper-twist",type=float,default=TRANSPORT_TWIST)
    parser.add_argument("--fore-twist",type=float,default=0.)
    parser.add_argument("--hand-twist",type=float,default=0.)
    args=parser.parse_args()
    old=load_gnm_asset(args.asset_dir);model=_load_gnm(args.weights)
    source,_,_=prepare_poisson_candidate(model,old)
    D,_,meta=prepare_raise_arm_candidate(model,source)
    print("independent D source hash",meta["sha256_le_f32"],flush=True)
    ep=source_endpoints(model,source)
    parameters=dict(twist=args.upper_twist,fore_twist=args.fore_twist,hand_twist=args.hand_twist)
    if args.only in (None,"geometry"):geometry_report(model,source,D,ep,**parameters)
    if args.only in (None,"cloth"):cloth_report(source,D,ep,**parameters)
    print("HOLD: static raised wrist exists, but shoulder skin and material strain remain.")


if __name__=="__main__":
    main()
