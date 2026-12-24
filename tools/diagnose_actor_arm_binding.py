"""Read-only actor-arm bind and neutral-pattern correspondence research.

One sampled legacy reach pose. No exporter/runtime/rig/asset change.
All actor views are ephemeral and derive solely from approved official
GNM shape endpoints. No new package or upload.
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
from lib.gnm_io import load_gnm_asset,apply_morphs,BIPOLAR
from lib.lbs import linear_blend_skin
from lib.motion import evaluate_animation,solve_pose
from lib import character,plant
from export_gnm import _load_gnm,_eval,morph_identity,MORPH_NAMES
from diagnose_arm_source_protection import arm_weight,rigid_slouch,prepare_poisson_candidate
from diagnose_arm_raise_corrective import prepare_raise_arm_candidate,profile_states
from arm_source_contact import strict_skin_pairs,face_categories

T=.36


def arm_ids(names,side,shoulder=True):
    return [i for i,k in enumerate(names) if k.startswith(side+"_hand") or
            k in (side+"_arm",side+"_elbow") or (shoulder and k==side+"_shoulder")]


def influence(asset,ids):
    return np.sum(np.where(np.isin(asset["skin_index"],ids),asset["skin_weight"],0),axis=1)


def source_endpoints(model,asset):
    """Use the same signed additive endpoints as candidate C, not a full rig export."""
    bind=asset["joint_bind"]
    names=asset["manifest"]["jointNames"]
    if list(map(str,model.joint_names))!=names or not np.array_equal(bind,model.template_joint_positions):
        raise ValueError("Official neutral source/bind correspondence failed")
    if not np.array_equal(asset["bone_orient"],model.bone_aligned_template_joint_orientations):
        raise ValueError("Official neutral bone-frame correspondence failed")
    raw=_eval(model,identity=np.zeros(model.identity_dim,np.float32))
    endpoints={};verts={};identity_endpoints={}
    for name in MORPH_NAMES:
        identity,expression=morph_identity(model,name,1.)
        j=model.joint_positions_bind_pose(identity)
        p=_eval(model,identity=identity,expression=expression)
        if name=="posture_slouch":
            # Existing C whole-arm slouch endpoint; not a full-body slouch change.
            j=rigid_slouch(bind);p=rigid_slouch(raw)
        endpoints[name]=(j-bind).astype(np.float32)
        verts[name]=(p-raw).astype(np.float32)
        identity_endpoints[name]=identity
    return raw,endpoints,verts,identity_endpoints


def actor_endpoints(asset,endpoints,state):
    raw,jd,vd,ic=endpoints
    bind=asset["joint_bind"].copy();pos=raw.copy()
    ident=np.zeros_like(next(iter(ic.values())))
    for name in MORPH_NAMES:
        x=state.get(name,.5 if name in BIPOLAR else 0.)
        q=np.float32((x-.5)*2 if name in BIPOLAR else x)
        if q:
            bind+=jd[name]*q;pos+=vd[name]*q;ident+=ic[name]*q
    return bind,pos,ident


def actor_arm_binds(asset,actor):
    """Three isolated bind views; all non-arm rows remain exact."""
    base=asset["joint_bind"];names=asset["manifest"]["jointNames"]
    distal=arm_ids(names,"left",False)+arm_ids(names,"right",False)
    arms=arm_ids(names,"left")+arm_ids(names,"right")
    A=base.copy();A[distal]=actor[distal]
    B=base.copy();B[arms]=actor[arms]
    S=base.copy();sp=names.index("spine_3")
    S[arms]=actor[arms]+(base[sp]-actor[sp])
    return {"A-desc":A,"B-shoulder":B,"S-anchored":S}


def fixed_actor_pose(source,view,pose):
    """Evaluate the ordinary legacy pose then rebase only its arm subtree.

    Reuse actual balanced root, parent matrices and local eulers from the
    old solver. This isolates arm binding; it does NOT implement an actor
    balance solver or a new global pose contract.
    """
    j,r,local,extras=solve_pose(source,pose)
    old=source["joint_bind"];new=view["joint_bind"];names=source["manifest"]["jointNames"]
    allowed=set(arm_ids(names,"left")+arm_ids(names,"right"))
    changed=set(np.flatnonzero(np.any(new!=old,axis=1)).tolist())
    if not changed.issubset(allowed):
        raise ValueError("Not an arm-only bind")
    p=j.copy()
    for i in range(len(names)):
        parent=int(source["joint_parent"][i])
        if i in changed or parent in changed:
            if i not in allowed or parent<0:
                raise ValueError("Arm subtree leaks into a forbidden joint")
            changed.add(i)
            p[i]=p[parent]+r[parent]@(new[i]-new[parent])
    outside=np.ones(len(names),bool);outside[list(changed)]=False
    if not np.array_equal(j[outside],p[outside]):
        raise ValueError("Non-arm posed joint changed")
    return p,r,local,extras


def pose_fixture(scene):
    ch=scene["character"];animation=dict(scene["animation"])
    animation.update(posture=ch.get("posture"),gait=ch.get("gait"),pose=ch.get("pose"),clip="reach")
    return evaluate_animation(animation,T,motion_root=ROOT)


def body_at(asset,view,state,scene):
    pose=pose_fixture(scene)
    j,r,_,ex=fixed_actor_pose(asset,view,pose)
    rest=apply_morphs(view,state,ex)
    body=linear_blend_skin(rest,view["joint_bind"],view["skin_index"],view["skin_weight"],j,r)
    return body,j,r,rest,ex


def unit(x):
    n=float(np.linalg.norm(x))
    if not np.isfinite(n) or n<1e-9:raise ValueError("Degenerate source bone axis")
    return x/n


def degree(u,v):
    return float(np.rad2deg(np.arccos(np.clip(unit(u)@unit(v),-1.,1.))))


def transport_frame(matrix,v0,v1):
    """A diagnostic no-extra-twist transport, NOT a stored official actor frame.

    Official GNM publishes template B matrices; child bone directions can
    change by identity. Retain the left/right signed alignment; do not
    accidentally assume both +Z columns point toward their child.
    """
    x,y=unit(v0),unit(v1);axis=np.cross(x,y);s=np.linalg.norm(axis);c=float(x@y)
    if s<1e-9:
        if c<0:raise ValueError("Antipodal actor axis needs explicit twist policy")
        return matrix.copy()
    K=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
    R=np.eye(3)+K+K@K*((1-c)/(s*s))
    return R@matrix


def weight_report(model,source,raw,alpha):
    names=source["manifest"]["jointNames"];dom=source["skin_index"][np.arange(len(raw)),np.argmax(source["skin_weight"],axis=1)]
    face=np.logical_or.reduce([np.asarray(model.vertex_group_mask(g),bool) for g in model.vertex_group_names if "_region" in g or g=="hockey_mask"])
    head=source["masks"]["head"]
    ear=np.asarray(model.vertex_group_mask("ears"),bool);eyes=np.asarray(model.vertex_group_mask("eyes"),bool)
    for side in ("left","right"):
        for shoulder in (False,True):
            ids=arm_ids(names,side,shoulder);w=influence(source,ids)
            selected=(w>0)&~np.isin(dom,ids)
            print(side,"include shoulder",shoulder,"joint count",len(ids),"affected vertices",int((w>0).sum()),
                  "outside C",int(((w>0)&(alpha==0)).sum()),"head mask",int(((w>0)&head).sum()),
                  "head dominant",dict(Counter(names[i] for i in dom[(w>0)&head])),
                  "mixed dominant",dict(Counter(names[i] for i in dom[selected])),
                  "max head/true face/ear/eye weights",float(w[head].max()),float(w[face].max()),
                  float(w[ear].max()),float(w[eyes].max()),flush=True)


def geometry_report(model,source,D,ep):
    scene,profiles=profile_states();raw=ep[0];alpha,_=arm_weight(model,source);names=source["manifest"]["jointNames"]
    J=source["joint_bind"];orient=source["bone_orient"];tri=source["parts"]["skin"].reshape(-1,3)
    labels=face_categories(source,tri)
    edges=np.unique(np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1),axis=0)
    seam=(alpha[edges]>0).any(1)&~(alpha[edges]>0).all(1)
    hm=source["masks"]["head"];head_seam=hm[edges].any(1)&~hm[edges].all(1)
    arms=arm_ids(names,"left")+arm_ids(names,"right")
    ww=influence(source,arms)
    shared=(ww[edges]>0).any(1)&~(ww[edges]>.999).all(1)
    face=np.logical_or.reduce([np.asarray(model.vertex_group_mask(g),bool) for g in model.vertex_group_names if "_region" in g or g=="hockey_mask"])
    ear=np.asarray(model.vertex_group_mask("ears"),bool);eyes=np.asarray(model.vertex_group_mask("eyes"),bool)
    feet=np.asarray(model.vertex_group_mask("feet_bases"),bool);sp=names.index("spine_3")
    def arm(pairs):return {(i,j) for i,j in pairs if labels[i].endswith("_arm") or labels[j].endswith("_arm")}
    def strain(rest,p,mask):
        e=edges[mask];r=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)/np.maximum(np.linalg.norm(rest[e[:,0]]-rest[e[:,1]],axis=1),1e-9)
        return np.round(np.percentile(r,[0,5,50,95,100]),4).tolist(),int((r<.5).sum()),int((r>1.5).sum())

    weight_report(model,source,raw,alpha)
    for name in ("weight","belly","muscle","height","limb_length","posture_slouch"):
        print("endpoint",name,"arm joint max mm",float(np.linalg.norm(ep[1][name][arms],axis=1).max()*1000))
    for label,state in profiles.items():
        actor,raw_actor,ident=actor_endpoints(source,ep,state)
        c,cj,cr,rest,ex=body_at(source,source,state,scene)
        base=strict_skin_pairs(c,tri)
        print(label,"C full/arm",len(base),len(arm(base)),"C source and head seam rest→pose",
              strain(rest,c,seam),strain(rest,c,head_seam),strain(rest,c,shared),flush=True)
        cp=apply_morphs(source,state)
        for side in ("right","left"):
            sh,a,e,h,m=(names.index(side+"_"+k) for k in ("shoulder","arm","elbow","hand","hand_middle_1"))
            ids=[sh,a,e,h,m]
            print(side,"official joint shift mm",np.round(np.linalg.norm(actor[ids]-J[ids],axis=1)*1000,3).tolist(),
                  "official actor lengths mm",np.round(np.linalg.norm(np.diff(actor[ids],axis=0),axis=1)*1000,3).tolist())
            for i,k in ((sh,a),(a,e),(e,h),(h,m)):
                v0=J[k]-J[i];v1=actor[k]-actor[i]
                transported=transport_frame(orient[i],v0,v1)
                print(names[i],"template +Z dot",float(unit(v0)@orient[i,:,2]),"child axis change deg",degree(v0,v1),
                      "transported orientation orthogonality max",float(np.abs(transported.T@transported-np.eye(3)).max()))
            print(side,"actor anatomical hinge vs template Y angle deg",degree(np.cross(actor[e]-actor[a],actor[h]-actor[e]),orient[e,:,1]))
            for i,k in ((a,e),(e,h)):
                v=J[k]-J[i];t=((raw-J[i])@unit(v))/np.linalg.norm(v)
                for f in (.15,.5,.85):
                    region=(influence(source,[i])>.8)&(np.abs(t-f)<=.08)&source["masks"]["skin"]
                    if region.sum()<3:continue
                    actual=cp[region].mean(0)-raw[region].mean(0)
                    expected=(1-f)*(actor[i]-J[i])+f*(actor[k]-J[k])
                    print(side,names[i],"ring",f,int(region.sum()),"fixed→actor center drift mm",float(np.linalg.norm(actual)*1000),
                          float(np.linalg.norm(actual-expected)*1000))
        results={}
        for name,bind in actor_arm_binds(source,actor).items():
            view={**source,"joint_bind":bind}
            b,bj,br,rs,xx=body_at(source,view,state,scene)
            assert xx==ex and np.array_equal(rest,rs)
            changed=np.flatnonzero(np.any(bind!=J,axis=1));w=influence(source,changed)
            assert np.array_equal(b[w==0],c[w==0])
            assert np.array_equal(b[face],c[face]) and np.array_equal(b[ear],c[ear]) and np.array_equal(b[eyes],c[eyes]) and np.array_equal(b[feet],c[feet])
            delta=np.linalg.norm(b-c,axis=1)*1000
            pairs=strict_skin_pairs(b,tri);results[name]=(pairs,b,bj,br,bind)
            print(label,name,"full/arm/newC/removedC",len(pairs),len(arm(pairs)),len(pairs-base),len(base-pairs),
                  "non C arm-source vertex delta >1mm/max",int(((alpha==0)&(delta>1)).sum()),float(delta[alpha==0].max()),
                  "head mask shared delta max mm",float(delta[hm].max()),"outside weighted support/true face/ear/eye/feet exact",
                  "source seam/head seam/shared rest→pose",strain(rest,b,seam),strain(rest,b,head_seam),strain(rest,b,shared),flush=True)
            if name=="B-shoulder":
                virtual=bj[sp]+br[sp]@(actor[sp]-J[sp])
                for side in ("right","left"):
                    sh,a,e,h=[names.index(side+"_"+k) for k in ("shoulder","arm","elbow","hand")]
                    print(side,"fixed versus virtual torso anchor→shoulder mm",
                        float(np.linalg.norm(bj[sh]-bj[sp])*1000),float(np.linalg.norm(bj[sh]-virtual)*1000),
                        "official expected",float(np.linalg.norm(actor[sh]-actor[sp])*1000),
                        "hand height relative arm pivot mm",float((bj[h,1]-bj[a,1])*1000),flush=True)
        # Factorial only: this uses already documented independent D, not a
        # production release or a relaxation of the failed tests.
        pb,bb,bj,br,bind=results["B-shoulder"]
        view={**D,"joint_bind":bind}
        db,*_=body_at(source,view,state,scene)
        dp=strict_skin_pairs(db,tri)
        print(label,"B+D full/arm/newB/removedB",len(dp),len(arm(dp)),len(dp-pb),len(pb-dp),flush=True)

def cloth_report(source,D,ep):
    from lib.collide import source_gaps
    from test_cloth_collision import _assert_outside_body,_assert_layers,_collision_normals
    from diagnose_business_sleeve import (source_edges,shortest_track,arm_chain,arm_progress,skin_group,track_mm,
        ROOT_LIMIT,CUFF_LIMIT,widths_mm,SECTION_TARGETS,SECTION_HALF_WIDTH)
    scene,profiles=profile_states();names=source["manifest"]["jointNames"];J=source["joint_bind"]
    original_build=character.build_wardrobe

    def solve(view,pose):
        return fixed_actor_pose(source,view,pose)

    def fixed_pattern(view,rest,wardrobe):
        # Deliberate diagnostic split: immutable neutral source pattern
        # versus per-actor bind used by skin_layer. Never publish these
        # patches as production code without a cross-engine contract.
        return original_build(source,rest,wardrobe)

    def evaluate(state,bind,outfit="sport_set",fixed=False,corrected=False):
        sc=deepcopy(scene)
        sc["character"].update(morphs=state,outfit=outfit,wardrobe={"sleeve_length":1.},hair="none",beard="none")
        sc["animation"]["clip"]="reach"
        sc["wind"]={"direction_deg":40,"strength":0,"gust":0,"turbulence":0}
        sc["weather"]={"rain_intensity":0,"wetness":0}
        view={**(D if corrected else source),"joint_bind":bind}
        with patch.object(character,"_ASSET",view),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}),patch.object(character,"solve_pose",solve),patch.object(character,"build_wardrobe",fixed_pattern if fixed else original_build):
            return character.evaluate_character(sc,T)

    def report(ev):
        co=_collision_normals(ev);layers={l["name"]:l for l in ev["layers"]}
        gaps={k:float(source_gaps(l["posed"],ev["body"],co,l["sources"]).min()*1000)
              for k,l in layers.items() if l.get("sources") is not None and len(l["sources"])==len(l["posed"])}
        try:
            _assert_outside_body(ev);body="PASS"
        except AssertionError as e:body="FAIL "+str(e)
        try:
            _assert_layers(ev);layer="PASS"
        except AssertionError as e:layer="FAIL "+str(e)
        return gaps,body,layer

    def top(ev):
        t=next(l for l in ev["layers"] if l["name"]=="top")
        return {**t,"rest":t["positions"],"final":t["posed"],"positions_by_id":{int(v):i for i,v in enumerate(t["sources"])}}

    def correspondence(c,d):
        a,b=top(c),top(d)
        return len(a["sources"]),len(b["sources"]),len(set(b["sources"])-set(a["sources"])),len(set(a["sources"])-set(b["sources"])),np.array_equal(a["indices"],b["indices"])

    def arm_section(t):
        ids=t["sources"];aw,hw,_=skin_group(source,"right")
        eligible=ids[(aw[ids]>=.5)&(hw[ids]<.5)]
        progress=arm_progress(source["positions"][eligible],arm_chain(J,names,"right"))
        return eligible,progress

    def arc(c,d):
        a,b=top(c),top(d)
        if not np.array_equal(a["sources"],b["sources"]) or not np.array_equal(a["indices"],b["indices"]):
            return "NO CORRESPONDENCE"
        elig,progress=arm_section(a);s=set(elig.tolist())
        edges=[(i,j) for i,j in source_edges(a) if i in s and j in s]
        path=shortest_track(edges,a,elig[progress<=ROOT_LIMIT],elig[(progress>=CUFF_LIMIT)&(progress<=1)])
        if not path:return None
        return [track_mm(f[key][[f["positions_by_id"][i] for i in path]]) for f in (a,b) for key in ("rest","final")]

    def widths(e):
        t=top(e);elig,progress=arm_section(t)
        chain=arm_chain(e["joints"],names,"right")
        return {str(target):widths_mm(t["final"][[t["positions_by_id"][int(v)] for v in elig[np.abs(progress-target)<=SECTION_HALF_WIDTH]]],
                                     chain,target) for target in SECTION_TARGETS}

    ww=influence(source,arm_ids(names,"left")+arm_ids(names,"right"))
    for label,state in profiles.items():
        actor,_,_=actor_endpoints(source,ep,state);binds=actor_arm_binds(source,actor)
        c=evaluate(state,J)
        print(label,"C body/layer",report(c),flush=True)
        for name in ("A-desc","B-shoulder"):
            d=evaluate(state,binds[name],fixed=True)
            normal=evaluate(state,binds[name],fixed=False)
            assert np.array_equal(c["body"][ww==0],d["body"][ww==0])
            print(label,name,"fixed pattern gate",report(d),"sources",correspondence(c,d),"arc rest/final C/actor mm",arc(c,d),
                  "normal actor pattern gate",report(normal),"sources",correspondence(c,normal),flush=True)
        d=evaluate(state,binds["B-shoulder"],fixed=True,corrected=True)
        print(label,"B+D sport",report(d),"sources",correspondence(c,d),"arc",arc(c,d),"C/B+D section widths",widths(c),widths(d),flush=True)
    for label in ("athletic","heavy"):
        state=profiles[label];actor,_,_=actor_endpoints(source,ep,state);bind=actor_arm_binds(source,actor)["B-shoulder"]
        c=evaluate(state,J,"business_suit");d=evaluate(state,bind,"business_suit",fixed=True,corrected=True)
        print(label,"B+D business C/new gate",report(c),report(d),"sources",correspondence(c,d),"arc",arc(c,d),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights",type=Path,required=True)
    parser.add_argument("--asset-dir",type=Path,required=True)
    parser.add_argument("--only",choices=("geometry","cloth"),default=None)
    args=parser.parse_args()
    old=load_gnm_asset(args.asset_dir);model=_load_gnm(args.weights)
    source,_,_=prepare_poisson_candidate(model,old)
    D,scope,meta=prepare_raise_arm_candidate(model,source)
    print("D independent corrective hash",meta["sha256_le_f32"],flush=True)
    endpoints=source_endpoints(model,source)
    if args.only in (None,"geometry"):
        geometry_report(model,source,D,endpoints)
    if args.only in (None,"cloth"):
        cloth_report(source,D,endpoints)
    print("HOLD: one research pose, boundary stretch and actual reach semantics unresolved; no production change.")


if __name__=="__main__":
    main()
