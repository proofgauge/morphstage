"""One material-local row transport test on fixed-reference Greek chiton.

The actor bind still supplies original FK and LBS row centers. Remove
only the scale/shear of genuinely blended transforms within a material
ring, using the nearest proper rotation. Single-hip rows stay bit-exact.
No new motion, fabric stiffness, pattern fit, winding or body change.
This is a research helper; production is not altered by this file.
"""
from pathlib import Path
import argparse,json,sys
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_knee_hem as m
import diagnose_fixed_chiton_material as q
from lib.chiton_lower import SPEC
from lib.lbs import linear_blend_skin
d=m.d

def row_transport(layer,bind,joints,rotations,baseline):
    """Rigid within each mixed material row, same actual LBS centroid."""
    if layer["name"]!="chiton_lower":
        return baseline,{"target":False}
    n=SPEC["segments"];rows=len(layer["positions"])//n
    if rows!=SPEC["stacks"]+1 or rows*n!=len(baseline):
        raise ValueError("Wrong continuous chiton chart")
    rest=np.asarray(layer["positions"],float)
    out=baseline.copy();info=[]
    for r in range(rows):
        ids=slice(r*n,(r+1)*n)
        idx=layer["skin_index"][ids];weights=layer["skin_weight"][ids]
        assert np.all(idx==idx[0]) and np.all(weights==weights[0])
        active=weights[0]>1e-8
        # Do not recompute the single-hip chain or its rounding.
        if active.sum()<=1:
            assert q.same(out[ids],baseline[ids])
            continue
        # Old LBS affine linear component, but the material ring only
        # needs its best proper rotation. Keep the actual blended
        # centre, including actor bind translations and existing pivot.
        A=np.einsum("i,ijk->jk",weights[0,active].astype(float),rotations[idx[0,active]].astype(float))
        U,s,Vt=np.linalg.svd(A)
        flip=np.eye(3)
        if np.linalg.det(U@Vt)<0:flip[-1,-1]=-1
        R=U@flip@Vt
        assert np.linalg.det(R)>1-1e-10
        # If the active bone transform rotations are identical, no
        # blend shear exists and the exact old coordinates are suitable.
        if max(abs(s-1))<1e-7:
            continue
        points=rest[ids];before=baseline[ids].astype(float)
        anchor=points.mean(0);target=before.mean(0)
        moved=((points-anchor)@R.T+target).astype(out.dtype)
        out[ids]=moved
        ring=lambda x:np.linalg.norm(x.astype(float)-np.roll(x.astype(float),-1,axis=0),axis=1)
        a=ring(points);b=ring(before);c=ring(moved)
        info.append(dict(row=r,active_weights=weights[0,active].tolist(),blend_singular_values=s.tolist(),
                         old_max_ring_edge_abs_mm=float(np.max(abs(b-a))*1000),
                         rigid_max_ring_edge_abs_mm=float(np.max(abs(c-a))*1000),
                         centre_change_mm=float(np.linalg.norm(moved.astype(float).mean(0)-target)*1000),
                         max_displacement_mm=float(np.linalg.norm(moved.astype(float)-before,axis=1).max()*1000)))
    groups=layer["skin_weight"].reshape(rows,n,-1)
    pure=np.repeat(np.count_nonzero(groups[:,0]>1e-8,axis=1)<=1,n)
    assert q.same(out[pure],baseline[pure])
    return out,dict(target=True,rigid_rows=len(info),unchanged_pure_rows=int(pure.sum()//n),rows=info,
                    maximum_material_transport_difference_mm=float(np.linalg.norm(out.astype(float)-baseline.astype(float),axis=1).max()*1000))

def material_before(a,p0,p1,tri):
    E=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    length=lambda x:np.linalg.norm(x[E[:,1]].astype(float)-x[E[:,0]].astype(float),axis=1)
    L=length(a);A=length(p0);B=length(p1)
    al=np.abs(np.log(A/L));bl=np.abs(np.log(B/L))
    return dict(old_p95_log=float(np.quantile(al,.95)),new_p95_log=float(np.quantile(bl,.95)),
                old_max_log=float(al.max()),new_max_log=float(bl.max()),
                max_individual_log_increase=float(np.max(bl-al)))

def run(asset,scene,ref):
    old_state=({},{});new_state=({},{});retains=True;gains=False
    source=d.character.skin_layer
    for frame in range(21):
        selected=frame in (0,2,13,20);full=selected or frame==1
        old=q.evaluate(asset,scene,frame/24,old_state,True,full)
        trace={}
        def skin(layer,bind,joints,rots):
            before=source(layer,bind,joints,rots)
            if layer["name"]!="chiton_lower":return before
            after,desc=row_transport(layer,bind,joints,rots,before)
            trace["transport"]=desc
            trace["pre_collision_edge_strain"]=material_before(layer["positions"],before,after,layer["indices"].reshape(-1,3))
            return after
        with patch.object(d.character,"skin_layer",skin):
            new=q.evaluate(asset,scene,frame/24,new_state,True,full)
        assert q.same(m.extract_layer(old,"chiton_lower")["positions"],m.extract_layer(new,"chiton_lower")["positions"])
        assert q.same(m.extract_layer(new,"chiton_lower")["positions"],ref["positions"])
        if selected:
            print(json.dumps(dict(frame=frame,**trace),allow_nan=False),flush=True)
            r=q.report(old,new,ref,"rigid_ring_ordered_"+str(frame))
            retains &= r
            # At least one actual full-body deficit or crossing pair must
            # disappear AND all normal gates must pass at that snapshot.
            # A prettier row lattice before collisions is not an outcome.
            a=m.extract_layer(old,"chiton_lower");b=m.extract_layer(new,"chiton_lower")
            t=a["indices"].reshape(-1,3);skin=asset["parts"]["skin"].reshape(-1,3)
            x=q.pairs(a["posed"][t],old["body"][skin],.008)
            y=q.pairs(b["posed"][t],new["body"][skin],.008)
            gx=bool((x[1]-y[1]) or (x[2]-y[2]))
            gains|=bool(r and gx)
            print(json.dumps(dict(frame=frame,old_fixed_material_deficit_pairs=len(x[1]),rigid_material_deficit_pairs=len(y[1]),
                                  removed_deficits=len(x[1]-y[1]),introduced_deficits=len(y[1]-x[1]),
                                  removed_crossings=len(x[2]-y[2]),introduced_crossings=len(y[2]-x[2]),
                                  eligible_physical_gain=bool(r and gx))),flush=True)
    if not retains or not gains:raise SystemExit("HOLD: rigid-row transport has not demonstrated real collision gains without regressions")

def transport_run(asset,scene):
    """Actual ordered FK only; no contact result claimed here."""
    source=d.character.skin_layer;states=({}, {})
    names=asset["manifest"]["jointNames"]
    hi,si=names.index("hips"),names.index("spine_1")
    for frame in range(25):
        report={}
        def trace(layer,bind,joints,rots):
            old=source(layer,bind,joints,rots)
            if layer["name"]=="chiton_lower":
                new,stats=row_transport(layer,bind,joints,rots,old)
                stats["relative_rotation_max"]=float(np.max(np.abs(rots[hi]-rots[si])))
                stats["exact_all"]=bool(np.array_equal(old,new))
                report.update(stats)
                report["row_edges"]=material_before(layer["positions"],old,new,layer["indices"].reshape(-1,3))
            return old
        with patch.object(d.character,"skin_layer",trace):
            q.evaluate(asset,scene,frame/24,states,True,False)
        print(json.dumps(dict(frame=frame,**report),allow_nan=False),flush=True)

def numeric_oracle():
    from lib.lbs import euler_xyz_matrix
    n=SPEC["segments"];rows=SPEC["stacks"]+1;t=np.arange(n)*2*np.pi/n
    p=np.concatenate([np.column_stack((.25*np.cos(t),.9-i*.05+0*t,.20*np.sin(t))) for i in range(rows)]).astype(np.float32)
    ids=np.tile(np.array([0,1,0,0],np.uint16),(len(p),1));W=np.zeros((len(p),4),np.float32)
    for j in range(rows):
        w=.35*(1-min(j/4,1));W[j*n:(j+1)*n,0]=1-w;W[j*n:(j+1)*n,1]=w
    layer={"name":"chiton_lower","positions":p,"skin_index":ids,"skin_weight":W}
    bind=np.array([[0,.9,0],[0,1.,0]],np.float32);joints=bind.copy()
    rot=np.stack([np.eye(3,dtype=np.float32),euler_xyz_matrix(0.,np.pi/2,0.)])
    base=linear_blend_skin(p,bind,ids,W,joints,rot)
    moved,info=row_transport(layer,bind,joints,rot,base)
    assert info["rigid_rows"]==4 and max(a["rigid_max_ring_edge_abs_mm"] for a in info["rows"])<.0001
    assert max(a["old_max_ring_edge_abs_mm"] for a in info["rows"])>.001
    rot=np.stack([np.eye(3,dtype=np.float32)]*2)
    equal=linear_blend_skin(p,bind,ids,W,joints,rot)
    actual,_=row_transport(layer,bind,joints,rot,equal);assert np.array_equal(actual,equal)
    print(json.dumps(dict(numeric_ring_oracle=True,mixed_rows=info["rigid_rows"],
                          old_max_mm=max(a["old_max_ring_edge_abs_mm"] for a in info["rows"]),
                          new_max_mm=max(a["rigid_max_ring_edge_abs_mm"] for a in info["rows"]),
                          equal_transform_exact=True,stiffness_invented=False)),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--accelerated-nearest",action="store_true")
    p.add_argument("--mode",choices=("contact","transport","oracle"),default="contact")
    args=p.parse_args()
    if args.mode=="oracle":numeric_oracle();return
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified pack required")
    if args.accelerated_nearest:m.use_diagnostic_acceleration()
    s=m.make_scene("athletic",a,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    if args.mode=="transport":transport_run(a,s)
    else:
        ref=q.neutral_source(a,s);run(a,s,ref)

if __name__=="__main__":main()
