"""Read-only sport waist stand-off attribution; no mesh edits, network, or files.

Measures projected material stand-off on corresponding anatomical source
rows, not a nearest-surface clearance or a real-world garment measurement.
"""
from __future__ import annotations
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import copy
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import diagnose_sport_waist_ease as d
from lib.sport_continuous_hem import build_plan

def top(layers):
    return next(x for x in layers if x["name"] == "top")

def project(delta, normal):
    return np.einsum("ij,ij->i", np.asarray(delta, float), normal) * 1000

def stats(values):
    return {key: round(float(x), 3) for key, x in zip(("p05","median","p95","mean"), [*np.quantile(values,[.05,.5,.95]), np.mean(values)], strict=True)}

def section_widths(tri, connected, material_y, marks, surfaces):
    """Closed material isolines on the same source faces, never a free fit to the output.
    Degrees of freedom: body and garment use the exact same edge interpolation.
    These are axis spans and XZ/3D perimeter, not garment sizes on a person.
    """
    faces=tri[connected[tri].all(axis=1)]
    rows=[]
    for height in marks:
        pos=material_y[faces]>=height
        cross=faces[pos.any(axis=1)&~pos.all(axis=1)]
        links={}
        for face in cross:
            edges=[]
            for u,v in zip(face,np.roll(face,-1),strict=True):
                if (material_y[u]>=height)!=(material_y[v]>=height):
                    edges.append(tuple(sorted((int(u),int(v)))))
            assert len(edges)==2
            a,b=edges
            links.setdefault(a,[]).append(b);links.setdefault(b,[]).append(a)
        # Failure is explicit: never summarize a broken or disconnected ring.
        if not links or not all(len(n)==2 for n in links.values()):
            raise RuntimeError(f"Nonclosed material contour at {height}")
        ordered=[]; key=min(links); prev=None
        while True:
            ordered.append(key)
            nxt=next(v for v in links[key] if v!=prev)
            prev,key=key,nxt
            if key==ordered[0]:break
            if len(ordered)>len(links):raise RuntimeError("Open traversal")
        if len(ordered)!=len(links):raise RuntimeError("Multiple contour components")
        a,b=np.asarray(ordered).T
        blend=((height-material_y[a])/(material_y[b]-material_y[a]))[:,None]
        metrics={}
        for name, pts in surfaces.items():
            v=pts[a]*(1-blend)+pts[b]*blend
            span=np.ptp(v,axis=0)*1000;line=np.roll(v,1,axis=0)-v
            metrics[name]={k:round(float(val),3) for k,val in
                           (("width_x_mm",span[0]),("depth_z_mm",span[2]),
                            ("xz_mm",np.linalg.norm(line[:,[0,2]],axis=1).sum()*1000),
                            ("length_mm",np.linalg.norm(line,axis=1).sum()*1000))}
        rows.append(dict(material_height_mm=height,intersections=len(ordered),**metrics))
    return rows

def measure(asset, base, label, clip, morphs, wind):
    scene = copy.deepcopy(base)
    scene["animation"]["clip"] = clip
    scene["character"]["morphs"] = morphs
    if wind is not None:
        scene["wind"] = wind
    captured = {}
    fit = d.wardrobe.fit_sport_waist_ease
    couple = d.character.couple_shell_wind
    collide = d.character.resolve_garment_collisions

    def trace_ease(a, body, upper, lower):
        captured["pre_ease"] = upper["positions"].copy()
        return fit(a, body, upper, lower)

    def trace_couple(layers):
        t = top(layers)
        captured["wind_delta_local"] = t["posed"] - t["skinned"]
        return couple(layers)

    def trace_collision(body, normals, skin, layers, joints, names):
        captured["pre_collision"] = top(layers)["posed"].copy()
        out = collide(body,normals,skin,layers,joints,names)
        captured["post_collision"] = top(out)["posed"].copy()
        return out

    with ExitStack() as ctx:
        for obj, name, val in [(d.character,"get_asset",lambda:asset),(d.character,"_WIND_STATE",{}),(d.plant,"_STATE",{}),
                               (d.wardrobe,"fit_sport_waist_ease",trace_ease),(d.character,"couple_shell_wind",trace_couple),
                               (d.character,"resolve_garment_collisions",trace_collision)]:
            ctx.enter_context(patch.object(obj,name,val))
        e = d.character.evaluate_character(scene,.36)

    t = top(e["layers"])
    b = next(l for l in e["layers"] if l["name"] == "bottom")
    plan = build_plan(asset,t,b)
    ts = t["sources"]
    rn = np.asarray(asset["normals"][ts],float)
    rn /= np.linalg.norm(rn,axis=1,keepdims=True)
    an = d._collision_normals(e)[ts].astype(float)
    an /= np.linalg.norm(an,axis=1,keepdims=True)
    rest = e["rest"][ts]
    body = e["body"][ts]
    offset = .018 + e["wardrobe"]["drape"] * .016
    shell = np.asarray(rest + rn * offset, np.float32)
    orient = np.asarray(getattr(e["pose"],"orient",np.zeros(3)),np.float32)
    delta = d.character.orient_points(captured["wind_delta_local"],np.zeros(3,np.float32),orient)
    premat = captured["pre_ease"]
    final = project(t["posed"]-body,an)
    collision = project(captured["post_collision"]-captured["pre_collision"],an)
    gust = project(delta,an)
    resttotal = project(t["positions"]-rest,rn)
    stages = dict(shell=project(shell-rest,rn),fold=project(premat-shell,rn),
                  ease=project(t["positions"]-premat,rn),rest=resttotal,
                  rig=final-resttotal-collision-gust,wind=gust,collision=collision,final=final)
    # Every factor must be the actual material delta; do not accidentally
    # count collar or another fit as a cloth fold in this waist diagnostic.
    folded = d.wardrobe._apply_folds(shell,e["wardrobe"]["drape"])
    names = asset["manifest"]["jointNames"]; bind = asset["joint_bind"]
    hy = bind[names.index("hips"),1] + .45*(bind[names.index("spine_1"),1]-bind[names.index("hips"),1])
    y = (asset["positions"][ts,1] - hy)*1000
    tri,edges,_ = d._edges_and_loops(t["indices"],len(ts))
    connected = np.isfinite(d._distances(asset["positions"][ts],edges,plan["waist"],.25))
    region = connected & (y>=-13) & (y<150)
    np.testing.assert_allclose(folded[region],premat[region],rtol=0,atol=2e-7)
    # Scope the rest/posed anatomy itself separately from cloth offsets.
    # Neutral X or Z normal selects anatomical sectors, never world direction.
    sectors = np.where(np.abs(rn[:,0])>=np.abs(rn[:,2]),"side",np.where(rn[:,2]>=0,"front","back"))
    bounds = [-13,0,15,30,45,65,90,120,150]
    rows=[]
    for low, high in zip(bounds[:-1],bounds[1:],strict=True):
        for sec in ("all","front","back","side"):
            ix = region & (y>=low)&(y<high)
            if sec!="all": ix &= sectors==sec
            if not ix.any():continue
            rows.append(dict(height_mm=[low,high],sector=sec,n=int(ix.sum()),**{k:stats(v[ix]) for k,v in stages.items()}))
    return dict(shape=label,clip=clip,t=.36,wind=e["wind"],drape=e["wardrobe"]["drape"],
                offset_mm=round(offset*1000,3),bins=rows,\
                contours=section_widths(tri,connected,y,[15.,30.,45.,65.,90.,120.],\
                    {"rest_body":rest,"rest_shell":shell,"rest_folds":premat,"rest_eased":t["positions"],\
                     "posed_body":body,"posed_outfit":t["posed"]}))

def main():
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified morph-aware pack required")
    base=d.load_scene(ROOT/"presets"/"athletic_walk.json")
    shapes=d.profiles(a);shapes["athletic"]=base["character"]["morphs"]
    zero=dict(strength=0,gust=0,turbulence=0,direction_deg=40)
    strong=dict(strength=.8,gust=.35,turbulence=.25,direction_deg=40)
    for label,clip,w in [("athletic","walk_cycle",None),("athletic","walk_cycle",zero),
                         ("athletic","walk_cycle",strong),("athletic","pray_orans",strong),
                         ("short_heavy","walk_cycle",strong),("broad_muscular","walk_cycle",strong)]:
        print(json.dumps(measure(a,base,label,clip,shapes[label],w),allow_nan=False),flush=True)

if __name__=="__main__":main()
