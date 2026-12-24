"""Read-only official arm frame / identity mismatch diagnostic; no mesh export."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_io import load_gnm_asset, apply_morphs, BIPOLAR
from lib.motion import SIGN
from lib.scene import load_scene
from export_gnm import _load_gnm, _eval, morph_identity, MORPH_NAMES

def unit(x):
    d=np.linalg.norm(x)
    if d<1e-12:raise ValueError("Degenerate arm frame")
    return x/d

def rotate(x,axis,angle):
    theta=np.deg2rad(angle);axis=unit(axis)
    return x*np.cos(theta)+np.cross(axis,x)*np.sin(theta)+axis*np.dot(axis,x)*(1-np.cos(theta))

def angles(direction,side):
    return np.rad2deg([np.arctan2(side*direction[0],-direction[1]),np.arctan2(direction[2],-direction[1])])

def slouch(x):
    x=x.copy();k=x[:,1]>1.05;y=x[k,1]-1.05;z=x[k,2];c,s=np.cos(.28),np.sin(.28)
    x[k,1]=1.05+y*c-z*s;x[k,2]=y*s+z*c;return x

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--weights",required=True,type=Path)
    ap.add_argument("--asset-dir",type=Path)
    args=ap.parse_args()
    m=_load_gnm(args.weights);a=load_gnm_asset(args.asset_dir)
    n=a["manifest"]["jointNames"];J=a["joint_bind"];B=a["bone_orient"]
    assert list(map(str,m.joint_names))==n and np.array_equal(J,m.template_joint_positions)
    assert np.array_equal(B,m.bone_aligned_template_joint_orientations)
    raw0=_eval(m,identity=np.zeros(m.identity_dim,np.float32))
    endpoint_id={};endpoint_j={};endpoint_raw={}
    for name in MORPH_NAMES:
        ident,expr=morph_identity(m,name,1.)
        endpoint_id[name]=ident
        ej=m.joint_positions_bind_pose(ident);ev=_eval(m,identity=ident,expression=expr)
        if name=="posture_slouch":
            ej=slouch(ej);ev=slouch(ev)
        endpoint_j[name]=ej-J;endpoint_raw[name]=ev-raw0
    scene=load_scene(ROOT/"presets/athletic_walk.json");w=scene["character"]["morphs"]
    profiles={"neutral":{},"athletic":w,"tall":{**w,"height":1.,"limb_length":1.},"heavy":{**w,"weight":.85,"belly":.65}}
    print("Bone frame axes: columns X/Y/Z; rotation displacement in mm; relative abduction/flex in degrees")
    for side in ("left","right"):
        sign=1 if side=="left" else -1
        shoulder,arm,elbow,hand,mid=[n.index(side+"_"+p) for p in ("shoulder","arm","elbow","hand","hand_middle_1")]
        for name,i,k in (("shoulder",shoulder,arm),("arm",arm,elbow),("elbow",elbow,hand)):
            v=J[k]-J[i];length=np.linalg.norm(v);u=unit(v)
            print(side,name,"basis orthogonality max",float(np.max(np.abs(B[i].T@B[i]-np.eye(3)))),"bone +Z dot",float(u@B[i,:,2]))
            for col in range(3):
                rv=rotate(v,B[i,:,col],30.)
                delta=angles(rv,sign)-angles(v,sign)
                print(" +30 bone axis",col,"child shift mm",round(float(np.linalg.norm(rv-v)*1000),3),"abduction/flex changes",np.round(delta,2).tolist())
            signs=SIGN[side+"_"+name]
            print(" existing semantic input flex/yaw/roll axes mapped into official bone frame",np.round(B[i].T@np.diag(signs),4).tolist())
        fore=J[hand]-J[elbow]
        twist=rotate(J[mid]-J[elbow],B[elbow,:,2],30.)
        hinge=unit(np.cross(unit(J[elbow]-J[arm]),unit(fore)))
        print(side,"elbow hinge alignment",float(hinge@B[elbow,:,1]),"axial +30 hand pivot displacement mm",round(float(np.linalg.norm(rotate(fore,B[elbow,:,2],30)-fore)*1000),6),"middle base displacement mm",round(float(np.linalg.norm(twist-(J[mid]-J[elbow]))*1000),3))
    si,sw=a["skin_index"],a["skin_weight"]
    def group(names):
        ids=[n.index(k) for k in names]
        return np.sum(np.where(np.isin(si,ids),sw,0),axis=1)>.8
    for label,state in profiles.items():
        cj=J.copy();cr=raw0.copy();coeff=np.zeros(m.identity_dim,np.float32)
        for name in MORPH_NAMES:
            x=state.get(name,.5 if name in BIPOLAR else 0.)
            q=np.float32((x-.5)*2 if name in BIPOLAR else x)
            cj+=endpoint_j[name]*q;cr+=endpoint_raw[name]*q;coeff+=endpoint_id[name]*q
        direct_j=m.joint_positions_bind_pose(coeff);direct_raw=_eval(m,identity=coeff)
        runtime=apply_morphs(a,state)
        print("PROFILE",label)
        for side in ("left","right"):
            ids=[n.index(side+"_"+p) for p in ("shoulder","arm","elbow","hand")]
            print(side,"official endpoint-linear bind shift mm",np.round(np.linalg.norm(cj[ids]-J[ids],axis=1)*1000,2).tolist(),
                  "unwarped direct official combined shift mm",np.round(np.linalg.norm(direct_j[ids]-J[ids],axis=1)*1000,2).tolist(),
                  "endpoint upper/fore length mm",np.round(np.linalg.norm(np.diff(cj[ids[1:]],axis=0),axis=1)*1000,2).tolist())
            for seg,i,k in (("arm",ids[1],ids[2]),("elbow",ids[2],ids[3])):
                v=J[k]-J[i];axis=unit(v);proj=(raw0-J[i])@axis/np.linalg.norm(v)
                sel=group([side+"_"+seg])
                print(side,seg,"endpoint bone direction vs official neutral-axis deg",round(float(np.rad2deg(np.arccos(np.clip(unit(cj[k]-cj[i])@axis,-1,1)))),3))
                for fraction in (.15,.5,.85):
                    region=sel&(np.abs(proj-fraction)<=.08)&a["masks"]["skin"]
                    if region.sum()<3:
                        print(" ring missing",fraction,int(region.sum()));continue
                    # Same source vertices in three representations, centered
                    # relative to their source neutral axis rather than treating
                    # a skin centroid as an absolute skeletal pivot.
                    source_center=raw0[region].mean(axis=0)
                    raw_shift=cr[region].mean(axis=0)-source_center
                    runtime_shift=runtime[region].mean(axis=0)-source_center
                    endpoint_shift=(1-fraction)*(cj[i]-J[i])+fraction*(cj[k]-J[k])
                    drift=runtime_shift-endpoint_shift
                    print(" section",fraction,"N",int(region.sum()),"raw vertex shift mm",round(float(np.linalg.norm(raw_shift)*1000),2),
                          "runtime vs official additive source vertex rms mm",round(float(np.sqrt(np.mean(np.sum((runtime[region]-cr[region])**2,axis=1)))*1000),2),
                          "runtime center drift vs endpoint joint mm",round(float(np.linalg.norm(drift)*1000),2))
        print("global direct vs raw endpoint-linear RMS mm (slouch included in endpoint only)",round(float(np.sqrt(np.mean(np.sum((cr-direct_raw)**2,axis=1)))*1000),2),flush=True)

if __name__=="__main__":main()
