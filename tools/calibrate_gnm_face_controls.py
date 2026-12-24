"""Reproduce calibrated GNM face coefficients; reads verified local assets only."""
import argparse
import itertools
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ("tools", "blender")]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--weights", type=pathlib.Path, required=True)
parser.add_argument("--asset-dir", type=pathlib.Path, required=True,
                    help="Verified head-restored runtime pack (face controls at .5 in actor references)")
args = parser.parse_args()
from export_gnm import _load_gnm
from lib.gnm_io import load_gnm_asset,apply_morphs
m=_load_gnm(args.weights);a=load_gnm_asset(args.asset_dir);p=a['positions'];b=m.vertex_identity_basis[[i for i,n in enumerate(m.identity_names) if str(n).startswith('face_')]].astype(np.float64);N=a['normals'].astype(np.float64)
def group(*names):return np.logical_or.reduce([np.asarray(m.vertex_group_mask(x),bool) for x in names])&a['masks']['skin']
cheek=group('left_cheek_region','right_cheek_region');zygo=group('left_zygomatic_region','right_zygomatic_region');temple=group('left_temple_region','right_temple_region');brow=group('left_brow_region','middle_brow_region','right_brow_region');orbit=group('left_orbital_region','right_orbital_region');nose=group('nose_region');parotid=group('left_parotid_region','right_parotid_region');chin=group('chin_region');lip=group('upper_lip_region','lower_lip_region')
# anterior nasal bridge/tip from official nose region, stable neutral top 35% by Z.
nasal=nose&(p[:,2]>=np.quantile(p[nose,2],.65))
def dz(g):return b[:,g,2].mean(1)
def normproj(g):return np.einsum('ivc,vc->iv',b[:,g,:],N[g]).mean(1)
def lateral(g):return np.mean(b[:,g,0]*np.sign(p[g,0])[None,:],axis=1)
S=np.stack([dz(cheek)-dz(temple),dz(brow)-dz(orbit),dz(nasal),normproj(zygo)-normproj(cheek),.5*(lateral(parotid)-lateral(cheek))+.5*(dz(chin)-dz(lip))])
sigma=np.linalg.norm(S,axis=1); Q=S/sigma[:,None]
print('metrics sigma mm',sigma*1000,'matrix correlation',np.round(Q@Q.T,3),flush=True)
head=a['masks']['head'];skin=a['masks']['skin'];f=a['parts']['skin'].reshape(-1,3);f=f[(head&skin)[f].all(axis=1)];e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
base_edges=p[e[:,1]]-p[e[:,0]];lens=np.linalg.norm(base_edges,axis=1);print('face edges',len(e),'min length',lens.min(),flush=True)
edge_basis=(b[:,e[:,1]]-b[:,e[:,0]])/np.maximum(lens,1e-6)[None,:,None]; E=edge_basis.reshape(100,-1);EG=E@E.T/E.shape[1]
protect=a['masks']['eye']|a['masks']['cornea']|a['masks']['teeth']|a['masks']['tongue']|group('eye_sockets','upper_lip','lower_lip')
P=b[:,protect,:].reshape(100,-1)*1000;PG=P@P.T/P.shape[1]
budget=np.full(100,3.);budget[[0,1,2,3]]=[.6,1.4,1.8,1.4]
def strict(t):
    lo, hi, area_lo, area_hi, flipped = t
    return lo >= .25 and hi <= 2.0 and area_lo >= .15 and area_hi <= 3.0 and flipped == 0

I=np.eye(100)

def project_L1(x):
 u=np.sort(np.abs(x),axis=0)[::-1]
 z=np.cumsum(u,axis=0)-budget
 ar=np.arange(1,6)[:,None]
 rho=np.sum(u>z/ar,axis=0)-1
 rho=np.clip(rho,0,4)
 theta=np.maximum(z[rho,np.arange(100)]/(rho+1),0)
 return np.sign(x)*np.maximum(np.abs(x)-theta[None,:],0)
def find_controls(target,wp,we,wr):
 Gs=[];rst=[]
 for k in range(5):
  w=np.ones(5);w[k]=4.
  G=Q.T@(w[:,None]*Q)+wp*PG+we*EG+wr*I
  Gs.append(G);rst.append(w[k]*target[k]*Q[k])
 Gs=np.array(Gs);rst=np.array(rst); L=max(np.linalg.eigvalsh(Gs).ravel())
 X=np.zeros((5,100));Y=X.copy();T=1.
 for _ in range(800):
  nxt=project_L1(Y-(np.einsum('kij,kj->ki',Gs,Y)-rst)/L)
  NT=(1+np.sqrt(1+4*T*T))/2;Y=nxt+(T-1)/NT*(nxt-X);T=NT;X=nxt
 return X

# Evaluation grid of 32 full corners plus scaled full corners, and each
# individual setting. Use actual actor reference shape for ratios.
signs=np.array(list(itertools.product([-1.,1.],repeat=5))+[np.eye(5)[i]*sign for i in range(5) for sign in (-1.,1.)],np.float64)
from lib.scene import load_scene
scene=load_scene(ROOT/'presets/athletic_walk.json');mo=scene['character']['morphs']
states=[('neutral',{}),('athletic',mo),('highmuscle',{**mo,'muscle':1.}),('heavy',{**mo,'weight':.8,'belly':.65}),('age',{**mo,'age':.7}),('tallfeminine',{**mo,'gender':.82,'height':1.,'limb_length':1.})]
refs=[]
for name,state in states:
 ref=apply_morphs(a,state);e0=(ref[e[:,1]]-ref[e[:,0]]).astype(np.float64);u0=(ref[f[:,1]]-ref[f[:,0]]).astype(np.float64);v0=(ref[f[:,2]]-ref[f[:,0]]).astype(np.float64);n0=np.cross(u0,v0);l=np.linalg.norm(e0,axis=1);ar=np.linalg.norm(n0,axis=1)
 refs.append((name,e0,u0,v0,n0,l,ar))
def check(D,tracking=True):
 de=(D[:,e[:,1]]-D[:,e[:,0]]).astype(np.float64)
 du=(D[:,f[:,1]]-D[:,f[:,0]]).astype(np.float64);dv=(D[:,f[:,2]]-D[:,f[:,0]]).astype(np.float64)
 bad_edges=set();bad_faces=set();results={name:[1.,1.,1.,1.,0] for name,*_ in refs}
 for sig in signs:
  ed=(sig@de.reshape(5,-1)).reshape(-1,3);ud=(sig@du.reshape(5,-1)).reshape(-1,3);vd=(sig@dv.reshape(5,-1)).reshape(-1,3)
  for w in (.5,1.):
   for name,e0,u0,v0,n0,l0,a0 in refs:
    rr=np.linalg.norm(e0+w*ed,axis=1)/l0
    n=np.cross(u0+w*ud,v0+w*vd);ar=np.linalg.norm(n,axis=1)/a0
    flip=np.sum(n*n0,1)<0
    q=results[name];results[name]=[min(q[0],float(rr.min())),max(q[1],float(rr.max())),min(q[2],float(ar.min())),max(q[3],float(ar.max())),max(q[4],int(flip.sum()))]
    if tracking:
     bad_edges.update(np.flatnonzero((rr<.29)|(rr>1.90)).tolist())
     bad_faces.update(np.flatnonzero((ar<.20)|(ar>2.8)|flip).tolist())
 return results,bad_edges,bad_faces
def printmetrics(C,D,res):
 print('norm',np.linalg.norm(D.reshape(5,-1),axis=1),'response mm',np.round((S@C.T)*1000,3).tolist(),'max ocular+oral mm',np.round(np.max(np.linalg.norm(D[:,protect,:],axis=2),axis=1)*1000,3).tolist(),'maxcoef',np.max(np.abs(C)),'budget',np.max(np.abs(C).sum(0)/budget),'gates',res,flush=True)
# Add normalized contrast-edge penalties on those actual source regions
# which violate the shape safety margins under the tested controls.
edge_lookup={tuple(pair):i for i,pair in enumerate(e)}
active=set();EGbase=EG.copy()
T=np.array([2.,2.05,2.35,2.,2.25])
for it in range(4):
 if active:
  Eactive=edge_basis[:,np.array(sorted(active)),:].reshape(100,-1)
  EG=EGbase+(2.**it)*Eactive@Eactive.T/max(1,Eactive.shape[1])
 C=find_controls(T,.2,2.,.05)
 D=(C@b.reshape(100,-1)).reshape(5,-1,3).astype(np.float32)
 R,bad,badf=check(D)
 print('active iteration',it,'active',len(active),'new bad edge',len(bad),'new bad face',len(badf),flush=True);printmetrics(C,D,R)
 if all(strict(t) for t in R.values()) and np.min(np.linalg.norm(D.reshape(5,-1),axis=1))>.05:
  print('CANDIDATE_OK',flush=True); print('CANDIDATE_JSON',json.dumps(np.round(C*(1-1e-6),8).tolist(),separators=(',',':')),flush=True);break
 active.update(bad)
 for j in badf:
  for i,k in ((0,1),(1,2),(2,0)):active.add(edge_lookup[tuple(sorted((f[j,i],f[j,k])))])
