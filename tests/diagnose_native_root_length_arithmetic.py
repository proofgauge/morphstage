"""Source-only fresh ear-pool root arithmetic reproduction.
No native curve construction, child-path/contact verdict, render or root export.
"""
import sys,time,hashlib,argparse
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'blender'))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
parser=argparse.ArgumentParser(description='Source-only fresh-pool scalar root arithmetic; no native render')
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
assert b.radius[:60000].tobytes()==h.radius.tobytes()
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
assert E1['hair_style']==E2['hair_style']=='short_textured'
def root_batch(binding,length,e,wanted):
 t0=time.monotonic();field=rc.HeadSurface(a,e['body'],binding.cap)
 guides,lengths=rc._rest_guides(a,binding,e['rest'],e['body'],e['hair_style'],length,e['wind_force'],field)
 guides,_=rc._repair_guide_paths(field,guides,lengths,binding)
 assert guides[:,0].tobytes()==e['body'][binding.cap].astype(np.float32).tobytes()
 direct=[];actual=[];flags=[];potential=[]
 for start in range(0,wanted,hs.BATCH_SIZE):
  stop=min(start+hs.BATCH_SIZE,len(binding.strand_ids));tri=binding.faces[binding.root_faces[start:stop]]
  bary=binding.barycentric[start:stop];gt=guides[tri];curve=np.einsum('ni,nipd->npd',bary,gt,optimize=True);roots=curve[:,0].copy()
  spread=np.maximum.reduce([np.linalg.norm(gt[:,i]-gt[:,j],axis=2) for i,j in ((0,1),(1,2),(2,0))]);div=np.max(spread-spread[:,:1],axis=1)>.006
  dg=gt[np.arange(len(gt)),np.argmax(bary,axis=1),0];add=dg+(roots-dg)*np.float32(1.)
  possible=np.any(roots.view(np.uint32)!=add.view(np.uint32),axis=1)
  if np.any(div):
   dd=gt[div,np.argmax(bary[div],axis=1)];offset=curve[div,:1]-dd[:,:1];fade=np.linspace(1.,.45,guides.shape[1],dtype=np.float32)
   curve[div]=dd+offset*fade[None,:,None]
  direct.append(roots);actual.append(curve[:,0].copy());flags.append(div);potential.append(possible)
 print('guide-only length',length,'steps',guides.shape[1]-1,'elapsed',round(time.monotonic()-t0,3),flush=True)
 return [np.concatenate(x,axis=0)[:wanted] for x in (direct,actual,flags,potential)]
D1,A1,F1,P1=root_batch(b,.035,E1,60000);D2,A2,F2,P2=root_batch(h,.070,E2,60000)
different=lambda x,y:np.any(x.view(np.uint32)!=y.view(np.uint32),axis=1)
raw_diff=different(D1,D2);actual_diff=different(A1,A2);flagdiff=F1!=F2
print('DIRECT_AND_BRANCH_DIFF',int(raw_diff.sum()),int(actual_diff.sum()),'expected247')
print('BRANCH_FLAGS',int(F1.sum()),int(F2.sum()),int(flagdiff.sum()),'potential',int(P1.sum()),int(P2.sum()))
print('DIFF_LOCATION flipped/nonflip, max norm m',int((actual_diff&flagdiff).sum()),int((actual_diff&~flagdiff).sum()),float(np.linalg.norm(A2.astype(float)-A1.astype(float),axis=1).max()))
print('DIFF_BLOCK last/earlier',int(actual_diff[57344:60000].sum()),int(actual_diff[:57344].sum()))

assert not np.any(raw_diff)
assert not np.any(actual_diff & ~flagdiff)
# Exact originating Blender NumPy environment; other versions may have
# different float32 roundoff counts, never report them as the same evidence.
if np.__version__ == '2.2.4':
    assert int(actual_diff.sum()) == 247
