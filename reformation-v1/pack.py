"""Verify the full three-view set and detail images, write the offline catalogue."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from PIL import Image
import numpy as np
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from costume import roles,years
src=Path(sys.argv[1]);files=[];diff=[]
for job in roles:
    for a in ['front','side','back','detail']:
        views=[]
        for y in years:
            p=src/(job+'-'+str(y)+'-'+a+'.jpg')
            with Image.open(p) as im:
                if im.size!=(608,912):raise ValueError(p,im.size)
                views.append(np.asarray(im.convert('L'),dtype='i'))
            files.append(p)
        changed=(np.abs(views[0]-views[1])>=20).mean()
        if changed<.01:raise ValueError(job,a,changed)
        diff.append((job,a,round(changed,6)))
with open('comparison.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['role','view','fraction_delta_20']);w.writerows(diff)
out=Path('preview/dress.zip')
out.parent.mkdir(exist_ok=True)
with ZipFile(out,'w',ZIP_DEFLATED) as z:
    for p in files+list(map(Path,['index.html','README.md','資料.md','直し方.md','measurements.csv','comparison.csv'])):
        z.write(p,p.name)
with ZipFile(out) as z:
    if z.testzip() or out.stat().st_size>25_000_000:raise ValueError(out)
    print(len(z.namelist()),out.stat().st_size)
