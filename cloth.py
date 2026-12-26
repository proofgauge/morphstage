"""Fabric codes, physical units and per-layer overrides for one look."""
import math

# Number, thickness (mm), mass (g/square metre), relative bending resistance.
FIBRES={1:(.72,155.,.43),2:(1.85,320.,1.),3:(2.85,490.,1.82)}

def fabric(row,outer=False):
    p='outer_' if outer else ''
    code=float(row.get(p+'fabric',0.) or row.get('fabric',2.))
    if code not in FIBRES:raise ValueError('fabric must be 1, 2 or 3')
    values=[row.get(p+name,0.) or value for name,value in zip(('mm','gsm','bend'),FIBRES[code])]
    if not all(math.isfinite(x) and x>0. for x in values):raise ValueError('positive fabric values required')
    mm,gsm,bend=values
    return mm*.001,gsm*.001,bend

def metadata(d):
    return {k:v for outer in (False,True) for k,v in zip(
        [('outer_' if outer else '')+s for s in ('thickness_m','mass_kg_m2','bending')],fabric(d,outer))}

def switches(parser):
    parser.add_argument('--fabric',type=int,choices=(1,2,3))
    for key in ('mm','gsm','bend'):
        parser.add_argument('--'+key,type=float)

def select(row,args,outer=False):
    p='outer_' if outer else ''
    if args.fabric:
        row[p+'fabric']=args.fabric
        for key in ('mm','gsm','bend'):row[p+key]=0.
    for key in ('mm','gsm','bend'):
        value=getattr(args,key)
        if value is not None:
            if not math.isfinite(value) or value<=0:raise ValueError(key+' must be positive')
            row[p+key]=value
    fabric(row,outer)
