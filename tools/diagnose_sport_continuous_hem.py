"""Opt-in official-pack comparison of the display cut. No downloads, output assets or renderer."""

import numpy as np
def _point_segment2(p,a,b):
    v=b-a
    vv=np.einsum("...i,...i->...",v,v)
    u=np.clip(np.einsum("...i,...i->...",p-a,v)/np.maximum(vv,1e-30),0.,1.)
    diff=p-(a+u[...,None]*v)
    return np.einsum("...i,...i->...",diff,diff)


def _point_triangle2(p,tri):
    a,b,c=tri[:,0],tri[:,1],tri[:,2]
    ab,ac,ap=b-a,c-a,p-a
    dot=lambda u,v:np.einsum("...i,...i->...",u,v)
    aa,bb,cc=dot(ab,ab),dot(ab,ac),dot(ac,ac)
    n=np.cross(ab,ac); n2=dot(n,n)
    u=(cc*dot(ap,ab)-bb*dot(ap,ac))/np.maximum(n2,1e-30)
    v=(aa*dot(ap,ac)-bb*dot(ap,ab))/np.maximum(n2,1e-30)
    d=np.where((n2>1e-26)&(u>=0)&(v>=0)&(u+v<=1),dot(ap,n)**2/np.maximum(n2,1e-30),np.inf)
    return np.minimum.reduce([d,_point_segment2(p,a,b),_point_segment2(p,b,c),_point_segment2(p,c,a)])


def _segments2(a,b,c,d):
    dot=lambda u,v:np.einsum("...i,...i->...",u,v)
    s,t,w=b-a,d-c,a-c
    A,B,C,D,E=dot(s,s),dot(s,t),dot(t,t),dot(s,w),dot(t,w)
    det=dot(np.cross(s,t),np.cross(s,t))
    u=(B*E-C*D)/np.maximum(det,1e-30)
    v=(A*E-B*D)/np.maximum(det,1e-30)
    delta=w+u[...,None]*s-v[...,None]*t
    inside=(det>1e-26)&(u>=0)&(u<=1)&(v>=0)&(v<=1)
    return np.minimum.reduce([np.where(inside,dot(delta,delta),np.inf),
        _point_segment2(a,c,d),_point_segment2(b,c,d),_point_segment2(c,a,b),_point_segment2(d,a,b)])


def gap_triangle_pairs(points,tri,other_points,other_tri,radius):
    """Exact distance between disjoint triangles: both vertex/face directions
    and all nine edge pairs. Caller separately rejects strict crossings.
    The AABB cull uses an expanded radius. Counts are absolute on new cloth.
    """
    A=np.asarray(points,np.float64)[tri]; B=np.asarray(other_points,np.float64)[other_tri]
    lo,hi=B.min(1),B.max(1)
    smallest=np.inf; pairs=count=0
    for t in A:
        keep=np.all(lo<=t.max(0)+radius+1e-9,axis=1)&np.all(hi>=t.min(0)-radius-1e-9,axis=1)
        if not keep.any():continue
        q=B[keep];p=np.broadcast_to(t,q.shape);count+=len(q)
        vals=[_point_triangle2(x[:,i],y) for x,y in [(p,q),(q,p)] for i in range(3)]
        vals += [_segments2(p[:,i],p[:,(i+1)%3],q[:,j],q[:,(j+1)%3]) for i in range(3) for j in range(3)]
        d=np.sqrt(np.maximum(0,np.minimum.reduce(vals)))
        smallest=min(smallest,float(d.min()))
        pairs+=int((d<radius-1e-5).sum())
    return dict(candidate_pairs=count,deficit_pairs=pairs,nearest_culled_subset_mm=round(smallest*1000,4) if np.isfinite(smallest) else None)
from pathlib import Path
import argparse
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_sport_waist_ease as d
from lib.sport_continuous_hem import build_plan, apply_plan
from lib.lbs import recompute_normals
import copy,sys,json
from unittest.mock import patch
def inspect(a,base,key,clip,prof,time,wind,states=None):
 scene=copy.deepcopy(base);scene['animation']['clip']=clip;scene['character']['morphs']=prof;scene['wind']=wind
 with patch.object(d.character,"get_asset",lambda:a),patch.object(d.character,"_WIND_STATE",{} if states is None else states[0]),patch.object(d.plant,"_STATE",{} if states is None else states[1]):
  e=d.character.evaluate_character(scene,time)
 top=next(l for l in e['layers'] if l['name']=='top');bottom=next(l for l in e['layers'] if l['name']=='bottom');p=build_plan(a,top,bottom);tt=top['indices'].reshape(-1,3);bt=bottom['indices'].reshape(-1,3);skin=a['parts']['skin'].reshape(-1,3)
 def test_surface(lab):
  t=top[lab];b=bottom[lab];v=apply_plan(p,t,b);tri=p['faces'];oldloop=p['waist'];newloop=p['loop']; pad=p['source_face']>=len(tt);allcuts=(tri>=len(t)).any(1)
  assert len(oldloop)==80 and len(newloop)>2
  def norm(x,T):return np.cross(x[T[:,1]]-x[T[:,0]],x[T[:,2]]-x[T[:,0]])
  src=p['augmented'][p['source_face']]; nn=norm(v,src);nd=norm(v,tri); dot=np.einsum('ij,ij->i',nn,nd)
  sx=d.strict_crossing_pairs(v,tri,allcuts,np.ones(len(tri),bool))
  body=e['body'] if lab=='posed' else e['rest']
  bx=d.mesh_crossings(v,tri[allcuts],body,skin);lx=d.mesh_crossings(v,tri[allcuts],b,bt)
  points,_=d.samples(v,tri,pad)
  def gap(surface,faces,k):
   grid=d.SkinFaceGrid(surface,faces.reshape(-1),recompute_normals(surface,faces.reshape(-1)))
   seed=int(np.flatnonzero(grid.used)[0]);res=[]
   for i,pt in enumerate(points):
    hit=grid.nearest(pt,seed,k)
    if hit is not None and hit.distance<k-1e-5:res.append((i,round(hit.distance*1000,4)))
   return res
  bmin=gap(body,skin,d.collide.BODY_CLEARANCE);lmin=gap(b,bt,d.collide.LAYER_CLEARANCE)
  def outline(c):
   ca=np.roll(c,1,axis=0);cz=np.roll(c,-1,axis=0)
   Q=c[:,[0,2]];d0=np.linalg.norm(c-ca,axis=1);d1=np.roll(d0,-1)
   residual=abs(ca[:,1]+(cz[:,1]-ca[:,1])*d0/(d0+d1)-c[:,1])*1000
   qdist=np.linalg.norm(Q-np.roll(Q,1,axis=0),axis=1);w=(qdist+np.roll(qdist,-1))*.5
   return dict(y_mm=round(float(np.average(c[:,1],weights=w)*1000),3),perimeter_mm=round(float(d0.sum()*1000),3),projected_mm=round(float(qdist.sum()*1000),3),teeth_p95_mm=round(float(np.quantile(residual,.95)),3),teeth_max_mm=round(float(residual.max()),3))
  body_tri=gap_triangle_pairs(v,tri[pad],body,skin,d.collide.BODY_CLEARANCE)
  lower_tri=gap_triangle_pairs(v,tri[pad],b,bt,d.collide.LAYER_CLEARANCE)
  return dict(new_triangle_body=body_tri,new_triangle_lower=lower_tri,added_triangles=int(pad.sum()),added_samples=len(points),cut_triangles=int(allcuts.sum()),min_area_mm2=round(float(np.linalg.norm(nd[allcuts],axis=1).min()*5e5),5),reversed=int((dot<=0).sum()),
      self_crossings=len(sx),body_crossings=len(bx),lower_crossings=len(lx),new_surface_body8_deficits=len(bmin),new_surface_lower6_deficits=len(lmin),body_min_mm=min([v for _,v in bmin],default=None),lower_min_mm=min([v for _,v in lmin],default=None),old=outline(t[oldloop]),new=outline(v[newloop]))
 result=dict(key=key,clip=clip,time=time,wind=wind,posed=test_surface('posed'))
 if states is None: result['rest']=test_surface('positions')
 print(json.dumps(result),flush=True)
 for lab in ('rest','posed'):
  if lab not in result:continue
  v=result[lab]
  if (any(v[k] for k in ('reversed','self_crossings','body_crossings','lower_crossings',
                         'new_surface_body8_deficits','new_surface_lower6_deficits'))
      or v['new_triangle_body']['deficit_pairs'] or v['new_triangle_lower']['deficit_pairs']
      or abs(v['old']['y_mm']-v['new']['y_mm'])>2
      or v['new']['teeth_p95_mm']>=v['old']['teeth_p95_mm']*.5):
   raise SystemExit('NO-GO: '+key+' '+clip+' '+lab+' '+str(time))


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--suite',choices=('zero','wind','sequence','stress','all'),default='all')
 args=parser.parse_args()
 a=d.load_gnm_asset()
 if not a['joint_morphs']:raise SystemExit('Use the verified morph-aware GNM pack')
 base=d.load_scene(ROOT/'presets'/'athletic_walk.json')
 ps=d.profiles(a);ps['athletic']=base['character']['morphs'];ps['weight_only_heavy']={**ps['short_heavy'],'belly':0.};ps['belly_only_low_weight']={**ps['short_heavy'],'weight':.15}
 z=dict(strength=0,gust=0,turbulence=0,direction_deg=40);default=dict(strength=0,gust=.25,turbulence=.2,direction_deg=40);strong=dict(strength=.8,gust=.35,turbulence=.25,direction_deg=40);raised=dict(strength=.85,gust=.35,turbulence=.3,direction_deg=40)
 if args.suite in ('zero','all'):
  for key,clip in ([(k,'walk') for k in ('neutral','default','athletic','tall_feminine','weight_only_heavy','belly_only_low_weight')]
                   +[('athletic','pray_orans'),('tall_feminine','pray_orans')]):
   inspect(a,base,key,clip,ps[key],.36,z)
 if args.suite in ('wind','all'):
  for clip,w in [('walk_cycle',default),('walk_cycle',strong),('pray_orans',raised)]:
   inspect(a,base,'athletic',clip,ps['athletic'],.36,w)
 if args.suite in ('stress','all'):
  for key in ('short_heavy','broad_muscular'):
   inspect(a,base,key,'walk_cycle',ps[key],.36,strong)
 if args.suite in ('sequence','all'):
  states=({}, {})
  for frame in range(25):inspect(a,base,'athletic','walk_cycle',ps['athletic'],frame/24,strong,states)


if __name__=='__main__':
 main()
