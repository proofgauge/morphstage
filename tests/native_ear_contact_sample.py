"""Predeclared native ear migration paired physical-audit sampling.

Selection uses only immutable source material IDs/topology, before any comb
geometry or contact is inspected. Old physical verdicts are not inherited.
"""
import hashlib
import json
import numpy as np

OLD71=np.unique(np.r_[np.arange(0,8192,128),[243,610,1352,1537,4970,5265,7679]]).astype(np.int64)
RELOCATED_STRATA=48

def rows_bytes(a):return np.ascontiguousarray(a).tobytes()

def all_edges(faces):
    e=np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1)
    uniq,n=np.unique(e,axis=0,return_counts=True)
    return uniq[n==1]

def select_sample(prior,old,new,ear):
    # Historical old-71 rows refer to immutable material strand IDs, not
    # row order accidentally shared after a topology migration.
    want=prior.strand_ids[OLD71]
    lookup={int(v):i for i,v in enumerate(old.strand_ids)}
    historical=np.array([lookup[int(v)] for v in want],np.int64)
    old_src=old.cap[old.faces[old.root_faces]]
    new_src=new.cap[new.faces[new.root_faces]]
    prior_src=prior.cap[prior.faces[prior.root_faces]][OLD71]
    same_hist=np.all(old_src[historical]==prior_src,axis=1)&np.all(old.barycentric[historical].view(np.uint32)==prior.barycentric[OLD71].view(np.uint32),axis=1)&(old.radius[historical].view(np.uint32)==prior.radius[OLD71].view(np.uint32))
    if not np.array_equal(old.strand_ids,new.strand_ids) or rows_bytes(old.barycentric)!=rows_bytes(new.barycentric) or rows_bytes(old.radius)!=rows_bytes(new.radius):
        raise ValueError("Changed ordered material IDs or binding values; HOLD")
    stable=~ear[old_src].any(1)
    if np.any(old_src[stable]!=new_src[stable]) or np.any(ear[new_src]):
        raise ValueError("Migration violated source-face contract; HOLD")
    retained=historical[same_hist&stable[historical]]
    historical_relocated=historical[same_hist&~stable[historical]]
    historical_source_drift=historical[~same_hist]
    invalid=np.flatnonzero(~stable)
    p=np.arange(RELOCATED_STRATA,dtype=np.int64)*(len(invalid)-1)//(RELOCATED_STRATA-1)
    sampled_invalid=np.unique(np.r_[invalid[p],historical_relocated])
    oldfaces=old.cap[old.faces];newfaces=new.cap[new.faces]
    ob=all_edges(oldfaces);nb=all_edges(newfaces)
    old_edge={tuple(x) for x in ob}
    new_edges={tuple(x) for x in nb if tuple(x) not in old_edge}
    edge_face_ids=[]
    for j,face in enumerate(newfaces):
        if any(tuple(sorted((int(face[k]),int(face[(k+1)%3])))) in new_edges for k in range(3)):
            edge_face_ids.append(j)
    # One preselected first ordered material row per newly exposed face,
    # plus its first stable row and first relocated row where available.
    # A face with no root is a source allocation failure, never skipped.
    edge_rows=[]
    for j in edge_face_ids:
        rows=np.flatnonzero(new.root_faces==j)
        if not len(rows):raise ValueError("New exposed face without a material root; HOLD")
        edge_rows.append(int(rows[0]))
        for subset in (rows[stable[rows]],rows[~stable[rows]]):
            if len(subset):edge_rows.append(int(subset[0]))
    edge_rows=np.unique(np.asarray(edge_rows,np.int64))
    sample=np.unique(np.r_[retained,sampled_invalid,edge_rows,historical_source_drift])
    tags={name:np.isin(sample,group) for name,group in (
        ("historical_retained",retained),("migration_strata",sampled_invalid),
        ("historical_relocated",historical_relocated),("new_edge_faces",edge_rows),
        ("historical_source_drift",historical_source_drift))}
    payload=dict(rows=sample.tolist(),strand_ids=old.strand_ids[sample].tolist(),
                 tags={k:v.astype(int).tolist() for k,v in tags.items()})
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    report=dict(sample=len(sample),old71=len(OLD71),old71_material_match=int(same_hist.sum()),
        retained_historical=len(retained),historical_relocated=len(historical_relocated),
        historical_source_drift=len(historical_source_drift),relocated_strata=len(sampled_invalid),
        new_boundary_edges=len(new_edges),new_exposed_faces=len(edge_face_ids),new_edge_sample=len(edge_rows),
        stable_sample=int(stable[sample].sum()),relocated_sample=int((~stable[sample]).sum()),
        new_edge_stable=int(stable[edge_rows].sum()),new_edge_relocated=int((~stable[edge_rows]).sum()),selection_digest=digest,
        rows=sample.tolist(),tags={k:int(v.sum()) for k,v in tags.items()})
    return sample,tags,stable[sample],report
