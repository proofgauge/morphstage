"""Source-based sleeve design necessary measurements on the fixed real GNM C/B/D pose.

No source change, motion solve, cloth candidate, or inference of physical
fabric properties. Compare exact material section paths, true plane slices
and planar no-stretch enclosure necessary bounds. The body pose itself
remains unaccepted.
"""
from pathlib import Path
import argparse,json,sys,hashlib,base64
from collections import Counter
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_overhead_local_material as M
import diagnose_actual_overhead_reach as H
import diagnose_overhead_projection_causes as I
from lib.gnm_io import load_gnm_asset
from export_gnm import _load_gnm
from lib import collide

DISTAL=(.20,.35,.50,.70,.90)
PROXIMAL=(.00,.05,.10,.15)
STATIONS=PROXIMAL+DISTAL
PLANE_EPS=1e-10  # numerical plane slice, not spacing or physical tolerance
GAP=.008
EPS=1e-5  # retain finite diagnostic band for numeric necessary shortage reporting

def unit(x):
    n=np.linalg.norm(x)
    if n<=1e-12:raise ValueError("degenerate axis")
    return x/n
def station(chain,f,reference=None,rotation=None):
    vectors=np.diff(chain,axis=0);lens=np.linalg.norm(vectors,axis=1)
    q=f*lens.sum();seg=0 if q<=lens[0] else 1
    axis=unit(vectors[seg]);u=chain[seg]+axis*(q-(0 if seg==0 else lens[0]))
    if reference is None:
        z=np.array([0.,0.,1.]);v=z-axis*(z@axis)
        if np.linalg.norm(v)<.1:v=np.array([1.,0.,0.])-axis*axis[0]
    else:
        v=rotation@reference["u"];v-=axis*(v@axis)
    v=unit(v);w=unit(np.cross(axis,v))
    return dict(center=u,axis=axis,u=v,v=w,seg=seg,distance=float(q),bone_lengths=lens)

def cross2(a,b):return float(a[0]*b[1]-a[1]*b[0])
def area2(X):
    return float(.5*np.sum(X[:,0]*np.roll(X[:,1],-1)-X[:,1]*np.roll(X[:,0],-1)))
def perimeter(X):
    return float(np.linalg.norm(np.roll(X,-1,axis=0)-X,axis=1).sum())
def project(X,frame):
    p=X-frame["center"];return np.stack([p@frame["u"],p@frame["v"]],axis=1)
def projection_depth(X,frame):return (X-frame["center"])@frame["axis"]
def contains_origin(poly):
    # Ray-crossing, boundary at the arm axis is unresolved.
    a=poly;b=np.roll(poly,-1,axis=0);d=b-a
    dot=np.einsum("ij,ij->i",d,d)
    t=np.clip(np.divide(-np.einsum("ij,ij->i",a,d),dot,out=np.zeros_like(dot),where=dot>0),0.,1.)
    near=np.min(np.linalg.norm(a+d*t[:,None],axis=1))
    if near<=PLANE_EPS:return None
    at=(a[:,1]>0)!=(b[:,1]>0)
    xx=np.divide((b[:,0]-a[:,0])*(-a[:,1]),b[:,1]-a[:,1],out=np.zeros(len(a)),where=b[:,1]!=a[:,1])+a[:,0]
    return bool(np.count_nonzero(at&(xx>0))%2)

def crosses(a,b,c,d):
    # Conservative static boundary ambiguity; near shared points count
    # for nonadjacent segment pairs so no simple-loop proof is fabricated.
    if np.any(np.maximum(a,b)<np.minimum(c,d)-PLANE_EPS) or np.any(np.maximum(c,d)<np.minimum(a,b)-PLANE_EPS):return False
    ab=b-a;cd=d-c
    x,y=cross2(ab,c-a),cross2(ab,d-a)
    z,w=cross2(cd,a-c),cross2(cd,b-c)
    eps=PLANE_EPS*max(np.linalg.norm(ab),np.linalg.norm(cd),PLANE_EPS)
    return ((x<=eps and y>=-eps) or (y<=eps and x>=-eps)) and ((z<=eps and w>=-eps) or (w<=eps and z>=-eps))
def simple_loop(X):
    if len(X)<3 or abs(area2(X))<=PLANE_EPS**2:return False
    n=len(X)
    for i in range(n):
        a,b=X[i],X[(i+1)%n]
        for j in range(i+1,n):
            if j-i==1 or (i==0 and j==n-1):continue
            if crosses(a,b,X[j],X[(j+1)%n]):return False
    return True
def loops_overlap(A,B):
    for i in range(len(A)):
      for j in range(len(B)):
        if crosses(A[i],A[(i+1)%len(A)],B[j],B[(j+1)%len(B)]):return True
    return False

def hull(points):
    # Convex hull in section plane, no copying model geometry.
    p=sorted(set(map(tuple,points.tolist())))
    if len(p)<3:return np.asarray(p,float)
    def chain(seq):
        s=[]
        for q in seq:
            q=np.asarray(q,float)
            while len(s)>=2 and cross2(s[-1]-s[-2],q-s[-1])<=0:s.pop()
            s.append(q)
        return s
    return np.stack(chain(p)[:-1]+chain(reversed(p))[:-1])

def slicing(points,triangles,frame,arm_weight):
    """Closed section components by undirected material edge IDs.
    No proximity welding / reconstruction. Plane-aligned vertices
    and non-degree-two components are explicit unresolved states.
    """
    points=np.asarray(points,float);triangles=np.asarray(triangles,int)
    d=projection_depth(points,frame);D=d[triangles]
    near=(abs(D)<=PLANE_EPS).any(1)
    relevant=(D.min(1)<=PLANE_EPS)&(D.max(1)>=-PLANE_EPS)
    degenerate=int((near&relevant).sum())
    strict=(D.min(1)<-PLANE_EPS)&(D.max(1)>PLANE_EPS)&~near
    nodes={};adj={};duplicate=0
    for f in triangles[strict]:
        edges=[]
        for i,j in ((0,1),(1,2),(2,0)):
            a,b=sorted((int(f[i]),int(f[j])))
            if d[a]*d[b]<0:
                t=d[a]/(d[a]-d[b]);nodes[(a,b)]=float(t);edges.append((a,b))
        assert len(edges)==2
        a,b=edges
        if b in adj.get(a,set()):duplicate+=1
        adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
    assert set(nodes)==set(adj)
    remaining=set(adj);result=[];open_count=0
    while remaining:
        seed=min(remaining);stack=[seed];group=set()
        while stack:
            i=stack.pop()
            if i in group:continue
            group.add(i);stack.extend(adj[i]-group)
        remaining-=group
        if any(len(adj[i])!=2 for i in group):
            open_count+=1;continue
        path=[seed];prev=None;cur=seed
        while True:
            nxt=min(adj[cur]-({prev} if prev is not None else set()))
            if nxt==seed:break
            if nxt in path:raise AssertionError("unexpected cyclic graph")
            path.append(nxt);prev,cur=cur,nxt
        assert len(path)==len(group)
        A=np.asarray(path,int);t=np.array([nodes[e] for e in path])
        P=points[A[:,0]]*(1-t[:,None])+points[A[:,1]]*t[:,None]
        UV=project(P,frame)
        isolated=bool((arm_weight[A]>=.5).all())
        result.append(dict(edges=A,weights=t,xyz=P,uv=UV,perimeter_m=perimeter(P),
            arm_only=isolated,arm_nodes_fraction=float(np.mean((arm_weight[A]>=.5).all(1))),
            simple=simple_loop(UV),inside=contains_origin(UV),nodes=len(A)))
    candidates=[i for i,r in enumerate(result) if r["inside"] is True]
    good=None;reason="no_unique_component_containing_axis"
    if len(candidates)==1:
        i=candidates[0];r=result[i]
        if not r["simple"]:reason="axis_component_is_not_simple"
        elif not r["arm_only"]:reason="axis_component_is_not_pure_right_arm_source"
        elif degenerate or duplicate:reason="slice_has_plane_degeneracy_or_duplicate"
        elif any(loops_overlap(r["uv"],q["uv"]) for j,q in enumerate(result) if j!=i):reason="axis_component_overlaps_other_closed_component"
        else:
            good=r;reason="closed_simple_arm_component"
    return dict(loops=result,good=good,reason=reason,open_components=open_count,
        degeneracy_faces=degenerate,duplicate_segments=duplicate,strict_slice_faces=int(strict.sum()))

def track(loop,positions,frame):
    A=loop["edges"];t=loop["weights"]
    P=positions[A[:,0]].astype(float)*(1-t[:,None])+positions[A[:,1]].astype(float)*t[:,None]
    uv=project(P,frame)
    return dict(xyz=P,uv=uv,length_mm=perimeter(P)*1000,projected_perimeter_mm=perimeter(uv)*1000,
        width_mm=(np.ptp(uv,axis=0)*1000).tolist(),station_distance_max_mm=float(abs(projection_depth(P,frame)).max()*1000),
        projected_simple=simple_loop(uv),axis_inside=contains_origin(uv))

def metrics(section):
    return dict(reason=section["reason"],strict_slice_faces=section["strict_slice_faces"],closed_loops=len(section["loops"]),open_components=section["open_components"],plane_degeneracy_faces=section["degeneracy_faces"],
      components=[dict(nodes=l["nodes"],arm_only=l["arm_only"],arm_nodes_fraction=l["arm_nodes_fraction"],simple=l["simple"],axis_inside=l["inside"],perimeter_mm=l["perimeter_m"]*1000) for l in section["loops"]])
def strip(rec):
    return {k:v for k,v in rec.items() if k not in ("xyz","uv")}
def needed(loop):
    P=hull(loop["uv"]);assert len(P)>=3
    ph=perimeter(P);width=np.ptp(P,axis=0)
    # Planar closed simple cloth curve enclosing true body cross-section
    # with positive finite 8-mm separation. Convex hull plus disk bound.
    W=width+2*GAP;circ=ph+2*np.pi*GAP
    return dict(hull=P,min_circumference_mm=circ*1000,min_width_mm=(W*1000).tolist(),
                min_length_from_both_widths_mm=2*float(np.linalg.norm(W))*1000,skin_hull_perimeter_mm=ph*1000,skin_width_mm=(width*1000).tolist())
def necessary(restloop,lowertrack,raisedtrack,lowneed,highneed):
    length=restloop["perimeter_m"]*1000
    # Lower same-material projected width is the user's preserve-width
    # proxy; as a planar, colocated loop model only.
    target=np.asarray(lowertrack["width_mm"])
    req=np.maximum(lowneed["min_width_mm"],highneed["min_width_mm"])
    C=max(lowneed["min_circumference_mm"],highneed["min_circumference_mm"],2*np.linalg.norm(req))
    return dict(rest_material_loop_length_mm=length,preserved_width_proxy_mm=target.tolist(),required_width_over_sampled_poses_mm=req.tolist(),
      floor_circumference_mm=float(C),circumference_slack_mm=float(length-C),width_slack_mm=(target-req).tolist(),
      circumference_impossible_in_planar_nonstretch_model=bool(length<C-EPS*1000),
      width_impossible_in_planar_preserve_lower_model=bool((target<req-EPS*1000).any()),
      simultaneous_model_proof_limited=True,not_a_full_cloth_feasibility_proof=True)

def local_witness(section_tracks,body_sections,body_points,skin,frames):
    """One actual fixed-material section .20, not a new pattern.
    Every finite segment vs all skin faces, and projected body hull
    containment. Establish only the scoped loop witness, not its whole
    incident cloth or other stations."""
    result={}
    for lab in ("lower","raised"):
        if lab not in section_tracks or body_sections[lab]["good"] is None:return None
        q=section_tracks[lab];P=q["xyz"];uv=q["uv"]
        skin_tri=np.asarray(body_points[lab],float)[skin]
        g=[I.gap_segment(P[k],P[(k+1)%len(P)],skin_tri) for k in range(len(P))]
        hull_uv=hull(body_sections[lab]["good"]["uv"])
        contain=all(contains_origin(uv-v) is True for v in hull_uv)
        minv=[v["min_mm"] for v in g if v["min_mm"] is not None]
        result[lab]=dict(segment_count=len(P),contain_all_body_hull_vertices=contain,projected_simple=q["projected_simple"],
             strict_edge_body_hits=sum(k["strict_hits"] for k in g),body_deficit_pairs=sum(k["deficits"] for k in g),
             min_queried_body_gap_mm=min(minv) if minv else None,
             expanded_body_AABB_candidates=sum(k["near_faces"] for k in g),
             station_nonplanarity_mm=q["station_distance_max_mm"],circumference_mm=q["length_mm"],width_mm=q["width_mm"])
    result["material_period_change_lower_to_raised_mm"]=abs(result["raised"]["circumference_mm"]-result["lower"]["circumference_mm"])
    result["max_width_change_lower_to_raised_mm"]=float(np.max(abs(np.asarray(result["raised"]["width_mm"])-result["lower"]["width_mm"])))
    result["local_loop_only_meets_measured_requirements"]=bool(all(k["contain_all_body_hull_vertices"] and k["projected_simple"] and k["strict_edge_body_hits"]==0 and k["body_deficit_pairs"]==0 and k["station_nonplanarity_mm"]<=EPS*1000 for k in (result["lower"],result["raised"])) and result["material_period_change_lower_to_raised_mm"]<=EPS*1000 and result["max_width_change_lower_to_raised_mm"]<=EPS*1000)
    result["not_incident_faces_or_full_garment_clearance"]=True
    return result

def controls():
    # Closed square prism crossing a plane at y=0. Stable material
    # edge identities and true closed perimeter .4m.
    P=np.array([[x,y,z] for y in (-.1,.1) for x,z in ((-.05,-.05),(.05,-.05),(.05,.05),(-.05,.05))])
    T=[]
    for k in range(4):
        b=(k+1)%4;T.extend([(k,b,k+4),(b,b+4,k+4)])
    frame=station(np.array([[0,-.1,0.],[0,.1,0.],[0,.2,0.]]),1/3)
    sec=slicing(P,np.array(T),frame,np.ones(len(P)));g=sec["good"]
    assert g is not None and abs(g["perimeter_m"]-.4)<1e-12
    n=needed(g);assert abs(n["min_circumference_mm"]-(.4+2*np.pi*.008)*1000)<1e-10
    assert np.allclose(n["min_width_mm"],[116.,116.])
    old=track(g,P,frame);assert abs(old["length_mm"]-400)<1e-9
    pt=necessary(g,old,old,n,n);assert pt["circumference_impossible_in_planar_nonstretch_model"] and pt["width_impossible_in_planar_preserve_lower_model"]
    # open strip not declared simple/closed enclosure
    bad=slicing(P,np.array(T[:-2]),frame,np.ones(len(P)));assert bad["good"] is None and bad["open_components"]>0
    assert not simple_loop(np.array([[0.,0.],[1.,1.],[0.,1.],[1.,0.]]))
    print(json.dumps({"phase":"controls","closed_prism_loop_mm":400.,"offset_min_circumference_mm":n["min_circumference_mm"],"width_bound_mm":n["min_width_mm"],"open_strip_rejected":True,"selfcross_rejected":True,"restricted_impossibility_positive":True}),flush=True)

def inspect(source,D,ep,scene,state,draw=False,stations=STATIONS):
    lo=M.evaluate(source,D,ep,scene,state,False);hi=M.evaluate(source,D,ep,scene,state,True)
    al,ah=M.top(lo),M.top(hi)
    for k in ("positions","sources","indices","skin_index","skin_weight"):assert np.array_equal(al[k],ah[k]),k
    assert np.array_equal(lo["rest"],hi["rest"])
    names=source["manifest"]["jointNames"];bind=hi["asset"]["joint_bind"]
    chain0=M.arm_chain(bind,names,"right");chains={"rest":chain0,"lower":M.arm_chain(lo["joints"],names,"right"),"raised":M.arm_chain(hi["joints"],names,"right")}
    bones=[names.index("right_arm"),names.index("right_elbow")]
    aw,hw,_=M.skin_group(source,"right");aw=np.where(hw>=.5,0.,aw)
    garment_aw=aw[al["sources"]]
    skin=source["parts"]["skin"].reshape(-1,3).astype(int);T=al["indices"].reshape(-1,3).astype(int)
    bodies={"rest":lo["rest"],"lower":lo["body"],"raised":hi["body"]};clothes={"rest":al["positions"],"lower":al["posed"],"raised":ah["posed"]}
    result=dict(phase="fixture",actual_135=True,source_revision="prior C/B/D",static_only=True,legacy_lower=M.assert_gate(lo),legacy_raised=M.assert_gate(hi),frames=[])
    sel,prog,tracks,Er,free=M.material_selection(source,al)
    result["longitudinal_paths_mm"]={k:{lab:dict(polyline=M.track_mm(C[ii]),endpoint_chord=float(np.linalg.norm(C[ii][-1].astype(float)-C[ii][0].astype(float))*1000)) for lab,C in clothes.items()} for k,ii in tracks.items()}
    result["chain_bone_lengths_mm"]={k:(np.linalg.norm(np.diff(c,axis=0),axis=1)*1000).tolist() for k,c in chains.items()}
    plots=[]
    for f in stations:
        rr=station(chain0,f);frames={"rest":rr}
        for lab,e in (("lower",lo),("raised",hi)):
            # Pose-frame transport through the actual corresponding arm
            # bone rotation, then project to the actual geometric axis.
            frames[lab]=station(chains[lab],f,rr,e["rotations"][bones[rr["seg"]]])
        rows={"station":f,"segment":"upper_arm" if rr["seg"]==0 else "forearm","poses":{}}
        body_sec={lab:slicing(bodies[lab],skin,frame,aw) for lab,frame in frames.items()}
        cloth_sec={lab:slicing(clothes[lab],T,frame,garment_aw) for lab,frame in frames.items()}
        material=cloth_sec["rest"]["good"]
        tracked={lab:track(material,clothes[lab],frames[lab]) for lab in frames} if material is not None else {}
        needs={}
        for lab in frames:
            body=body_sec[lab];gar=cloth_sec[lab];g=body["good"];cloth=gar["good"]
            if g is not None:needs[lab]=needed(g)
            rows["poses"][lab]=dict(body=metrics(body),cloth_actual_slice=metrics(gar),
                body_bound={k:v for k,v in needs[lab].items() if k!="hull"} if lab in needs else None,
                cloth_slice_width_mm=(np.ptp(cloth["uv"],axis=0)*1000).tolist() if cloth is not None else None,
                tracked_material_loop=strip(tracked[lab]) if lab in tracked else None)
        if material is not None and all(x in needs for x in ("lower","raised")):
            rows["necessary_planar_model"]=necessary(material,tracked["lower"],tracked["raised"],needs["lower"],needs["raised"])
        else:rows["necessary_planar_model"]=None
        rows["fixed_material_section_reason"]=cloth_sec["rest"]["reason"]
        if f==.20 and material is not None:
            rows["constructive_existing_loop_witness"]=local_witness(tracked,body_sec,bodies,skin,frames)
        result["frames"].append(rows)
        plots.append((f,body_sec,cloth_sec,tracked,needs,frames))
        print(json.dumps({"phase":"section","result":rows},allow_nan=False),flush=True)
    print(json.dumps({k:v for k,v in result.items() if k!="frames"},allow_nan=False),flush=True)
    if draw:draw_plots(lo,hi,[p for p in plots if p[0] in PROXIMAL+(.20,.90)])
def draw_plots(lo,hi,plots):
    from PIL import Image,ImageDraw
    from io import BytesIO
    from test_gnm_visual_diagnostic import _project,_meshes
    # Rows stations, columns rest/lower/raised. Fixed dimension scale for
    # all views; use actual source section loops/derived hull, no raw export.
    W,Hh=1200,218+270*len(plots)+16;im=Image.new("RGB",(W,Hh),(32,36,44));d=ImageDraw.Draw(im)
    d.text((15,12),"ACTUAL GNM 135° RESEARCH | upper arm & forearm section diagnosis — NOT A CLOTHING PASS",fill="white")
    # small upper-body legacy pose thumbnails, same fixed renderer aperture.
    for x,e,title,lab in ((10,lo,"LOWER LEGACY","lower"),(245,hi,"135° LEGACY","raised")):
        p=_project(_meshes(e),0,width=225,height=245)[:150]
        im.paste(Image.fromarray(p),(x,36));d.text((x,188),title,fill="white")
        for f,bs,cs,trackd,needs,frames in plots:
            c=frames[lab]["center"];scale=(245-16)/2.;xx=x+225/2+c[0]*scale;yy=36+245-8-c[1]*scale
            if x<=xx<x+225 and 36<=yy<186:
                d.ellipse((xx-2,yy-2,xx+2,yy+2),fill=(235,217,100));d.text((xx+4,yy),f"{f:.2f}",fill=(235,217,100))
    d.text((505,45),"Blue: actual cloth section  |  Tan: skin slice",fill=(210,215,220))
    d.text((505,65),"Cyan: same neutral material cross-section transported",fill=(70,220,225))
    d.text((505,85),"Yellow: convex hull of actual skin loop, no offset",fill=(225,215,110))
    d.text((505,105),"Dashed axes: actual bone-normal plane",fill=(180,180,185))
    d.text((505,125),"Only closed simple arm-source components qualify for bounds.",fill=(210,215,220))
    for k,(f,bs,cs,trackd,needs,frames) in enumerate(plots):
        y=218+k*270
        for i,lab in enumerate(("rest","lower","raised")):
            x=i*400;cx=x+200;cy=y+128;scale=500 if f<.20 else 950 # shared among all three poses at a station
            d.rectangle((x+4,y+4,x+396,y+264),outline=(65,72,83))
            d.text((x+12,y+9),f"station {f:.2f} | {lab}",fill="white")
            d.line((cx-155,cy,cx+155,cy),fill=(65,68,80));d.line((cx,cy-90,cx,cy+90),fill=(65,68,80))
            def line(poly,color,width=2):
                pts=[(float(cx+z[0]*scale),float(cy-z[1]*scale)) for z in poly]
                # Draw only within the declared plot aperture; if an
                # extended torso loop spills out, mark unavailable instead
                # of clipping it invisibly into another panel.
                if pts and all(x+5<=p[0]<=x+395 and y+22<=p[1]<=y+242 for p in pts):
                    d.line(pts+[pts[0]],fill=color,width=width)
            if bs[lab]["good"] is not None:line(bs[lab]["good"]["uv"],(214,179,142),3)
            else:
                for l in bs[lab]["loops"]:
                    if l["inside"] is True:line(l["uv"],(230,143,120),2)
            if cs[lab]["good"] is not None:line(cs[lab]["good"]["uv"],(95,140,230),2)
            else:
                for l in cs[lab]["loops"]:
                    if l["inside"] is True:line(l["uv"],(173,115,200),2)
            if lab in trackd:line(trackd[lab]["uv"],(40,215,218),2)
            if lab in needs:
                line(needs[lab]["hull"],(224,214,118),1)
                d.text((x+12,y+234),f"skin+8mm min P {needs[lab]['min_circumference_mm']:.1f}mm",fill=(230,220,128))
            if bs[lab]["good"] is None:d.text((x+8,y+222),"skin: "+bs[lab]["reason"].replace("_"," ")[:52],fill=(230,143,120))
            if cs[lab]["good"] is None:d.text((x+8,y+246),"cloth: "+cs[lab]["reason"].replace("_"," ")[:52],fill=(230,143,120))
            d.line((x+20,y+207,x+20+.1*scale,y+207),fill=(205,205,205),width=2);d.text((x+20,y+210),"100mm",fill=(205,205,205))
    im.thumbnail((960,1500));buffer=BytesIO();im.save(buffer,format="JPEG",quality=75,optimize=True);data=buffer.getvalue()
    print(json.dumps({"phase":"visual","width":im.width,"height":im.height,"sha256":hashlib.sha256(data).hexdigest(),"jpeg_base64":base64.b64encode(data).decode()}),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--weights",type=Path);p.add_argument("--asset-dir",type=Path);p.add_argument("--controls-only",action="store_true");p.add_argument("--draw",action="store_true");p.add_argument("--scope",choices=("all","proximal","distal"),default="all");a=p.parse_args()
    controls()
    if a.controls_only:return
    if a.weights is None or a.asset_dir is None:raise SystemExit("authorized original weights and pack required")
    old=load_gnm_asset(a.asset_dir);model=_load_gnm(a.weights)
    source,_,_=H.prepare_poisson_candidate(model,old);D,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]=="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    inspect(source,D,ep,scene,profiles["athletic"],a.draw,STATIONS if a.scope=="all" else PROXIMAL if a.scope=="proximal" else DISTAL)
if __name__=="__main__":main()
