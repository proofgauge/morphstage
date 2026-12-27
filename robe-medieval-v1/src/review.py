"""Independent geometry, clay lighting and read-back checks for the fitting sheet."""
from studio import *
from fit import Audit
import csv
TEST=[(name,'stand',0,'mid') for name in styles]
TEST+=[(name,'bow',67,shape) for name in ('grey_monk_up','grey_monk_down') for shape in ('slim','stout','aged')]
TEST+=[('bishop_1425','raise',36,'mid'),('king_1220','walk',5,'mid'),('white_nun_up','kneel',70,'mid')]
def verify():
    out=ROOT/'out'
    out.mkdir(exist_ok=True)
    results=[]
    for name,act,f,shape in TEST:
        m=build(name,act,f,shape)
        a=Audit()
        n=a.contact(True)
        if act=='stand':
            file=ROOT/'models'/(name+'.glb')
            obj=decode(file)
            assert set(obj[0])==set(parts)
            for k,g in obj[0].items():
                for key,(v,triangles) in g.items():
                    p,_,_,_,ix=collect(parts[k][key])
                    assert np.array_equal(p,v[:,[0,2,1]]*[1,1,-1])
                    assert np.array_equal(triangles,ix)
        result=[name,act,shape,f,n,round(m.gap*1000,3),round(float(a.cached[1].v[:,1].min())*1000,3)]
        results.append(result)
        print(*result,flush=True)
        if act!='stand' or name in ('grey_monk_down','king_1220','bishop_1425','elder_1350'):
            g=Stage(packed(),True)
            im=triptych(g,416,682,4)
            im.save(out/('gray_'+name+'_'+act+'_'+shape+'.jpg'),quality=94,subsampling=0)
    with (ROOT/'fit.csv').open('w') as file:
        table=csv.writer(file,lineterminator='\n')
        table.writerow(['style','action','build','frame','intersections','gap_mm','lowest_mm'])
        table.writerows(results)
    assert all(r[4]==0 and r[5]<36 and r[6]>=-.1 for r in results)
if __name__=='__main__': verify()
