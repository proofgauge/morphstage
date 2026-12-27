from view import *
from costume import *
def scene(key):
    lib.start();bank.clear()
    load(key)
    m=Model()
    m.brick('studio',[0,0,-.061],[3.2,3.2,.121],stone,LEAF)
    for name,k,v,f,_ in m.items():send(k,np.pad(v,[(0,0),(0,4)]),f)
    lib.commit()
def plate(a,w,aa,ao,detail=False):
    angle=a*pi/180
    z=1.397 if detail else .944
    reach=2.986 if detail else 5.7
    eye=V([reach*sin(angle),-reach*cos(angle),z+.174])
    h=w*3//2
    cam=V([*eye,0,0,z,14.21],'f')
    lib.prepare(w,h,ao,aa,0,ptr(cam))
    out=np.empty((h,w,3),'B')
    data=V([*unit(V([-.783,-1.162,1.341])),1.464,1.253,1.11,.319,.377,.46,.132,.192,.32,.81,.822,.831,.712,0,1,0,0,.126],'f')
    lib.render(ptr(data),3 if aa<3 else 6,ptr(out))
    return Image.fromarray(out)
def pages(out,small=False,jobs=roles):
    out.mkdir(exist_ok=True,parents=True)
    for role in jobs:
        for y in years:
            key=role+'-'+str(y)
            scene(key)
            for a,name in zip([0,90,180,28],['front','side','back','detail']):
                if small and name!='front':continue
                q=plate(a,252 if small else 608,2 if small else 4,3 if small else 8,name=='detail')
                q.save(out/(key+'-'+name+'.jpg'),quality=94,subsampling=0)
            print(key,flush=True)
if __name__=='__main__':
    pages(Path(sys.argv[1]),'test' in sys.argv)
