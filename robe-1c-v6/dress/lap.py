"""Compare the same world coordinates across two different garment topologies."""
import numpy as np
from .check import triangles
from .run import save


def lap(path):
    with np.load(path, allow_pickle=False) as take:
        faces = triangles(take['robe_faces'])
        points = take['robe_vertices'][0].astype(float)
    root, b, c = points[faces].transpose(1, 0, 2)
    e, g = b-root, c-root
    area = e[:, 0]*g[:, 2]-e[:, 2]*g[:, 0]

    def height(x, z):
        # Cast down through the lap at 700 mm, stopping at 300 mm.
        with np.errstate(invalid="ignore", divide="ignore"):
            u = ((x-root[:, 0])*g[:, 2]-(z-root[:, 2])*g[:, 0])/area
            v = (e[:, 0]*(z-root[:, 2])-e[:, 2]*(x-root[:, 0]))/area
        ok = (u >= 0) & (v >= 0) & (u+v <= 1)
        y = root[ok, 1]+e[ok, 1]*u[ok]+g[ok, 1]*v[ok]
        hit=y[(y < .700) & (y > .300)]
        return 1000*hit.max() if len(hit) else None

    return height


def compare(work,path):
    old,new=lap(work/'knee0.npz'),lap(work/'knee1.npz')
    table=[]
    for radius in (117,137):
        for z in range(0,81,5):
            row=dict(x_mm=radius,z_mm=z)
            for label,measure in (('v5',old),('v6',new)):
                a,b,c=[measure(x*.001,z*.001) for x in (-radius,0,radius)]
                for col,height in zip(('minus_x','center','plus_x'),(a,b,c)):
                    if height is None and (label,radius,z,col)!=('v5',137,80,'plus_x'):
                        raise ValueError(f'missing surface at {label} {radius} {z} {col}')
                    row[label+'_'+col+'_mm']='MISS' if height is None else round(height,2)
                row[label+'_drop_mm']='MISS' if None in (a,b,c) else round(.5*(a+c)-b,2)
            if radius==117 and 15<=z<=35 and row['v6_drop_mm']<=0:
                raise ValueError('raised centre between knees')
            table.append(row)
    save(path,table)
