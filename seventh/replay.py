"""Optional second pass under Blender, independent of the C++ checker."""
from pathlib import Path
import argparse
import csv
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import actors
from wear import surf
from wardrobe import read


def tris(q):
    return q[:,[0,1,2,0,2,3]].reshape(-1,3)


def inspect(w,path):
    b=read(path.with_name(path.stem+'-body.npz'))
    with np.load(path,allow_pickle=False) as cache:
        parts={k[:-9]:(cache[k],tris(cache[k[:-9]+'_faces'])) for k in cache.files
               if k.endswith('_vertices')}
        assert len(b)==80 and int(cache['fps'])==24
    faces=np.concatenate([w.faces,w.a['parts']['cornea'].reshape(-1,3)])
    rows=[]
    for i,v in enumerate(b):
        stages={'body':surf(v,faces)}
        total=0
        for key,(points,f) in parts.items():
            tree=surf(points[i],f)
            stages[key]=tree
            for other,mesh in stages.items():
                hits=tree.overlap(mesh)
                if hits:
                    print(path.stem,i,key,other,len(hits),hits[:2],flush=True)
                    total+=len(hits)
        rows.append([path.stem,i,total])
    return rows


def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',type=Path)
    p.add_argument('files',nargs='+',type=Path)
    p.add_argument('--gnm',type=Path,default=actors.GNM_DIR)
    args=p.parse_args(argv)
    actors.GNM_DIR=args.gnm
    w=actors.Porter()
    failed=False
    with args.report.open('x',newline='') as stream:
        out=csv.writer(stream,lineterminator='\n')
        out.writerow(['clip','frame','blender_pairs'])
        for path in args.files:
            rows=inspect(w,path)
            out.writerows(rows)
            stream.flush()
            failed|=any(row[2] for row in rows)
            print(path.stem,'frames',len(rows),flush=True)
    if failed:
        raise ValueError('BVH contacts in '+str(args.report))


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
