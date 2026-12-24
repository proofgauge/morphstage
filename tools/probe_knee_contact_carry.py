"""Experimental one-frame release of measured knee contact; not production.
No guessed modulus or wind. Current frame's unmodified contact remains.
Every trial is checked against the corresponding unmodified frame.
"""
from pathlib import Path
import sys,json
import numpy as np
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_knee_hem as m
d=m.d

def safe_set(A,B,threshold):
    _,c,h,n=m.contact_pairs(A,B,False,threshold)
    return set(c),set(h)

def trial_run(a,s,shape,fps=24,frames=25):
    wind_state={};plant_state={};prior=None
    knees=m.knee_material(a)
    fullskin=np.asarray(a["parts"]["skin"]).reshape(-1,3)
    for i in range(frames):
        captured={};orig=d.character.resolve_garment_collisions
        def trace(body,normals,skin,layers,joints,names):
            captured["incoming"]=next(l["posed"].copy() for l in layers if l["name"]=="chiton_lower")
            return orig(body,normals,skin,layers,joints,names)
        with patch.object(d.character,"get_asset",lambda:a),patch.object(d.character,"_WIND_STATE",wind_state),patch.object(d.plant,"_STATE",plant_state),patch.object(d.character,"resolve_garment_collisions",trace):
            e=d.character.evaluate_character(s,i/fps)
        l=m.extract_layer(e,"chiton_lower");old=l["posed"];incoming=captured["incoming"];tri=l["indices"].reshape(-1,3)
        hip,R=m.anatomy_axes(e)
        contact_faces=set()
        for k,_,n in knees.values():
            _,close,hit,_=m.contact_pairs(e["body"][k],incoming[tri],False,.008)
            contact_faces.update(j for _,j in close+hit)
        active=np.zeros(len(old),bool)
        if contact_faces:active[np.unique(tri[sorted(contact_faces)])]=True
        push=np.asarray((old-incoming)@R,float)
        # Only carry genuine observed positive outward corrections on
        # formerly contacting faces. No driven motion before a contact.
        local=(incoming-hip)@R
        radial=local[:,[0,2]]
        radial/=np.maximum(np.linalg.norm(radial,axis=1,keepdims=True),1e-12)
        radial3=np.column_stack([radial[:,0],np.zeros(len(local)),radial[:,1]])
        outward=np.einsum("ij,ij->i",push,radial3)
        active &= outward>1e-6
        current=push*active[:,None]
        moved=old.copy()
        if prior is not None:
            norm=np.linalg.norm(prior,axis=1)
            direction=prior/np.maximum(norm[:,None],1e-12)
            carry=np.maximum(0,norm-np.einsum("ij,ij->i",push,direction))
            delta=carry[:,None]*direction
            moved=(old+(delta@R.T)).astype(np.float32)
        prior=current
        changed=np.any(old!=moved,axis=1);af=changed[tri].any(1)
        if not changed.any():
            print(json.dumps(dict(shape=shape,frame=i,incoming_contact_faces=len(contact_faces),changed=0)),flush=True)
            continue
        idx=np.flatnonzero(changed)
        edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
        def len_edge(x):return np.linalg.norm(x[edges[:,0]]-x[edges[:,1]],axis=1)
        rest=len_edge(l["positions"]);a_len=len_edge(old);b_len=len_edge(moved)
        oldlog=np.abs(np.log(np.maximum(a_len/rest,1e-10)));newlog=np.abs(np.log(np.maximum(b_len/rest,1e-10)))
        seg=d.wardrobe.CHITON_LOWER_SPEC["segments"];hem=np.arange(len(old)-seg,len(old))
        def perimeter(z):return float(np.linalg.norm(z[hem]-np.roll(z[hem],-1,axis=0),axis=1).sum())
        b0,h0=safe_set(old[tri[af]],e["body"][fullskin],.008);b1,h1=safe_set(moved[tri[af]],e["body"][fullskin],.008)
        self0=set(d.strict_crossing_pairs(old,tri,af,np.ones(len(tri),bool)))
        self1=set(d.strict_crossing_pairs(moved,tri,af,np.ones(len(tri),bool)))
        n=lambda x:np.cross(x[tri[:,1]]-x[tri[:,0]],x[tri[:,2]]-x[tri[:,0]])
        inv=int((np.einsum("ij,ij->i",n(old),n(moved))[af]<0).sum())
        layer_new=layer_cross=0
        for other in e["layers"]:
            if other["name"]==l["name"]:continue
            if other["name"].startswith(("sandals","boot")):continue
            t=other["indices"].reshape(-1,3);op=other["posed"][t]
            g0,x0=safe_set(old[tri[af]],op,.006);g1,x1=safe_set(moved[tri[af]],op,.006)
            layer_new+=len(g1-g0);layer_cross+=len(x1-x0)
        stats=dict(shape=shape,frame=i,incoming_contact_faces=len(contact_faces),changed=int(changed.sum()),max_move_mm=float(np.linalg.norm(old-moved,axis=1).max()*1000),old_body_deficits=len(b0),new_body_deficits=len(b1),introduced_body=len(b1-b0),introduced_body_cross=len(h1-h0),introduced_layer=layer_new,introduced_layer_cross=layer_cross,introduced_self=len(self1-self0),reversed=inv,old_p95_log=float(np.quantile(oldlog,.95)),new_p95_log=float(np.quantile(newlog,.95)),old_max_log=float(oldlog.max()),new_max_log=float(newlog.max()),hem_perimeter_delta_mm=(perimeter(moved)-perimeter(old))*1000,hem_mean_move_mm=float(np.linalg.norm((old-moved)[hem],axis=1).mean()*1000))
        print(json.dumps(stats),flush=True)
        if (any(stats[k] for k in ("introduced_body","introduced_body_cross","introduced_layer","introduced_layer_cross","introduced_self","reversed")) or newlog.max()>oldlog.max()+1e-5 or np.quantile(newlog,.95)>np.quantile(oldlog,.95)+1e-5 or abs(perimeter(moved)-perimeter(old))>.005*perimeter(old)):
            raise SystemExit("NO-GO: one-frame contact carry")

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--accelerated-nearest",action="store_true")
    p.add_argument("--force-free",action="store_true",help="Diagnostic ablation of body-relative airflow")
    args=p.parse_args()
    if args.accelerated_nearest:m.use_diagnostic_acceleration()
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified morph-aware GNM pack required")
    scene=m.make_scene("athletic",a,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    if args.force_free:
        with patch.object(d.character,"wind_vector",lambda wind,t,velocity: np.zeros(3,np.float32)):
            trial_run(a,scene,"athletic")
    else:
        trial_run(a,scene,"athletic")

if __name__=="__main__":main()
