"""Map skin/garment intersections to body regions. Run from headless Blender."""
import sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from walk import Walker, PICKS
from cut import panels, panel_faces, shirt, dress


def main(cache):
    w = Walker()
    sheets = np.load(cache, allow_pickle=False)["cloth"]
    body_faces = w.faces.tolist()
    for f in range(len(sheets)):
        p, r = w.sample(f)
        p[:,2] -= p[0,2]
        skin = w.skin(p,r)
        tree = BVHTree.FromPolygons(skin.tolist(),body_faces,all_triangles=True)
        print(f, 'height',skin[:,1].max(),'floor',skin[:,1].min())
        points, quads, borders=shirt(p,r,f)
        points = dress(points,quads,borders,tree)
        hit=tree.overlap(BVHTree.FromPolygons(points.tolist(),quads))
        if hit:
            sample = np.array([skin[w.faces[i]].mean(axis=0) for i,j in hit])
            body_count = np.bincount(np.array([quads[j][0]//96 for i,j in hit]))
            print("top",len(hit), 'rows',body_count,'span',(sample-p[0]).min(axis=0).round(3),(sample-p[0]).max(axis=0).round(3))
        for name, xyz, closed, thickness in panels(p,r,f,sheets[f]):
            faces = panel_faces(*xyz.shape[:2],closed)
            a = BVHTree.FromPolygons(xyz.reshape(-1,3).tolist(),faces)
            hits = tree.overlap(a)
            if hits:
                joint,ct = np.unique(w.labels[w.faces[[i[0] for i in hits]]],return_counts=True)
                print(name,len(hits),dict(zip(map(int,joint),map(int,ct))),min(i[1]//xyz.shape[1] for i in hits),max(i[1]//xyz.shape[1] for i in hits))
    print("Checked",len(sheets),"raw upper and lower panels before subdivision and thickness.")


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]))
