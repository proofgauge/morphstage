"""Opt-in source-only scalp ear-membership diagnostic (not production groom).

Run on a verified local Body 4.0 archive and matching installed pack. No network,
raw geometry export, cached-binding mutation, production defaults or contact claim.
"""
from pathlib import Path
import argparse,hashlib,json,sys
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'blender'))
from lib import hair_strands
from lib.gnm_io import load_gnm_asset
WEIGHTS='262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353'
EARS='0ff04c83b305be42f51d96b41a9c8be32423928d732c7d7c0d03921045857559'
TRIS='c858a19e18ab59247776a77d04437666640def8471dd0b4388d9349c796b9aad'

def require(ok,message):
    if not ok: raise ValueError(message)

def digest(a): return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def ear_mask(weights,asset):
    with Path(weights).open('rb') as fh:
        require(hashlib.file_digest(fh,'sha256').hexdigest()==WEIGHTS,'Wrong official weights');fh.seek(0)
        with np.load(fh,allow_pickle=False) as z:
            names=z['vertex_group_names'].tolist();groups=z['vertex_groups'];tri=z['triangles']
            require(len(names)==53 and len(set(names))==53 and groups.shape==(53,37105),'Unexpected source group layout')
            g=groups[names.index('ears')].copy()
            require(g.shape==(37105,) and np.isin(g,[0,1]).all(),'Nonbinary official ear group')
            require(digest(g.astype(np.uint8))==EARS,'Ear group changed')
            require(tri.shape==(74000,3) and tri.dtype.kind in 'iu' and np.all((tri>=0)&(tri<37105)) and digest(tri.astype('<u4'))==TRIS,'Source topology changed')
            ear=g.astype(bool)
            require(int(ear.sum())==1054 and all(np.all(groups[names.index(n)][ear]==1) for n in ('head','skin','skin_exterior')),'Unexpected ear semantics')
    require(asset['manifest'].get('sourceWeightsSha256')==WEIGHTS,'Runtime pack wrong source')
    t=np.asarray(asset['indices']);require(t.size==74000*3 and t.dtype.kind in 'iu' and np.all((t>=0)&(t<37105)) and digest(t.reshape(-1,3).astype('<u4'))==TRIS,'Runtime topology changed')
    require(np.asarray(asset['positions']).shape==(37105,3),'Bad runtime neutral vertices')
    require(np.all(np.asarray(asset['masks']['head'],bool)[ear]) and np.all(np.asarray(asset['masks']['skin'],bool)[ear]),'Runtime ear not on head skin')
    ear.setflags(write=False);return ear

def excluding_ears(original,ear):
    def filtered(asset):
        p,hb,eye,span,front,cut,cap,faces,roots,_=original(asset)
        source=cap[faces];source=source[~ear[source].any(1)]
        newcap=np.unique(source); remap=np.full(len(p),-1,dtype=np.int64); remap[newcap]=np.arange(len(newcap))
        require(not ear[newcap].any() and np.array_equal(newcap,cap[~ear[cap]]),'Unexpected support vertex removal')
        roots=roots[np.isin(roots,newcap)]
        return p,hb,eye,span,front,cut,newcap,remap[source],roots,remap
    return filtered

def probe(weights,asset):
    ear=ear_mask(weights,asset);old=hair_strands.prepare_scalp_binding(asset,1.)
    old_tri=old.cap[old.faces];old_roots=old_tri[old.root_faces]
    with patch.object(hair_strands,'_scalp',excluding_ears(hair_strands._scalp,ear)):
        new=hair_strands.prepare_scalp_binding(asset,1.)
        half=hair_strands.prepare_scalp_binding(asset,.5)
    t=new.cap[new.faces];r=t[new.root_faces]
    require(np.array_equal(t,old_tri[~ear[old_tri].any(1)]) and not ear[r].any(),'Ear face exclusion invariant failed')
    require(len(new.strand_ids)==len(old.strand_ids)==120000 and np.array_equal(new.strand_ids,old.strand_ids),'Budget/ID changed')
    for field in ('strand_ids','barycentric','radius'):
        x,y=getattr(old,field),getattr(new,field);require(x.tobytes()==y.tobytes(),'Immutable random attributes changed')
        require(y[:len(half.strand_ids)].tobytes()==getattr(half,field).tobytes(),'Half-density not nested')
    require(half.root_faces.tobytes()==new.root_faces[:len(half.strand_ids)].tobytes(),'Half-density roots not nested')
    p=np.asarray(asset['positions'],np.float64)
    old_p=np.einsum('ni,nij->nj',old.barycentric,p[old_roots]);new_p=np.einsum('ni,nij->nj',new.barycentric,p[r]);d=np.linalg.norm(old_p-new_p,axis=1)*1000.
    report=dict(ear_vertices=int(ear.sum()),old_cap=len(old.cap),old_faces=len(old.faces),old_ear_cap_vertices=int(ear[old.cap].sum()),old_ear_touch_faces=int(ear[old_tri].any(1).sum()),old_ear_touch_roots=int(ear[old_roots].any(1).sum()),old_wholly_ear_roots=int(ear[old_roots].all(1).sum()),old_area_m2=old.area_m2,new_cap=len(new.cap),new_faces=len(new.faces),new_area_m2=new.area_m2,new_roots=len(new.strand_ids),new_ear_touch_roots=int(ear[r].any(1).sum()),changed_source_faces=int(np.count_nonzero(np.any(old_roots!=r,axis=1))),root_shift_mm_quantiles=np.quantile(d,[.5,.9,.99,1.]).tolist(),density_increase_pct=100*(old.area_m2/new.area_m2-1),scope='neutral source membership only, fresh binding; no contact, render or migration pass')
    print(json.dumps(report,indent=2,allow_nan=False))
    return report

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--weights',required=True,type=Path);a.add_argument('--pack',required=True,type=Path);ns=a.parse_args();probe(ns.weights,load_gnm_asset(ns.pack))
