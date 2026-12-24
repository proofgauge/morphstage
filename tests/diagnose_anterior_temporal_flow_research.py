"""One bounded, source-local anterior temporal flow direction trial, not adopted.

Exact combined source pack, official NPZ, canonical-root experiment and optional
pinned continuous diagnostics are LOCAL inputs. No downloaded source, raw assets,
geometry exports or production mutation. Run using Blender 4.3.2 with CPU.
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
parser.add_argument('canonical_source',type=Path,help='Pinned canonical root baseline file from 0e580b1d')
parser.add_argument('--contact-source-root',type=Path,help='Exact 11becbf source checkout, independently verified')
parser.add_argument('--expected-selection',default='ee3ab4c33ed2a6808ed8e087be834639431693909b611ffb5c491589041601a6',help='Fixed pre-build selection digest')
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
e=E1
assert e['hair_style']=='short_textured' and np.isfinite(e['body']).all()
print('EXACT SCENE ENV',np.__version__,e['hair_style'],e['wind_force'],flush=True)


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

import types
from dataclasses import replace
L=.035
# One row per fixed stratified face (12 per side), 8 untouched faces as controls.
# Selection is made before building any candidate geometry.
affected_faces=np.flatnonzero(np.any(sel[b.faces],axis=1))
affected_rows=np.flatnonzero(np.isin(b.root_faces,affected_faces))
assert len(affected_faces)==66 and len(affected_rows)==3167
side_face=tri[:,0]
faces_left=affected_faces[p[side_face[affected_faces],0]>0]
faces_right=affected_faces[p[side_face[affected_faces],0]<0]
def choose_even(rows,n):
    assert len(rows)>=n
    return rows[np.linspace(0,len(rows)-1,n,dtype=int)]
outside=np.setdiff1d(np.arange(len(b.faces)),affected_faces)
selected_faces=np.r_[choose_even(faces_left,12),choose_even(faces_right,12),choose_even(outside,8)]
sample_rows=np.array([np.flatnonzero(b.root_faces==f)[0] for f in selected_faces],np.int64)
assert len(np.unique(sample_rows))==32 and len(np.intersect1d(sample_rows,affected_rows))==24
selection_hash=hashlib.sha256(sample_rows.astype('<u8').tobytes()).hexdigest()
if opts.expected_selection!=selection_hash or selection_hash!='ee3ab4c33ed2a6808ed8e087be834639431693909b611ffb5c491589041601a6':
    raise ValueError('Selection drift; HOLD')
print('PRESELECTION',selection_hash,'support',len(affected_rows),'affected faces',len(affected_faces),'sample',len(sample_rows),flush=True)
all_rows=np.union1d(affected_rows,sample_rows)
control_rows=np.searchsorted(all_rows,sample_rows)
target_rows=np.isin(all_rows,affected_rows)
sub=replace(b,strand_ids=b.strand_ids[all_rows],root_faces=b.root_faces[all_rows],
            barycentric=b.barycentric[all_rows],radius=b.radius[all_rows])
# Exact in-scope counterpart of the original neutral brush, fixed before pose.
def rotate_about_normal(v,n,theta):
    return v*np.cos(theta)[:,None]+np.cross(n,v)*np.sin(theta)[:,None]+n*(n*v).sum(1)[:,None]*(1.-np.cos(theta))[:,None]
if not np.allclose(np.linalg.norm(rn,axis=1),1.,atol=1e-9):
    raise ValueError('Non-unit rest normals; HOLD')
theta=np.arctan2((rn*np.cross(rtan,tar)).sum(1),(rtan*tar).sum(1))
theta=np.sign(theta)*np.minimum(np.abs(theta),np.deg2rad(15.*weights[b.cap]))
assert np.all(np.abs(theta[sel])<=np.deg2rad(15.)+1.e-10)
assert np.isfinite(theta).all() and not np.any(theta[~sel])
# Rotate only the initial posed direction about its source normal. Preserve
# out-of-plane elevation, magnitude, prior guide root and nominal arc calculation.
pn,pu,pv=hs._surface_frame(e['body'][b.cap].astype(np.float64),b.faces,b.neighbour)
def turn_initial(direction):
    if direction.shape!=(len(b.cap),3) or not np.isfinite(direction).all():
        raise ValueError('Unexpected initial direction; HOLD')
    trial=direction.copy()
    trial[sel]=rotate_about_normal(direction[sel],pn[sel],theta[sel])
    assert np.allclose(np.linalg.norm(trial[sel],axis=1),np.linalg.norm(direction[sel],axis=1),rtol=0.,atol=1.e-9)
    assert np.allclose((trial[sel]*pn[sel]).sum(1),(direction[sel]*pn[sel]).sum(1),rtol=0.,atol=1.e-9)
    assert trial[~sel].tobytes()==direction[~sel].tobytes()
    return trial

# No production changes: two isolated source namespaces from the same pinned
# baseline, with one exact insertion in the candidate only.
def git_blob(s):
    return hashlib.sha1(f'blob {len(s)}\0'.encode()+s).hexdigest()
canonical=opts.canonical_source.read_bytes()
assert git_blob(canonical)=='77a795a5ba5bb40f866a3f6938c4af253b8494a9'
canon=canonical.decode()
needle='    direction=_unit(old[:,1]-old[:,0],np.array([0.,0.,-1.])).astype(np.float64)'
assert canon.count(needle)==1
candidate=canon.replace(needle,needle+'\n    direction=TURN_INITIAL(direction)',1)
def load_isolated(name,code):
    ns=types.ModuleType('lib.'+name)
    sys.modules[ns.__name__]=ns
    ns.TURN_INITIAL=turn_initial
    exec(compile(code,name,'exec'),ns.__dict__)
    return ns
orig=load_isolated('anterior_temporal_baseline',canon)
trial=load_isolated('anterior_temporal_trial',candidate)
t0=time.monotonic()
A=orig.build_scalp_rest_comb(a,e['rest'],e['body'],style=e['hair_style'],length_m=L,wind=e['wind_force'],binding=sub)
B=trial.build_scalp_rest_comb(a,e['rest'],e['body'],style=e['hair_style'],length_m=L,wind=e['wind_force'],binding=sub)
assert A.guide_lengths_m.tobytes()==B.guide_lengths_m.tobytes()
assert A.guide_paths[:,0].tobytes()==B.guide_paths[:,0].tobytes()
assert A.guide_paths[~sel].tobytes()==B.guide_paths[~sel].tobytes()
assert A.bundle.positions[:,0].tobytes()==B.bundle.positions[:,0].tobytes()
assert A.bundle.radii.tobytes()==B.bundle.radii.tobytes()
assert A.bundle.positions[~target_rows].tobytes()==B.bundle.positions[~target_rows].tobytes()
def quant(x):
    return np.quantile(x,[0,.1,.5,.9,1.]).tolist()
def arc(x):
    return np.linalg.norm(np.diff(x.astype(float),axis=1),axis=2).sum(1)
def compare(label,u,v,select):
    print(label,'count',int(select.sum()),'num changed',int(np.any(u[select].view(np.uint32)!=v[select].view(np.uint32),axis=(1,2)).sum()),
        'arc ratio',quant(arc(v[select])/arc(u[select])),
        'max offset mm',quant(1e3*np.linalg.norm(v[select].astype(float)-u[select].astype(float),axis=2).max(1)),flush=True)
compare('GUIDE',A.guide_paths,B.guide_paths,sel)
compare('CONTROLS',A.bundle.positions,B.bundle.positions,target_rows)
print('PROXY',[(getattr(v,'guide_inside_count'),getattr(v,'child_inside_count'),getattr(v,'child_radius_gap_failures'),getattr(v,'guide_repaired_points'),getattr(v,'child_projected_points'),v.guide_arc_min_ratio,v.guide_arc_max_ratio) for v in (A,B)],'elapsed',time.monotonic()-t0,flush=True)
# Direction compared in transferred tangent plane, not alleged follicular elevation.
posed_target=pu*(tar*ru).sum(1)[:,None]+pv*(tar*rv).sum(1)[:,None]
def angular(paths,j):
    vec=np.diff(paths.astype(float),axis=1)[:,j]
    n=pn
    elev=np.rad2deg(np.arcsin(np.clip((vec*n).sum(1)/np.linalg.norm(vec,axis=1),-1.,1.)))
    tang=vec-n*(vec*n).sum(1)[:,None]
    u=tang/np.maximum(np.linalg.norm(tang,axis=1),1e-20)[:,None]
    angle=np.rad2deg(np.arccos(np.clip((u*posed_target).sum(1),-1.,1.)))
    return angle,elev
for j in (0,1):
    x,ex=angular(A.guide_paths,j);y,ey=angular(B.guide_paths,j)
    print('GUIDE_ANGLE',j,'old',quant(x[sel]),'new',quant(y[sel]),'decrease',quant((x-y)[sel]),'elevation old/new',quant(ex[sel]),quant(ey[sel]),flush=True)

if opts.contact_source_root is None:
    print('HOLD: no pinned contact checkout supplied; visual and physical proof not executed',flush=True)
    raise SystemExit(0)
# Load four immutable research helper sources, not a different groom or contact
# solution. No candidate correction or threshold changes.
proofs={
 'blender/lib/hair_triangle_contact.py':('lib.hair_triangle_contact','1096f2ad0a93232b6743d1789690a52bd87a9007'),
 'tests/native_dense_curve_io.py':('native_dense_curve_io','96e1e76ba9575481cd7c8ab9223b7a39b7a5e4f6'),
 'tests/native_dense_contact_math.py':('native_dense_contact_math','f8699d643d0a77a89981b425850c4cf3ba486b99'),
 'tests/native_continuous_clearance.py':('native_continuous_clearance','4b272f24a605e60a6f8e691731872c7104748476'),
}
for path,(name,sha) in proofs.items():
    data=(opts.contact_source_root/path).read_bytes()
    assert git_blob(data)==sha
    mod=types.ModuleType(name);sys.modules[name]=mod
    exec(compile(data,path,'exec'),mod.__dict__)
from lib import hair_triangle_contact as ct
from lib.hair_strands import StrandBundle,make_native_hair_object
import native_dense_curve_io as pr, native_dense_contact_math as maths
import native_continuous_clearance as continuous
sample=replace(sub,strand_ids=sub.strand_ids[control_rows],root_faces=sub.root_faces[control_rows],
               barycentric=sub.barycentric[control_rows],radius=sub.radius[control_rows])
surface=ct.TriangleSurface(a,e['body']);T=continuous.ActualTriangles(a,e['body'])
proxy=rc.HeadSurface(a,e['body'],b.cap)
rootfaces=sample.cap[sample.faces[sample.root_faces]]
tri=e['body'][rootfaces].astype(float)
normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
normals/=np.linalg.norm(normals,axis=1,keepdims=True)
canonical=np.einsum('ni,nij->nj',sample.barycentric.astype(float),tri)
actual=[]
for k,v in enumerate((A,B)):
    cp=v.bundle.positions[control_rows];cr=v.bundle.radii[control_rows]
    obj=make_native_hair_object('Anterior temporal trial '+str(k),StrandBundle(cp,cr,sample,len(b.cap)),'#332211')
    p_,r_=pr.read_evaluated(obj,len(sample_rows))
    assert p_.shape==(32,85,3) and p_[:,::12].tobytes()==cp.tobytes() and r_[:,::12].tobytes()==cr.tobytes()
    assert np.linalg.norm(p_[:,0]-canonical,axis=1).max()<=5.e-7
    # Native smoothing itself is explicitly not asserted piecewise linear.
    dense=pr.make_poly('Finite linear proof only '+str(k),p_,r_)
    p0,r0=pr.read_evaluated(dense,len(sample_rows))
    assert p0.tobytes()==p_.tobytes() and r0.tobytes()==r_.tobytes()
    actual.append((p0,r0))
assert actual[0][0][:,0].tobytes()==actual[1][0][:,0].tobytes()
assert actual[0][1].tobytes()==actual[1][1].tobytes()
assert actual[0][0][24:].tobytes()==actual[1][0][24:].tobytes()
print('NATIVE_ARC_RATIO',quant(arc(actual[1][0][:24])/arc(actual[0][0][:24])),flush=True)
rows=[]
for k,(p0,r0) in enumerate(actual):
    arr=[]
    for j in range(len(sample_rows)):
        q=continuous.inspect_continuous(T,surface,p0[j],r0[j],rootfaces[j],normals[j])
        old=maths.inspect(surface,proxy,p0[j],r0[j],normals[j],False)[0]
        arr.append((q,old))
    rows.append(arr)
    for ss in (slice(0,24),slice(24,32)):
        q=arr[ss]
        print('CONTACT',k,ss,'radius collision',sum(v['radius_spans'][2]>0 for v,_ in q),
            'radius uncertain',sum(v['radius_spans'][1]>0 for v,_ in q),
            'strict hold',sum(continuous.continuous_hold(v) for v,_ in q),
            'root hold',sum(v['root_source_status']!='outward' or bool(v['root_storage_crossings_um']) for v,_ in q),
            'radius span counts',np.sum([v['radius_spans'] for v,_ in q],axis=0).tolist(),
            'old fail rows',sum(bool(np.any(h)) for _,h in q),
            'old counts',np.sum([h for _,h in q],axis=0).tolist(),flush=True)
newbad=sum(not continuous.continuous_hold(u[0]) and continuous.continuous_hold(v[0]) for u,v in zip(*rows))
newradius=sum(not any(u[0]['radius_spans'][1:]) and any(v[0]['radius_spans'][1:]) for u,v in zip(*rows))
newold=sum(not np.any(u[1]) and np.any(v[1]) for u,v in zip(*rows))
print('NEW_FAILURES',newbad,newradius,newold,'elapsed total',time.monotonic()-t0,flush=True)
print('HOLD: no visual acceptance; small fixed sample is not full-groom contact',flush=True)
