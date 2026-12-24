"""Diagnostic-only official semantic blink ranking; never exports or edits a pack."""
import argparse
import hashlib
import pathlib
import sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ("tools", "blender", "tests")]
from export_gnm import _load_gnm
from lib.gnm_io import load_gnm_asset, apply_morphs
from lib.motion import evaluate_animation, solve_pose
from lib.scene import load_scene
from lib.lbs import linear_blend_skin
from test_face_relief import projected_aperture
from gnm.shape import semantic_sampler
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--weights", type=pathlib.Path, required=True)
parser.add_argument("--decoder", type=pathlib.Path, required=True)
parser.add_argument("--asset-dir", type=pathlib.Path, required=True)
args = parser.parse_args()
decoder_hash = "c49f8c409bb179ead7765aaea1606eaf3b7d2220064f8bdfe3db4a1b833eec4a"
if hashlib.sha256(args.decoder.read_bytes()).hexdigest() != decoder_hash:
    raise SystemExit("Use the official locally verified V3 semantic decoder bundled in GNM source 69a73d4")
P = ROOT
m = _load_gnm(args.weights)
a = load_gnm_asset(args.asset_dir)
p, B = a["positions"], m.expression_basis
assert list(m.expression_names[:3])==['left_eye_region_000','left_eye_region_001','left_eye_region_002']
assert list(m.expression_names[100:103])==['right_eye_region_000','right_eye_region_001','right_eye_region_002']
s=np.asarray(m.vertex_group_mask('eye_sockets'),bool); f=a['parts']['skin'].reshape(-1,3); fs=f[s[f].all(1)]
edges=np.sort(np.concatenate([fs[:,[0,1]],fs[:,[1,2]],fs[:,[2,0]]]),axis=1);u,co=np.unique(edges,axis=0,return_counts=True);b=u[co==1]
adj={}
for i,j in b:adj.setdefault(int(i),[]).append(int(j));adj.setdefault(int(j),[]).append(int(i))
def ring_paths(side):
 ids=np.array([i for i in adj if p[i,0]*side>0]); x=p[ids,0]*side
 start,end=int(ids[x.argmin()]),int(ids[x.argmax()]); paths=[]
 for next in adj[start]:
  path=[start,next]
  while path[-1]!=end:
   neigh=adj[path[-1]]; path.append(neigh[0] if neigh[1]==path[-2] else neigh[1])
  paths.append(np.array(path))
 paths=sorted(paths,key=lambda q:p[q,1].mean())
 return paths[1],paths[0]
def interp_path(ids,side):
 xx=p[ids,0]*side; order=np.argsort(xx); ids=ids[order]; xx=xx[order]
 targets=xx[0]+(xx[-1]-xx[0])*np.linspace(.15,.85,7)
 hi=np.minimum(np.searchsorted(xx,targets),len(ids)-1);lo=hi-1
 w=(targets-xx[lo])/(xx[hi]-xx[lo])
 return ids[lo],ids[hi],w
pairs=[]
for side in (1,-1):
 up,low=ring_paths(side); print('ring',side,len(up),len(low), 'canthi',up[0],up[-1],flush=True)
 pairs.append((interp_path(up,side),interp_path(low,side)))
def points(g,interp):
 lo,hi,w=interp
 return g[...,lo,:]*(1-w[:,None])+g[...,hi,:]*w[:,None]
scene=load_scene(P/'presets/athletic_walk.json');ch=scene['character'];anim={**scene['animation'],'clip':'idle','posture':ch.get('posture'),'gait':ch.get('gait'),'pose':ch.get('pose')}
pose=evaluate_animation(anim,0.);j,r,_,corr=solve_pose(a,pose);assert corr['blink']==0; rest=apply_morphs(a,ch['morphs'],corr)
def body(g):return linear_blend_skin(g,a['joint_bind'],a['skin_index'],a['skin_weight'],j,r)
base=body(rest)
prior=semantic_sampler.ExpressionSampler.from_custom_file(args.decoder)
N=96
L=prior.sample_expression(semantic_sampler.Expression.WINK_LEFT,N,rng=np.random.default_rng(63019))[:,:100]
R=prior.sample_expression(semantic_sampler.Expression.WINK_RIGHT,N,rng=np.random.default_rng(63019))[:,100:200]
print('sample bounds',L.min(),L.max(),R.min(),R.max(),flush=True)
E=np.concatenate([np.concatenate([L,R],axis=1),np.tile((L+R)*.5,(1,2)),np.tile(np.median(np.concatenate([L,R]),axis=0),2)[None]],axis=0)
valid=np.max(np.abs(E),axis=1)<=3.0
# Rank candidates in original rest space, using actual ring coordinates.
ringids=np.array(sorted(adj)); loc={int(x):i for i,x in enumerate(ringids)}
D=E@B[:200,ringids,:].reshape(200,-1); g=rest[ringids]+D.reshape(len(E),len(ringids),3)
score=np.zeros(len(E)); gaps=[]
for pair in pairs:
 pairlocal=[]
 for lo,hi,w in pair:pairlocal.append((np.array([loc[i] for i in lo]),np.array([loc[i] for i in hi]),w))
 U,V=(points(g,it) for it in pairlocal); U0,V0=(points(rest,it) for it in pair)
 gap=(U-V)[:,:,1]; gap0=(U0-V0)[:,1]
 down=U0[None,:,1]-U[:,:,1]; rise=V[:,:,1]-V0[None,:,1]
 # Prefer nearly closed without overcrossing, upper descent over lower rise.
 score+=np.mean(np.abs(gap),axis=1)+np.mean(np.maximum(rise-.35*gap0,0),axis=1)*.4
 gaps.append((gap,down,rise,gap0))
print('baseline margin gap mm', [np.round(q[3]*1000,3).tolist() for q in gaps],flush=True)
score[~valid]=np.inf
order=np.argsort(score)[:12]
print('rank',[(int(i),round(float(score[i])*1000,3),round(float(np.max(np.abs(E[i]))),3)) for i in order],flush=True)
# full affected edge and face strain.
affected=np.any(B[:200]!=0,axis=(0,2)); assert not np.any(affected & ~a['masks']['head'])
skin=a['masks']['skin']; assert not np.any(affected & ~skin)
ff=f[affected[f].any(axis=1)]; ee=np.unique(np.sort(np.concatenate([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]),axis=1),axis=0)
def length(g):return np.linalg.norm(g[ee[:,0]]-g[ee[:,1]],axis=1)
def area(g):return np.linalg.norm(np.cross(g[ff[:,1]]-g[ff[:,0]],g[ff[:,2]]-g[ff[:,0]]),axis=1)
l0=length(rest);a0=area(rest); assert l0.min()>0 and a0.min()>0
print('baseline aperture',projected_aperture(a,base,15.,reference=base),flush=True)
for i in order:
 e=E[i]; d=(e@B[:200].reshape(200,-1)).reshape(-1,3); poseg=rest+d
 rat=length(poseg)/l0; ar=area(poseg)/a0
 ap=projected_aperture(a,body(poseg),15.,reference=base)
 metrics=[(round(float(q[0][i].min())*1000,3),round(float(q[0][i].max())*1000,3),round(float(q[1][i].mean())*1000,3),round(float(q[2][i].mean())*1000,3)) for q in gaps]
 print('candidate',int(i),'ap',ap,'edge',int((rat>2).sum()),int((rat<.25).sum()),round(float(rat.max()),3),'area',int((ar>3).sum()),int((ar<.15).sum()),'margin gap min,max upper down lower up',metrics,'PC0/1',np.round(e[[0,1,100,101]],3).tolist(),flush=True)
