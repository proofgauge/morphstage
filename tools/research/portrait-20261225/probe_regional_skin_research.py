"""Optional material-only anatomical regional skin tones; no personal classification."""
from pathlib import Path
import hashlib
from collections import deque
import numpy as np
WEIGHTS='262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353'
TRIS='c858a19e18ab59247776a77d04437666640def8471dd0b4388d9349c796b9aad'
# Region-minus-cheek directions: forehead from equal mean of four site means
# contrasts in Xiao et al. Table 2; chin from 178-subject Table2 cohort.
# No assignment of a user or character to any study demographic.
DELTA={'forehead_region':np.array([-2.175,.2,.925]), 'chin_region':np.array([-4.11,-.37,.67])}

def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def weights_for_source(path,asset):
    with Path(path).open('rb') as h:
        if hashlib.file_digest(h,'sha256').hexdigest()!=WEIGHTS:raise ValueError('Not official source')
        h.seek(0)
        with np.load(h,allow_pickle=False) as z:
            names=z['vertex_group_names'].tolist();g=z['vertex_groups'];tri=z['triangles'].astype('<u4')
    if g.shape!=(53,37105) or len(set(names))!=53 or tri.shape!=(74000,3) or digest(tri)!=TRIS:raise ValueError('Unexpected source topology')
    if asset['manifest'].get('sourceWeightsSha256')!=WEIGHTS or digest(np.asarray(asset['indices']).reshape(-1,3).astype('<u4'))!=TRIS:raise ValueError('Wrong runtime topology')
    def mask(n):
        a=g[names.index(n)];assert np.isin(a,[0,1]).all();return a.astype(bool)
    core=mask('head')&mask('skin')&mask('skin_exterior')
    assert np.array_equal(asset['masks']['skin'],mask('skin')) and np.array_equal(asset['masks']['head'],mask('head'))
    for name in ('eye_sockets','eye_interiors','eye_exteriors','mouth_sock','upper_lip','lower_lip','teeth','gums','tongue','ears'):
        core&=~mask(name)
    out={};report={}
    for name in DELTA:
        region=mask(name)&core;full=region[tri].all(1);mixed=region[tri].any(1)&~full
        rim=np.unique(tri[mixed][region[tri[mixed]]]);edges=np.unique(np.sort(np.concatenate((tri[full][:,[0,1]],tri[full][:,[1,2]],tri[full][:,[2,0]])),axis=1),axis=0)
        adj={int(i):[] for i in np.flatnonzero(region)}
        for a,b in edges:adj[int(a)].append(int(b));adj[int(b)].append(int(a))
        ring=np.full(len(region),-1,np.int16);ring[rim]=0;q=deque(map(int,rim))
        while q:
            a=q.popleft()
            for b in adj[a]:
                if ring[b]<0:ring[b]=ring[a]+1;q.append(b)
        # Isolated/ambiguous components remain zero. Pure material fade, no lighting.
        w=np.clip(ring.astype(np.float32)/3,0,1);w=w*w*(3-2*w);w[~region]=0
        assert not np.any(w[tri[~full]]>0) and not np.any(w[~core]>0)
        out[name]=w;report[name]={'official_vertices':int(mask(name).sum()),'valid_vertices':int(region.sum()),'positive_vertices':int((w>0).sum()),'full_triangles':int(full.sum()),'outside_or_mixed_nonzero_faces':0}
    assert not np.any((out['forehead_region']>0)&(out['chin_region']>0));return out,report
