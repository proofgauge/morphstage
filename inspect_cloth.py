"""Re-open the exported samples in a new background Blender process."""
from pathlib import Path
import argparse,csv,sys
import numpy as np
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import wardrobe as w
from outer import dimensions

def run(args):
    w.ac.GNM_DIR=args.gnm
    actor=w.ac.Playback()
    with (HOME/'examples.csv').open(encoding='utf-8') as fp:
        jobs={r['clip']:r for r in csv.DictReader(fp)}
    table=[];all_rows=[];columns={}
    for token in args.names:
        k,sep,file=token.partition('=')
        path=Path(file) if sep else args.folder/(k+'.npz')
        job=jobs[k]
        b=w.read((args.additional if args.additional and k in ('down','chair','stoop') else args.folder)/(k+'-body.npz'))
        d=w.style(HOME/'wardrobe.csv',job['look'])
        with np.load(path,allow_pickle=False) as z:
            loop=bool(z['loop'])
            assert int(z['fps'])==24 and len(b)==int(job['frames'])
            assert loop==('--loop' in job['fit_flags'])
            keys=['robe','belt']
            if d['outer']:keys.append('veil' if d['outer']==2 else 'mantle')
            parts={key:tuple(z[key+'_'+suffix] for suffix in ('vertices','faces','uv')) for key in keys}
            elapsed=float(z['cpu_wall_seconds'])
        seat=float(job['fit_flags'].split('--seat ')[1].split()[0]) if '--seat' in job['fit_flags'] else 0.
        stats={}
        if d['outer']:
            x=parts[keys[-1]][0]
            flat=dimensions(x)
            target=np.array([d['outer_width'],d['outer_drop']])
            ins=np.concatenate([b[:,:,0],parts['robe'][0][:,:,0],parts['belt'][0][:,:,0]],1)
            ratio=np.ptp(np.concatenate([ins,x[:,:,0]],1),axis=1)/np.ptp(ins,axis=1)
            stats=dict(width_ratio=ratio,flat_metres=flat,flat_error_percent=100.*(flat/target-1.))
        tab,errors=w.audit(actor,b,parts,d,0.,seat,loop,stats)
        if errors:raise ValueError((k,errors[:3]))
        for i in range(len(b)):
            row={'motion':k,'frame':i}
            row.update({key:round(float(x[i]),7) for key,x in tab.items()})
            columns.update(dict.fromkeys(row))
            all_rows.append(row)
        pick=lambda suffix:[v for j,v in tab.items() if j.endswith(suffix)]
        row=dict(motion=k,frames=len(b),look=job['look'],sample_frame=job['pose'],
                 seconds_per_frame=round(elapsed/len(b),5),
                 intersection_pairs=int(np.sum(pick('_pairs'))),
                 floor_min_mm=round(float(np.min(pick('_floor_m')))*1000,4),
                 reversal_max_mm=round(float(np.max(pick('_reversal_mm'))),3),
                 midpoint_max_mm=round(float(np.max(pick('_midpoint_mm'))),3))
        for label in ('width_error_percent','drop_error_percent','width_ratio'):
            row['max_abs_'+label]=round(float(np.max(np.abs(tab[label]))),4) if label in tab else ''
        table.append(row)
        print(k,len(b),row['seconds_per_frame'],row['reversal_max_mm'],flush=True)
    for filename,rows,headers in [(args.frames,all_rows,columns),(args.summary,table,table[0])]:
        with filename.open('x',encoding='ascii',newline='') as fp:
            out=csv.DictWriter(fp,list(headers))
            out.writeheader()
            out.writerows(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('names',nargs='+',help='For example walk or walk=work/run.npz')
    p.add_argument('--additional',type=Path)
    p.add_argument('--frames',type=Path,default=Path('checks.csv'))
    p.add_argument('--summary',type=Path,default=Path('motion-results.csv'))
    p.add_argument('--gnm',type=Path,default=w.ac.GNM_DIR)
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
