"""Read-only real GNM chiton knee/hem causal diagnostic.
No network, output files, inferred cloth physics, or changes to the gait.
"""
from __future__ import annotations
from pathlib import Path
import argparse, copy, json, sys, time
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_sport_waist_ease as d
from diagnose_sport_continuous_hem import _point_triangle2,_segments2
from lib.lbs import euler_xyz_matrix

# Optional diagnostic-only acceleration using an already installed SciPy.
# Never import SciPy during normal production or require it in the bench.
# The unchanged grid is the default; exact ties and numeric boundary checks
# retain the old nearest-neighbour ordering.
_ORIGINAL_NEAREST=d.collide.SurfaceHash.nearest
import math
def kd_exact_nearest(self,point,radius):
    from scipy.spatial import cKDTree
    if not len(self.points):return None
    if not hasattr(self,"_offline_kd"):
        self._offline_kd=cKDTree(np.asarray(self.points,dtype=np.float64))
        self._offline_kd_cache={}
    p=tuple(float(x) for x in point);key=p+(float(radius),)
    if key in self._offline_kd_cache:return self._offline_kd_cache[key]
    dist,i=self._offline_kd.query(p,k=2,distance_upper_bound=float(radius)+1e-8)
    # If the two candidates tie up to arithmetic noise, the original
    # grid traversal supplies the exact old index ordering.
    if not np.isfinite(dist[0]): ret=None
    elif abs(float(dist[0])-float(dist[1]))<1e-8:
        ret=_ORIGINAL_NEAREST(self,point,radius)
    else:
        i=int(i[0]);dx=self.px[i]-p[0];dy=self.py[i]-p[1];dz=self.pz[i]-p[2]
        d=dx*dx+dy*dy+dz*dz
        ret=(i,math.sqrt(d)) if d<radius*radius else None
    self._offline_kd_cache[key]=ret
    return ret

def use_diagnostic_acceleration(oracle_every=0):
    count=[0,0]
    def trace(self,point,radius):
        v=kd_exact_nearest(self,point,radius)
        count[0]+=1
        if oracle_every and count[0]%oracle_every==1:
            exact=_ORIGINAL_NEAREST(self,point,radius)
            assert exact==v,(exact,v)
            count[1]+=1
        return v
    d.collide.SurfaceHash.nearest=trace
    return count

def triangle_distances(p,q):
    values=[_point_triangle2(x[:,i],y) for x,y in [(p,q),(q,p)] for i in range(3)]
    values += [_segments2(p[:,i],p[:,(i+1)%3],q[:,j],q[:,(j+1)%3]) for i in range(3) for j in range(3)]
    return np.sqrt(np.maximum(0,np.minimum.reduce(values)))

def contact_pairs(A,B,minimum=True,threshold=.008):
    """Exact disjoint triangle distances; open-interior segment hits tracked
    separately. The closest centroid pair gives a valid upper bound; all
    AABBs beyond the larger of that distance and the threshold are excluded.
    Distances alone do not rule out a solid enclosing another surface.
    """
    A=np.asarray(A,float);B=np.asarray(B,float)
    al,ah=A.min(1),A.max(1);bl,bh=B.min(1),B.max(1)
    if minimum:
        bc=B.mean(1); ac=A.mean(1)
        bound=float(np.sqrt(min(np.min(np.sum((ac[i:i+64,None]-bc[None,:])**2,axis=2)) for i in range(0,len(ac),64))))+1e-10
    else:
        bound=threshold
    r=max(bound,threshold)
    close=[];hit=[];small=bound;pairs=0
    # Batch the surviving AABB pairs, reducing numpy call overhead.
    for off in range(0,len(A),32):
        aloc=al[off:off+32];ahoc=ah[off:off+32]
        ii,j=np.nonzero((bl[None]<=ahoc[:,None]+r+1e-9).all(2)&(bh[None]>=aloc[:,None]-r-1e-9).all(2))
        i=ii+off
        if not len(j):continue
        p=A[i];q=B[j];pairs+=len(j)
        dist=triangle_distances(p,q)
        cross=np.zeros(len(q),bool)
        for x,y in [(p,q),(q,p)]:
            for k in range(3):
                a=x[:,k];b=x[:,(k+1)%3];first=y[:,1]-y[:,0];second=y[:,2]-y[:,0]
                dv=b-a;cr=np.cross(dv,second)
                dot=lambda u,v:np.einsum("ij,ij->i",u,v)
                det=dot(first,cr);ok=np.abs(det)>1e-12
                inv=np.divide(1.,det,out=np.zeros_like(det),where=ok)
                delta=a-y[:,0];u=dot(delta,cr)*inv;cv=np.cross(delta,first)
                vv=dot(dv,cv)*inv;t0=dot(second,cv)*inv;eps=1e-6
                cross|=ok&(u>eps)&(vv>eps)&(u+vv<1-eps)&(t0>eps)&(t0<1-eps)
        dist[cross]=0
        hit.extend(zip(i[cross].tolist(),j[cross].tolist()))
        mask=dist<threshold-1e-5
        close.extend(zip(i[mask].tolist(),j[mask].tolist()))
        small=min(small,float(dist.min()))
    return small,close,hit,pairs

def knee_material(asset):
    skin=np.asarray(asset["parts"]["skin"]).reshape(-1,3)
    p=asset["positions"];n=asset["manifest"]["jointNames"]
    charts={}
    for side in ("left","right"):
        j=asset["joint_bind"][n.index(side+"_knee")];ctr=p[skin].mean(1)
        # Whole anatomical knee band, fixed source triangle identities.
        # Midline margin is conservative because the opposite leg may move.
        use=((ctr[:,0]>.01) if side=="left" else (ctr[:,0]<-.01)) & (abs(ctr[:,1]-j[1])<=.065)
        # Anterior subset defines a stable patella-region material marker.
        rn=asset["normals"][skin].mean(1)
        front=use&(rn[:,2]>.55)
        if not use.any() or not front.any():raise RuntimeError("No knee material")
        charts[side]=(skin[use],np.unique(skin[front]),int(use.sum()))
    return charts

def anatomy_axes(e):
    i=e["asset"]["manifest"]["jointNames"].index("hips")
    rx,ry,rz=np.deg2rad(np.asarray(getattr(e["pose"],"orient",np.zeros(3)),float))
    R=euler_xyz_matrix(rx,ry,rz).astype(float)@np.asarray(e["rotations"][i],float)
    return np.asarray(e["joints"][i],float),R

def extract_layer(e,name):
    return next(l for l in e["layers"] if l["name"]==name)

def chart(e,name,baseline):
    layer=extract_layer(e,name);n=e["asset"]["manifest"]["jointNames"];hj=n.index("hips")
    p=layer["positions"];tri=layer["indices"].reshape(-1,3)
    if name=="chiton_lower":
        seg=d.wardrobe.CHITON_LOWER_SPEC["segments"];rows=len(p)//seg
        loop=np.arange((rows-1)*seg,rows*seg)
        local=p-e["bind_joints"][hj]
        # For each leg, fixed anterior rim material (never select moving
        # maxima). The calf-length hem is below the knee; the patch at
        # knee height is tracked separately from the hem.
        if baseline is None:
            left=e["bind_joints"][n.index("left_knee")]
            right=e["bind_joints"][n.index("right_knee")]
            y=.5*(left[1]+right[1]);r=int(np.argmin(abs(p.reshape(rows,seg,3).mean(1)[:,1]-y)))
            bands=np.arange(r*seg,(r+1)*seg)
        else:
            bands=baseline["knee_rows"]
    else:
        s=layer["sources"];neutral=e["asset"]["positions"][s]
        _,_,loops=d._edges_and_loops(tri,len(p))
        loop=np.concatenate([x for x in loops if np.mean(p[x,1])<e["bind_joints"][hj,1]-.10])
        local=neutral-e["asset"]["joint_bind"][hj]
        y=e["asset"]["joint_bind"][n.index("left_knee"),1]
        bands=np.flatnonzero(np.abs(neutral[:,1]-y)<.04)
    if baseline is not None:return baseline
    out=dict(knee_rows=bands)
    for side in ("left","right"):
        ids={}
        for key,group in [("hem",loop),("knee",bands)]:
            half=group[((local[group,0]>0) if side=="left" else (local[group,0]<0))]
            selected=half[local[half,2]>=np.quantile(local[half,2],.65)] if len(half) else half
            if not len(selected):raise RuntimeError("Missing cloth material marker")
            ids[key]=selected
        out[side]=ids
    return out

def make_scene(label,a,base,outfit):
    scene=copy.deepcopy(base);scene["character"]["outfit"]=outfit
    # Existing preset and lengths. Safe-mode coverage used by the existing
    # chiton regression. Nothing is shortened to manufacture knee contact.
    scene["character"]["wardrobe"]={"modesty_mode":"youtube_safe"}
    scene["animation"]["clip"]="walk_cycle";scene["wind"]=dict(strength=0,gust=0,turbulence=0,direction_deg=40)
    scene["weather"]=dict(rain_intensity=0,wetness=0)
    if label!="athletic":scene["character"]["morphs"]=d.profiles(a)[label]
    scene["character"].pop("placement",None)
    return scene

def run(a,scene,shape,frames=25,fps=24,isolated=False):
    name="chiton_lower" if scene["character"]["outfit"]=="greek_chiton" else "tunica"
    knees=knee_material(a);wind_state={};plant_state={};markers=None
    previous=None
    for frame in range(frames):
        captured={};original=d.character.resolve_garment_collisions
        def trace(body,normals,skin,layers,joints,names):
            captured["pre"]=next(l["posed"].copy() for l in layers if l["name"]==name)
            if not isolated:return original(body,normals,skin,layers,joints,names)
            target=next(l for l in layers if l["name"]==name);rank=d.collide.garment_rank(name)
            assert not any(d.collide.garment_rank(l["name"]) is not None and d.collide.garment_rank(l["name"])<rank and d.collide.stays_under_outer(l["name"]) for l in layers)
            resolved=original(body,normals,skin,[target],joints,names)[0]
            return [resolved if l["name"]==name else l for l in layers]
        with patch.object(d.character,"get_asset",lambda:a),patch.object(d.character,"_WIND_STATE",wind_state),patch.object(d.plant,"_STATE",plant_state),patch.object(d.character,"resolve_garment_collisions",trace):
            e=d.character.evaluate_character(scene,frame/fps)
        layer=extract_layer(e,name);tri=layer["indices"].reshape(-1,3)
        markers=chart(e,name,markers)
        hip,R=anatomy_axes(e); local=lambda p:(p-hip)@R
        v=layer["posed"];p=captured["pre"];body=e["body"];rest=layer["positions"]
        # Same triangles, incoming and resolved. Report exact geometric
        # distances rather than distance to knee joint or body vertex.
        out=dict(shape=shape,outfit=scene["character"]["outfit"],frame=frame,t=frame/fps,isolated_exact_rank=isolated,lower_vertices=len(v),hem_length=e["wardrobe"]["hem_length"])
        edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
        lengths=lambda x:np.linalg.norm(x[edges[:,0]]-x[edges[:,1]],axis=1)
        ratio=lengths(v)/lengths(rest)
        out["edge_ratio"]=[float(ratio.min()),float(np.quantile(ratio,.05)),float(np.quantile(ratio,.95)),float(ratio.max())]
        for side,(k_tri,k_vertex,n) in knees.items():
            k=body[k_tri];result={}
            for lab,z in [("incoming",p),("resolved",v)]:
                gap,cl,hi,count=contact_pairs(k,z[tri])
                result[lab]=dict(mm=round(gap*1000,5),below8=len(cl),strict_cross=len(hi),pairs=count)
                for marker in ("hem","knee"):
                    rows=markers[side][marker]
                    val=np.mean(local(z[rows]),axis=0)
                    result[lab][marker+"_sagittal_mm"]=round(float(val[2]*1000),5)
                    result[lab][marker+"_height_mm"]=round(float(val[1]*1000),5)
            kneepos=np.mean(local(body[k_vertex]),axis=0)
            result["knee_source_faces"]=n;result["kneecap_mm"]=round(float(kneepos[2]*1000),5)
            result["knee_joint_mm"]=round(float(local(e["joints"][a["manifest"]["jointNames"].index(side+"_knee")])[2]*1000),5)
            result["knee_vel_mps"]=(round((result["kneecap_mm"]-previous[side]["kneecap_mm"])*fps/1000,5) if previous else None)
            result["hem_vel_mps"]=(round((result["resolved"]["hem_sagittal_mm"]-previous[side]["resolved"]["hem_sagittal_mm"])*fps/1000,5) if previous else None)
            out[side]=result
        print(json.dumps(out,allow_nan=False),flush=True);previous=out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shape",choices=("athletic","tall_feminine"),default="athletic")
    parser.add_argument("--outfit",choices=("greek_chiton","roman_tunica"),default="greek_chiton")
    parser.add_argument("--frames",type=int,default=25)
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--isolated-exact-rank",action="store_true")
    parser.add_argument("--hem-length",type=float)
    parser.add_argument("--accelerated-nearest",action="store_true")
    parser.add_argument("--oracle-every",type=int,default=0)
    parser.add_argument("--force-free",action="store_true",help="Diagnostic only: ablate the built-in body-relative airflow")
    arg=parser.parse_args()
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified joint-aware body required")
    base=d.load_scene(ROOT/"presets"/"athletic_walk.json")
    scene=make_scene(arg.shape,a,base,arg.outfit)
    if arg.hem_length is not None:scene["character"]["wardrobe"]["hem_length"]=arg.hem_length
    if arg.accelerated_nearest:use_diagnostic_acceleration(arg.oracle_every)
    if arg.force_free:
        with patch.object(d.character,"wind_vector",lambda wind,t,velocity: np.zeros(3,np.float32)):
            run(a,scene,arg.shape,arg.frames,arg.fps,arg.isolated_exact_rank)
    else:
        run(a,scene,arg.shape,arg.frames,arg.fps,arg.isolated_exact_rank)
if __name__=="__main__":main()
