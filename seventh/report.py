"""Merge all shot checks. A missing shot or frame is a hard failure."""
import argparse
import csv
from pathlib import Path
from .players import FRAMES, JOBS, HEIGHTS
from .run import write_csv


def read(path):
    with path.open(encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def index(paths):
    table={}
    for path in paths:
        for row in read(path):
            key=row['clip'],int(row['frame'])
            if key in table:
                raise ValueError(f'duplicate frame {key}')
            table[key]=row
    return table


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--blender',type=Path,nargs='+',required=True)
    p.add_argument('--details',type=Path,required=True)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    blender=index(a.blender)
    props=index([a.details])
    shots=[(r,action,h,'') for r,actions in JOBS.items() for action in actions for h in HEIGHTS]
    shots.extend(('monk','stand',h,'-lowered') for h in HEIGHTS)
    complete=[]
    summary=[]
    for role,action,h,variant in shots:
        label=f'{role}-{action}-{h}{variant}'
        rows=read(a.folder/(label+'.csv'))
        if len(rows)!=FRAMES or [int(row['frame']) for row in rows]!=list(range(FRAMES)):
            raise ValueError('frame count or order '+label)
        pairs=0
        for i,row in enumerate(rows):
            key=label,i
            row['blender_pairs']=blender.pop(key)['blender_pairs']
            if action not in ('stand','walk') or (role,action)==('monk','walk'):
                extra=props.pop(key)
                for field in ['prop_pairs','lap_drop_mm','strap_angle_deg']:
                    row[field]=extra[field]
            pairs+=sum(int(v) for k,v in row.items() if k.endswith('_pairs'))
            complete.append(dict(clip=label,**row))
        def values(suffix):
            return [float(v) for row in rows for k,v in row.items() if k.endswith(suffix) and v!='']
        if pairs or min(values('_floor_mm'))<0:
            raise ValueError(label+' contacts')
        tilt=values('strap_angle_deg')
        summary.append(dict(clip=label,frames=len(rows),fps=24,seconds=round(len(rows)/24,4),
                         height_m=h/100,pairs=pairs,blender_frames=len(rows),
                         min_floor_mm=min(values('_floor_mm')),
                         max_reversal_mm=max(values('_reversal_mm')),
                         max_midpoint_mm=max(values('_midpoint_mm')),
                         min_lap_drop_mm=min(values('lap_drop_mm'),default=''),
                         strap_swing_deg=round(max(tilt)-min(tilt),3) if tilt else ''))
    if blender or props:
        raise ValueError('extra rows')
    columns=dict.fromkeys(k for row in complete for k in row)
    write_csv(a.output/'frames.csv',[{k:row.get(k,'') for k in columns} for row in complete])
    write_csv(a.output/'results.csv',summary)
    print(len(shots),'shots',len(complete),'frames')


if __name__=='__main__':
    main()
