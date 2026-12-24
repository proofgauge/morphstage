"""REJECTED waist-gather experiment. Never imported by production code.

Local, derived-only diagnostics on an already-authorized real pack.
The trial keeps the original reference wind and paired material displacement.
Its strong-wind check is expected to fail. No new dependencies or writes.
"""
import numpy as np
import copy,sys,json
from unittest.mock import patch
import diagnose_sport_waist_ease as d
from lib.sport_continuous_hem import build_plan,apply_plan

def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def elastic_relax(ids,mask,rows,states,rest_edges,normal,target,alpha):
    """Matrix-free Gauss-Newton relative edge preservation, soft normal target.
    Both layers share one relative translation for shared material rows.
    Zero outside the local chart preserves the surrounding incoming pattern.
    """
    active=np.flatnonzero(mask); n=len(active)
    mapped=np.full(len(ids),n,dtype=np.int64); mapped[active]=np.arange(n)
    a,b,orig=[],[],[]
    for ref,layer_rows,edges in zip(states,rows,rest_edges,strict=True):
        union=layer_rows[edges]; use=mask[union].any(1)
        edges=edges[use];union=union[use]
        a.extend(mapped[union[:,0]]);b.extend(mapped[union[:,1]])
        orig.extend(ref[edges[:,0]].astype(float)-ref[edges[:,1]])
    a,b,orig=np.array(a),np.array(b),np.array(orig);length=np.linalg.norm(orig,axis=1)
    wt=(.017/np.maximum(.004,length))**2
    delta=target[active].copy();normals=normal[active];tar=delta.copy()
    def prod(U,V):return np.einsum('ij,ij->i',U,V)
    def scatter(e):
        return np.column_stack([np.bincount(a,weights=e[:,k],minlength=n+1)[:n]-
                                np.bincount(b,weights=e[:,k],minlength=n+1)[:n] for k in range(3)])
    def ext(v):return np.vstack((v,np.zeros((1,3))))
    def reg(v):
        return alpha*(.035*v+.965*normals*prod(normals,v)[:,None])
    for step in range(7):
        p=ext(delta);edge=orig+p[a]-p[b];l=np.linalg.norm(edge,axis=1);N=edge/l[:,None]
        g=scatter(((l-length)*wt)[:,None]*N)+reg(delta-tar)
        def H(v):
            p=ext(v);dot=prod(p[a]-p[b],N)
            return scatter((dot*wt)[:,None]*N)+reg(v)+1e-6*v
        x=np.zeros_like(delta);r=-g;v=r.copy();rr=np.sum(r*r)
        for _ in range(150):
            z=H(v);den=np.sum(v*z)
            if rr<=1e-18 or den<=1e-24:break
            t=rr/den;x+=t*v;r-=t*z;nx=np.sum(r*r);v=r+(nx/rr)*v;rr=nx
        delta+=x
        if np.max(np.linalg.norm(x,axis=1))<1e-7:break
    out=np.zeros((len(ids),3));out[active]=delta
    return out

def solve(a,e,amp,alpha=None,diagonal=0.):
    top=next(l for l in e["layers"] if l["name"]=="top")
    bot=next(l for l in e["layers"] if l["name"]=="bottom")
    ts=top["sources"];bs=bot["sources"]
    full=np.unique(np.concatenate((ts,bs))); it=np.searchsorted(full,ts);ib=np.searchsorted(full,bs)
    ref=np.asarray(e["rest"][full],float);n=np.asarray(a["normals"][full],float);n/=np.linalg.norm(n,axis=1,keepdims=True)
    drape=e["wardrobe"]["drape"]; off=.018+drape*.016
    shell=np.asarray(ref+off*n,np.float32)
    authored=d.wardrobe._apply_folds(shell,drape)-shell
    # Use the material's own established signed fold; no random new wrinkles.
    wave=np.einsum("ij,ij->i",authored,n)
    diagonal_weight=np.clip(2*np.abs(n[:,0]*n[:,2])/np.maximum(1e-8,n[:,0]**2+n[:,2]**2),0,1)
    wave=wave*diagonal_weight**diagonal
    names=a["manifest"]["jointNames"];j=a["joint_bind"]
    cut=j[names.index("hips"),1]+.45*(j[names.index("spine_1"),1]-j[names.index("hips"),1])
    y=a["positions"][full,1]-cut
    blend=smooth((y+.070)/.055)*(1-smooth((y-.036)/.06))
    plan=build_plan(a,top,bot)
    te=np.unique(np.sort(np.concatenate([top["indices"].reshape(-1,3)[:,x] for x in ([0,1],[1,2],[2,0])]),axis=1),axis=0)
    be=np.unique(np.sort(np.concatenate([bot["indices"].reshape(-1,3)[:,x] for x in ([0,1],[1,2],[2,0])]),axis=1),axis=0)
    T=top['positions'];B=bot['positions'];tr=plan['loop']
    def outline(t,b):
        return apply_plan(plan,t,b)[tr].astype(float)
    def per(x):return float(np.linalg.norm(x-np.roll(x,1,axis=0),axis=1).sum())
    L=per(outline(T,B))
    def at(bias):
        disp=blend[:,None]*(amp*wave-bias)[:,None]*n
        return np.asarray(T+disp[it],np.float32),np.asarray(B+disp[ib],np.float32)
    lo,hi=-.03,.03
    r0=per(outline(*at(lo)))-L;r1=per(outline(*at(hi)))-L
    if r0*r1>=0:raise ValueError("Unbracketed perimeter")
    for _ in range(32):
        m=(lo+hi)/2
        if per(outline(*at(m)))>L:lo=m
        else:hi=m
    bias=(lo+hi)/2;t,b=at(bias)
    if alpha is not None:
        target=blend[:,None]*(amp*wave-bias)[:,None]*n
        disp=elastic_relax(full,blend>1e-6,(it,ib),(T,B),(te,be),n,target,alpha)
        t=np.asarray(T+disp[it],np.float32);b=np.asarray(B+disp[ib],np.float32)
    import diagnose_sport_waist_volume as v
    tri,ed,_=d._edges_and_loops(top["indices"],len(ts))
    connected=np.isfinite(d._distances(a["positions"][ts],ed,plan["waist"],.25))
    sections=v.section_widths(tri,connected,y[it]*1000,[15,30,45,65,90,120],{"old":T,"new":t})
    across=[dict(y=q["material_height_mm"],**{k:round(q["new"][k]-q["old"][k],3) for k in ("width_x_mm","depth_z_mm","length_mm")}) for q in sections]
    axial=float((np.ptp(t[:,1])-np.ptp(T[:,1]))*1000)
    cut0,cut1=outline(T,B),outline(t,b)
    def edge(old,new,edges):
        x=np.linalg.norm(old[edges[:,0]]-old[edges[:,1]],axis=1)
        z=np.linalg.norm(new[edges[:,0]]-new[edges[:,1]],axis=1)
        changed=np.any(old!=new,axis=1)[edges].any(1)
        strain=np.abs(z[changed]/x[changed]-1)
        return {'local_edge_abs_strain_pct':list(np.round(np.quantile(strain,[.5,.95,1])*100,3)),
                'local_edges':int(changed.sum()),'over_1pct':int((strain>.01).sum()),
                'max_edge_change_mm':round(float(np.abs(z[changed]-x[changed]).max()*1000),3)}
    def diff(t,b):
        ti,bi=np.intersect1d(ts,bs,return_indices=True)[1:]
        return np.einsum('ij,ij->i',t[ti]-b[bi],n[it[ti]])*1000
    orig_gap=diff(T,B);new_gap=diff(t,b)
    info=dict(amp=amp,diagonal=diagonal,alpha=alpha,material_sections=across,total_axial_span_change_mm=axial,mean_perimeter_compensation_mm=bias*1000,cut_perimeter_delta_mm=(per(cut1)-L)*1000,
              physical_hem_delta_mm=(per(t[plan["waist"]])-per(T[plan["waist"]]))*1000,
              cut_mean_height_diff_mm=float((cut1[:,1].mean()-cut0[:,1].mean())*1000),
              cut_width_depth_change_mm=list(np.round((np.ptp(cut1,axis=0)-np.ptp(cut0,axis=0))[[0,2]]*1000,3)),
              shared_gap_min_mm=round(float(new_gap.min()),5),shared_gap_max_drift_mm=round(float(np.abs(orig_gap-new_gap).max()),5),
              top=edge(T,t,te),bottom=edge(B,b,be))
    return t,b,info
import diagnose_sport_waist_ease as d
from lib import sport_waist_ease as ease
from unittest.mock import patch
import numpy as np,sys,copy,json,time
def evaluate(scene,a,on):
    original=d.character.build_wardrobe
    diag={}
    def fitted(asset,body,w,**kw):
        layers=original(asset,body,w,**kw)
        if not on:return layers
        t=next(l for l in layers if l['name']=='top')
        lo=next(l for l in layers if l['name']=='bottom')
        nt,nb,r=solve(asset,{'rest':body,'layers':layers,'wardrobe':w},1.5,.001,1)
        diag.update(r)
        for l,pos in ((t,nt),(lo,nb)):
            # Material wind remains sampled in the untouched original coordinates.
            old=l['positions'].copy();prev=l.get('_fit_wind_reference')
            if prev is not None:old[prev[0]]=prev[1]
            ref=ease.material_reference(old,pos,l['skin_index'],l['skin_weight'])
            if ref is not None:l['_fit_wind_reference']=ref
            l['positions']=pos
        return layers
    with patch.object(d.character,'get_asset',lambda:a),patch.object(d.character,'build_wardrobe',fitted),patch.object(d.character,'_WIND_STATE',{}),patch.object(d.plant,'_STATE',{}):
        return d.character.evaluate_character(scene,.36),diag
def check(a,scene,k):
    E,_=evaluate(scene,a,False);F,fit=evaluate(scene,a,True)
    np.testing.assert_array_equal(E['body'],F['body'])
    A={l['name']:l for l in E['layers']};B={l['name']:l for l in F['layers']}
    skin=a['parts']['skin'];tri=skin.reshape(-1,3)
    print(json.dumps({'case':k,'stage':'fit','summary':fit}),flush=True)
    for lab in ('positions','posed'):
        body=E['body'] if lab=='posed' else E['rest']
        n=d.recompute_normals(body,a['indices'])
        for garment in ('top','bottom'):
            old,new=A[garment],B[garment];t=old['indices'].reshape(-1,3)
            assert np.array_equal(t,new['indices'].reshape(-1,3))
            x,y=old[lab],new[lab]
            change=(np.linalg.norm(x-y,axis=1)>1.e-7); tmask=change[t].any(axis=1)
            p,s=d.samples(x,t,tmask);q,ss=d.samples(y,t,tmask)
            body_gap=d.clearance(p,q,body,tri,n,d.collide.BODY_CLEARANCE,old['sources'][s])
            self0=set(d.strict_crossing_pairs(x,t,tmask,np.ones(len(t),bool)));self1=set(d.strict_crossing_pairs(y,t,tmask,np.ones(len(t),bool)))
            body0=d.mesh_crossings(x,t[tmask],body,tri);body1=d.mesh_crossings(y,t[tmask],body,tri)
            normal=lambda h:np.cross(h[t[:,1]]-h[t[:,0]],h[t[:,2]]-h[t[:,0]])
            inv=int((np.einsum('ij,ij->i',normal(x),normal(y))[tmask]<0).sum())
            out={'case':k,'stage':lab,'garment':garment,'changed':int(change.sum()),'body_gap':body_gap,'new_self':len(self1-self0),'new_body':len(body1-body0),'reversed':inv}
            print(json.dumps(out),flush=True)
            if any(body_gap[v] for v in ('introduced_deficit','introduced_inside','missing')) or out['new_self'] or out['new_body'] or inv:return False
        # Separate direct inter-layer crossings. This early-rejection tool is
        # not a complete acceptance suite: passing it cannot authorize adoption.
        t=A['top']['indices'].reshape(-1,3);s=A['bottom']['indices'].reshape(-1,3)
        old=d.mesh_crossings(A['top'][lab],t,A['bottom'][lab],s)
        new=d.mesh_crossings(B['top'][lab],t,B['bottom'][lab],s)
        print(json.dumps({'case':k,'stage':'layer/'+lab,'old':len(old),'new':len(new),'introduced':len(new-old)}),flush=True)
        if new-old:return False
    return True

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("preflight","raw","relax","diagonal","weak"),default="preflight")
    mode=parser.parse_args().mode
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified morph-aware GNM pack required")
    base=d.load_scene(d.ROOT/"presets/athletic_walk.json")
    if mode=="preflight":
        for key in ("strong","default"):
            scene=copy.deepcopy(base)
            if key=="strong":scene["wind"]=dict(strength=.8,gust=.35,turbulence=.25,direction_deg=40)
            if not check(a,scene,key):raise SystemExit("REJECTED: "+key)
        return
    settings={
       "raw":[(amp,None,0.) for amp in (.5,1.,2.,3.)],
       "relax":[(amp,alpha,0.) for amp,alpha in [(1.,None),(2.,None),(1.,.002),(2.,.002),(3.,.002),(1.,.02),(2.,.02),(3.,.02),(2.,.1)]],
       "diagonal":[(1.,None,1.),(2.,None,1.),(2.,.002,1.),(2.,.005,1.),(3.,.002,1.),(3.,.002,2.),(2.,.002,2.),(4.,.001,2.)],
       "weak":[(amp,alpha,1.) for amp,alpha in [(1.25,.001),(1.5,.001),(1.5,.0015),(1.6,.001)]],
    }
    shapes=d.profiles(a);shapes["athletic"]=base["character"]["morphs"]
    keys=("athletic","tall_feminine","short_heavy","broad_muscular") if mode in ("raw","weak") else ("athletic",)
    for name in keys:
        scene=copy.deepcopy(base);scene["character"]["morphs"]=shapes[name]
        e,_=d.evaluate(scene,a,True)
        for amp,alpha,diag in settings[mode]:
            _,_,r=solve(a,e,amp,alpha,diag)
            print(json.dumps({"shape":name,**r}),flush=True)

if __name__=="__main__":main()
