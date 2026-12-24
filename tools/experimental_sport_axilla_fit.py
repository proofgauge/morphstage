"""Experimental rest-space axillary ease allocation for sport top.

The previous per-source 20.4 mm outward loft on BOTH opposing underarm
surfaces overlapped a 26–35 mm anatomical gap. Allocate only the space that
exists, before skinning, using exact opposite skin triangle witnesses.
No post-skin relaxation, no thresholds reduced, no topology/weights edited.
"""
from __future__ import annotations
import heapq
import numpy as np
from lib.collide import BODY_CLEARANCE, _closest_points
from lib.lbs import recompute_normals
from skin_face_grid_diagnostic import SkinFaceGrid

# Engineering clearance allocation: nominal 2 mm between the two fabric
# mid-surfaces, 2 mm extra over existing 8 mm body clearance. Not fabric
# measurement or a universal human fit bound.
CLOTH_GAP_M = .002
TARGET_BODY_M = BODY_CLEARANCE+.002
RELIEF_SLOPE = .4
FACE_COS = .5


def fit_sport_axilla(asset, body, layer):
    src=np.asarray(layer["sources"],np.int64)
    old=np.asarray(layer["positions"],np.float32)
    tri=np.asarray(layer["indices"],np.int64).reshape(-1,3)
    skin=np.asarray(body[src],np.float64)
    delta=old.astype(np.float64)-skin
    length=np.linalg.norm(delta,axis=1)
    direction=delta/np.maximum(length[:,None],1e-10)
    names=asset["manifest"]["jointNames"]
    index=asset["skin_index"][src]
    weights=asset["skin_weight"][src]
    def weight(group):
        return np.sum(np.where(np.isin(index,[names.index(n) for n in group]),weights,0.),axis=1)
    core=weight(("hips","spine_1","spine_2","spine_3"))
    geom=recompute_normals(np.asarray(body,np.float32),asset["indices"]).astype(np.float64)
    normals=np.asarray(asset["normals"][src],np.float64)
    gnorm=geom[src]
    agree=np.minimum(np.einsum("ij,ij->i",direction,normals),np.einsum("ij,ij->i",direction,gnorm))
    x=asset["positions"][src,0]
    caps=np.full(len(src),np.inf)
    counts={};gap_values=[];reach=2*float(length.max())+CLOTH_GAP_M
    for side,sign in (("left",1),("right",-1)):
        arm=weight((side+"_arm",side+"_elbow"))
        arm_faces=(arm[tri].mean(1)>=.95)&(x[tri].mean(1)*sign>=0)
        core_faces=(core[tri].mean(1)>=.5)&(arm[tri].mean(1)<.15)&(x[tri].mean(1)*sign>=0)
        for label,query,opposite in (("arm",(arm>=.95)&(x*sign>=0),core_faces),
                                    ("core",(core>=.5)&(arm<.15)&(x*sign>=0),arm_faces)):
            triangles=src[tri[opposite]]
            if not len(triangles):continue
            grid=SkinFaceGrid(body,triangles.reshape(-1),geom)
            vertices=np.unique(triangles)
            lower=np.min(body[vertices],axis=0)-reach;upper=np.max(body[vertices],axis=0)+reach
            candidates=np.flatnonzero(query&np.all((skin>=lower)&(skin<=upper),axis=1))
            count=0
            # One valid real triangle vertex seeds the exact bounded search;
            # no approximate nearest vertex is mistaken for triangle contact.
            for i in candidates:
                q=skin[i]
                witness=grid.nearest(q,int(vertices[0]),reach)
                if witness is None or witness.distance<1e-7:continue
                face=triangles[witness.triangle]
                pos=np.asarray(body[face],np.float64)
                p,_=_closest_points(q[None],*pos)
                travel=p[0].astype(np.float64)-q
                size=float(np.linalg.norm(travel))
                n=np.cross(pos[1]-pos[0],pos[2]-pos[0]);nn=np.linalg.norm(n)
                if size<1e-8 or nn<1e-12:continue
                axis=travel/size
                # The two skin faces must actually face one another.
                if float(np.dot(gnorm[i],axis))<FACE_COS or float(np.dot(n/nn,-axis))<FACE_COS:continue
                cap=(witness.distance-CLOTH_GAP_M)*.5
                if cap<length[i]:
                    caps[i]=min(caps[i],cap);count+=1;gap_values.append(witness.distance)
            counts[side+"_"+label]=count
    seed_relief=np.maximum(length-caps,0.)
    seed_relief[~np.isfinite(seed_relief)]=0.
    # Minimal material-domain regularity: never weaken the cap at a seed,
    # taper its correction continuously to adjacent cloth. No distant move.
    edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    neutral=asset["positions"][src].astype(np.float64)
    adj=[[] for _ in src]
    for a,b in edges:
        step=float(np.linalg.norm(neutral[a]-neutral[b]))*RELIEF_SLOPE
        adj[a].append((int(b),step));adj[b].append((int(a),step))
    relief=seed_relief.copy()
    queue=[(-float(relief[i]),int(i)) for i in np.flatnonzero(relief>0.)]
    heapq.heapify(queue)
    while queue:
        neg,i=heapq.heappop(queue);r=-neg
        if r!=relief[i]:continue
        for j,step in adj[i]:
            value=r-step
            if value>relief[j]:
                relief[j]=value;heapq.heappush(queue,(-value,j))
    minimum=TARGET_BODY_M/np.maximum(agree,1e-10)
    target=np.maximum(length-relief,minimum)
    # No outward enlargement beyond the old cloth here; ambiguous clearance
    # or insufficient gap is explicitly counted and cannot be called a pass.
    conflict=(seed_relief>0.)&(target>caps+1e-6)
    target=np.minimum(target,length)
    active=(relief>0.)&(target<length-1e-7)&(agree>=.5)
    out=old.copy()
    out[active]=(skin[active]+direction[active]*target[active,None]).astype(np.float32)
    report={"seed_counts":counts,"seeds":int((seed_relief>0.).sum()),
            "moved":int(active.sum()),"floor_conflicts":int(conflict.sum()),
            "minimum_facing_gap_mm":float(min(gap_values)*1000) if gap_values else None,
            "max_relief_mm":float(np.linalg.norm(out-old,axis=1).max()*1000),
            "min_source_gap_mm":float(np.min(np.einsum("ij,ij->i",out.astype(np.float64)-skin,normals))*1000),
            "min_geom_gap_mm":float(np.min(np.einsum("ij,ij->i",out.astype(np.float64)-skin,gnorm))*1000)}
    return out,report
