"""Source-only primary-source scoped scalp-flow investigation.
No native curves, contact solve, root edits, image or model export.
"""
import sys,time,hashlib,argparse
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'blender'))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
parser=argparse.ArgumentParser(description='Source-only scalp wrap and anterior-temporal direction study')
parser.add_argument('runtime_pack',type=Path)
parser.add_argument('official_weights',type=Path)
opts=parser.parse_args(args)
with (opts.runtime_pack/'body.bin').open('rb') as h:
    if hashlib.file_digest(h,'sha256').hexdigest()!='562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf':
        raise ValueError('Different actual source pack; HOLD')
from lib.gnm_io import load_gnm_asset
from lib import hair_strands as hs, hair_rest_comb as rc, character
from lib.scene import load_scene,validate_scene_dict
from lib.native_ear_migration_research import verified_ears
a=load_gnm_asset(opts.runtime_pack);ear=verified_ears(opts.official_weights);original=hs._scalp
def filtercap(asset):
 p,hb,eye,span,fr,cut,cap,faces,roots,remap=original(asset)
 f=cap[faces];f=f[~ear[f].any(1)];c=np.unique(f);m=np.full(len(p),-1,np.int64);m[c]=np.arange(len(c))
 return p,hb,eye,span,fr,cut,c,m[f],roots[np.isin(roots,c)],m
hs._scalp=filtercap
b=hs.prepare_scalp_binding(a,1.);h=hs.prepare_scalp_binding(a,.5);hs._scalp=original
assert b.root_faces[:60000].tobytes()==h.root_faces.tobytes()
assert b.barycentric[:60000].tobytes()==h.barycentric.tobytes()
assert b.strand_ids[:60000].tobytes()==h.strand_ids.tobytes()
assert b.cap.tobytes()==h.cap.tobytes() and b.faces.tobytes()==h.faces.tobytes()
character._ASSET=a
def evaluate(length,density,color,moustache,brow,jaw,facial_color):
 s=load_scene(ROOT/'presets'/'athletic_walk.json')
 s['animation'].update(clip='idle',fps=1,duration=1.)
 s['render'].update(engine='cycles',width=900,height=900,samples=32,format='png_seq',device='CPU')
 s['character'].update(hair_detail='native_strands',hair_present=True,hair_density=density,hair_length_m=length,hair_color=color,facial_groom_detail='native_strands',facial_brows=dict(present=True,density=1.,length_m=brow,color=facial_color),facial_jaw=dict(present=True,density=1.,length_m=jaw,color=facial_color),facial_mustache=dict(present=moustache,density=1.,length_m=.009,color=facial_color))
 s=validate_scene_dict(s);return character.evaluate_character(s,0.,character.cast_members(s)[0])
E1=evaluate(.035,1.,'#332211',True,.006,.006,'#332211')
E2=evaluate(.070,.5,'#785332',False,.008,.016,'#674628')
assert E1['body'].tobytes()==E2['body'].tobytes() and E1['rest'].tobytes()==E2['rest'].tobytes()
print('EXACT SCENE ENV',np.__version__,E1['hair_style'],E1['wind_force'],E2['wind_force'],flush=True)

import inspect
source_bytes=Path(rc.__file__).read_bytes()
assert hashlib.sha1(f'blob {len(source_bytes)}\0'.encode()+source_bytes).hexdigest()=='9655b44712d5bd9b54c1281d2097cb177bfc8c9f'
src=inspect.getsource(rc._rest_guides)
needle='        wrap=hit.near&hit.scalp&(distance<.075+.015*long)'
assert src.count(needle)==1
src=src.replace('def _rest_guides(', 'def _rest_guides_trace(',1).replace(needle,needle+'\n        TRACE.append((wrap.copy(),hit.near.copy(),hit.scalp.copy(),hit.signed.copy(),(distance<.075+.015*long).copy()))')
ns=dict(rc.__dict__);ns['TRACE']=[]
exec(compile(src,'guide_trace_observation','exec'),ns)
for binding,L,e in ((b,.035,E1),(h,.070,E2)):
 ns['TRACE'].clear();t0=time.monotonic()
 field=rc.HeadSurface(a,e['body'],binding.cap)
 guide,lengths=ns['_rest_guides_trace'](a,binding,e['rest'],e['body'],e['hair_style'],L,e['wind_force'],field)
 wrap,near,iscalp,signed,dist_ok=(np.stack([x[k] for x in ns['TRACE']],axis=1) for k in range(5))
 assert wrap.shape==(len(binding.cap),guide.shape[1]-1) and np.array_equal(wrap,near&iscalp&dist_ok)
 frac=wrap.mean(1)
 weight=lengths[:,None]/wrap.shape[1]
 print('WRAP_ACTUAL',L,'guides/steps',wrap.shape,'events',int(wrap.sum()),'total',wrap.size,'fraction',float(wrap.mean()),'length_weighted',float((wrap*weight).sum()/lengths.sum()),flush=True)
 print('WRAP_PER_GUIDE',L,np.quantile(frac,[0,.1,.5,.9,1.]).tolist(),'all',int((frac==1).sum()),'none',int((frac==0).sum()),'first/last',float(wrap[:,0].mean()),float(wrap[:,-1].mean()),flush=True)
 print('WRAP_CONDITIONS',L,'near/scalp/dist',int(near.sum()),int(iscalp.sum()),int(dist_ok.sum()),'wrap false dist exceeded',int((~dist_ok).sum()),'signed proxy on wrapped events mm',(1000.*np.quantile(signed[wrap],[.1,.5,.9])).tolist(),flush=True)
 print('GUIDE_NOMINAL_MAX_M',float(lengths.max()),'elapsed',time.monotonic()-t0,flush=True)

# Adjacent-source mapping of the strictly local anterior temporal margin proxy.
from lib.hair_groom import _unit
with np.load(opts.official_weights,allow_pickle=False) as z:
    names=z['vertex_group_names'].tolist()
    g=z['vertex_groups']
    temple=[]
    for n,sha in (('left_temple_region','ae0bd662b57abbbdc9c25981648b0e523ac602d842b463152e3325fb9665fb7d'),
                 ('right_temple_region','a014b8efd03732700aecedd3f5e7ffd51e362eef501cab199d5d1d58190279de')):
        v=g[names.index(n)]
        if not np.all((v==0.)|(v==1.)) or int(v.sum())!=62:
            raise ValueError('Unexpected official temple group')
        m=v.astype(bool)
        if hashlib.sha256(m.astype(np.uint8).tobytes()).hexdigest()!=sha:
            raise ValueError('Unexpected temple group source identity')
        temple.append(m)
p,hb,eye,span,front,cut,oldcap,oldfaces,_,_=original(a)
old_tri=oldcap[oldfaces];tri=b.cap[b.faces]
def topo(t):
    e=np.sort(np.concatenate((t[:,[0,1]],t[:,[1,2]],t[:,[2,0]])),axis=1)
    ue,c=np.unique(e,axis=0,return_counts=True)
    return ue,ue[c==1]
ue,be=topo(tri)
oldbe=topo(old_tri)[1]
new_edges=np.array(sorted(set(map(tuple,be))-set(map(tuple,oldbe))),int)
assert len(new_edges)==30
boundary=np.unique(be);new_boundary=np.unique(new_edges)
cedges=np.concatenate((ue,ue[:,::-1]))
f=a['indices'].reshape(-1,3);skin=a['masks']['skin'];f=f[skin[f].all(1)]
ee=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));edges=np.concatenate((ee,ee[:,::-1]))
weights=np.zeros(len(p))
for side,tm,sign in (('L',temple[0],1),('R',temple[1],-1)):
    ear_side=ear&(p[:,0]*sign>0)
    eligible=(p[:,0]*sign>0)&(p[:,1]>=eye[1])&(p[:,2]>p[ear_side,2].max())
    reach=tm.copy()
    for _ in range(2):reach[edges[reach[edges[:,0]],1]]=True
    seed=boundary[(reach&eligible)[boundary]]
    s=np.zeros(len(p),bool);s[seed]=True
    r=s.copy();r[cedges[s[cedges[:,0]],1]]=True;r&=eligible
    ring2=r.copy();ring2[cedges[r[cedges[:,0]],1]]=True;ring2&=eligible
    assert int(s.sum())==6 and int((r&~s).sum())==8 and int((ring2&~r).sum())==9
    assert not r[new_boundary].any()
    weights[r&~s]=.5;weights[s]=1.
    print('TEMPLE_SCOPE',side,'direct_cap_overlap',int(tm[b.cap].sum()),'seed',int(s.sum()),'first_ring',int((r&~s).sum()),'second_ring',int((ring2&~r).sum()),'positive_guides',int(r.sum()),'faces',int(np.any(r[tri],axis=1).sum()),'new_ear_boundary_overlap',int(r[new_boundary].sum()),flush=True)
rn,ru,rv=hs._surface_frame(p[b.cap],b.faces,b.neighbour)
rand=hs._random(b.cap,0xD8163841);f=b.front;rear=b.rear
flow=np.stack((.22+(rand-.5)*.08,.78*f-.98*rear-.15*(1.-f-rear),-1.+.87*rear),axis=1)
rtan=_unit(flow-rn*(flow*rn).sum(axis=1,keepdims=True),ru)
d=np.array([0.,-1.,1.])
projected=d-rn*(rn@d)[:,None]
lens=np.linalg.norm(projected,axis=1)
tar=projected/np.maximum(lens,1e-20)[:,None]
sel=weights[b.cap]>0
assert sel.sum()==28 and np.all(lens[sel]>.25)
ang=np.rad2deg(np.arccos(np.clip((rtan*tar).sum(axis=1),-1.,1.)))
rotation=np.minimum(ang,15.*weights[b.cap])
after=ang-rotation
assert not np.any(ang[sel]>=179.)
print('TEMPLE_DIRECTION_ONLY',int(sel.sum()),int(np.any(sel[b.faces],axis=1).sum()),int(np.any(sel[b.faces[b.root_faces]],axis=1).sum()),'original degrees',np.quantile(ang[sel],[0,.1,.5,.9,1.]).tolist(),'bounded counterfactual degrees',np.quantile(after[sel],[0,.1,.5,.9,1.]).tolist(),flush=True)
# No actual tangent vector/guide geometry is altered by this diagnostic.
