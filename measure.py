"""Convert NIST's measured averages under CIE standard D65 into whole colour triplets.
Source references, modifications and data licences are in SOURCES.md.
"""
from pathlib import Path
import csv,sys,hashlib
import numpy as np

def palette(folder,out):
    names=['reflectance.txt','observer.csv','day.csv']
    expected=['ce9aac735d9d83b4b874b98d45f1ebda682cdc0e652f804efe00ab2fce0c25d9',
              'fa663e3535a7e0763a745993a1f0a192eb0275ac46ad2d1befd7626841e713c1',
              'e76f210bffff3d552ef7113025da5f325d5dfec200dd4b878b1a2f3a507032cb']
    for name,digest in zip(names,expected):
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest:raise ValueError(name+' updated, check column definitions')
    rows=list(csv.reader((folder/names[0]).read_text(encoding='latin1').splitlines()))
    assert all(v=='Average' for v in rows[7][4:401:4])
    data=np.array([[r[0],*r[4:401:4]] for r in rows[8:]],float)
    cmf=np.loadtxt(folder/names[1],delimiter=',')
    day=np.loadtxt(folder/names[2],delimiter=',')
    nm=cmf[:,0]
    assert np.array_equal(nm,np.arange(360,831))
    power=np.interp(nm,day[:,0],day[:,1])
    weights=power[:,None]*cmf[:,1:]
    spectra=np.stack([np.interp(nm,data[:,0],s) for s in data[:,1:].T])
    xyz=spectra@weights/weights[:,1].sum()
    white=weights.sum(0)/weights[:,1].sum()
    u,v,w=np.cbrt(xyz/white).T
    lab=np.stack([116*v-16,500*(u-v),200*(v-w)],1)
    rgb=xyz@np.array([[3.2404542,-1.5371385,-.4985314],[-.969266,1.8760108,.041556],[.0556434,-.2040259,1.0572252]]).T
    assert rgb.min()>.00314 and rgb.max()<1
    codes=np.rint(255*(1.055*rgb**(1/2.4)-.055)).astype('uint8')
    with out.open('w',newline='',encoding='utf8') as fp:
        writer=csv.writer(fp)
        writer.writerow(['reference','L','a','b','sRGB'])
        for i in np.argsort(lab[:,0]):
            writer.writerow([int(i)+1,*np.round(lab[i],4),codes[i].tobytes().hex().upper()])
    print(len(codes),'swatches',lab.min(0),lab.max(0),white)
if __name__=='__main__':palette(Path(sys.argv[1]),Path(sys.argv[2]))
