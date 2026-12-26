"""GNM Body 4.0 shared head surface. Rest space in metres, detail equations in mm."""
import csv, json, heapq
from pathlib import Path
import numpy as np

HOME=Path(__file__).resolve().parent
ZERO=np.array([0.,1.604,.112])
SIG='262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353'
EMOTIONS=('quiet','sad','surprise','fear','joy','prayer','speech')
def ease(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3.-2.*t)
def unit(v):
    return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
def rgb(h):
    return np.array(list(bytes.fromhex(h)),float)/255.
def linear(s):
    return np.where(s<=.04045,s/12.92,((np.maximum(s,0)+.055)/1.055)**2.4)
def normal(v,f):
    a,b,c=v[f].transpose(1,0,2)
    face=np.cross(b-a,c-a)
    out=np.zeros_like(v)
    for i in range(3): np.add.at(out,f[:,i],face)
    return unit(out)
def actor(key,table=HOME/'cast.csv',**options):
    with open(table,encoding='utf-8-sig') as fp:
        row=next(x for x in csv.DictReader(fp) if x['id']==key)
    row.update({k:v for k,v in options.items() if v is not None})
    for k in ('age','build','bone','wave','wide','bridge','chin','lip','spacing','tilt','wing','mouth','height'):row[k]=float(row[k])
    for k in ('skin','iris','dark'):row[k]=rgb(row[k])
    row['seed']=int(row['seed'])
    if not (20<=row['age']<=85 and -1<=row['build']<=1 and 0<=row['bone']<=1):raise ValueError('age/build/bone')
    return row
def lower_lip(p,f):
    # Lips overlap in rest space. Distinguish the sheets along the surface,
    # not with a height threshold that tears the central seam when speaking.
    x,y,z=p.T
    inside=(abs(x)<33)&(abs(y+70)<19)&(z>9)
    graph={}
    for tri in f[inside[f].all(1)]:
        for j,k in zip(tri,tri[[1,2,0]]):
            w=np.linalg.norm(p[k]-p[j])
            graph.setdefault(j,{})[k]=w;graph.setdefault(k,{})[j]=w
    def distance(seeds):
        cost=np.full(len(p),78.)
        queue=[]
        for i in seeds:cost[i]=0.;heapq.heappush(queue,(0.,i))
        while queue:
            a,i=heapq.heappop(queue)
            if a>cost[i]:continue
            for k,w in graph.get(i,{}).items():
                if a+w<cost[k]:
                    cost[k]=a+w;heapq.heappush(queue,(a+w,k))
        return cost
    up=distance([24011,26027,24014,25188])
    down=distance([26025,26026,24007,25191])
    t=ease(24,13,abs(x))*ease(14,7,abs(y+70))*ease(10,23,z)
    return (1-t)*ease(4,-4,y+70.)+t*ease(-2.75,2.75,up-down)
class Base:
    def __init__(self,root):
        root=Path(root)
        d=json.loads((root/'body.json').read_text(encoding='utf-8-sig'))
        if d['vertexCount']!=37105 or d['sourceWeightsSha256']!=SIG:raise ValueError('Expected the official GNM Body 4.0 export')
        def chunk(name):
            field,filename=('parts','parts') if name.startswith('idx_') else ('chunks','body')
            m=d[field][name]
            return np.memmap(root/(filename+'.bin'),dtype=m['dtype'],mode='r',offset=m['offset'],shape=tuple(m['shape'])).copy()
        self.rest=chunk('positions')
        self.p=(self.rest-ZERO)*1000.
        self.skin=chunk('idx_skin').reshape(-1,3).astype(np.int32)
        self.keep=self.p[self.skin,1].max(1)>-164.
        self.faces=self.skin[self.keep]
        self.ix,self.f=np.unique(self.faces.reshape(-1),return_inverse=True)
        self.f=self.f.reshape(-1,3).astype(np.int32)
        self.canonical=self.p[self.ix]
        self.jaw=chunk('idx_teeth').reshape(-1,3).astype(np.int32)
        self.mouth=chunk('idx_tongue').reshape(-1,3).astype(np.int32)
        self.uv=(chunk('uvs')[self.ix]-[0.,.57])/[.5,.43]
        self.uv=np.clip(self.uv,.001,.999)
        self.lower=lower_lip(self.p,self.faces)
        self.read=chunk
        self.norm=normal(self.canonical,self.f)
        self.centres=(chunk('jointBind')[[7,6]]-ZERO)*1000
        self.bone=chunk('skinIndex')
        self.weight=chunk('skinWeight')
        self.anchor=self.ix[(self.canonical[:,1]>28)&(self.canonical[:,2]<-22)]
        self.joint=chunk('jointBind')[5]
        self.seam=np.intersect1d(self.ix,self.skin[~self.keep])
    def body_pose(self,pose):
        if pose.shape!=(37105,3) or not np.isfinite(pose).all():raise ValueError('GNM frame')
        u=self.rest[self.anchor].astype(float)
        v=pose[self.anchor].astype(float)
        a,b=u.mean(0),v.mean(0)
        U,S,V=np.linalg.svd((u-a).T@(v-b))
        R=U@np.diag([1,1,np.linalg.det(U@V)])@V
        scale=np.sum(S)/np.sum((u-a)**2)
        return R,scale,b+(ZERO-a)@R*scale

def pose_values(mood,amount=1.,blink=0.,squint=0.,talk=.62):
    if mood not in EMOTIONS:raise ValueError(mood)
    if not all(0.<=a<=1. for a in (amount,blink,squint,talk)):raise ValueError('expression weights must lie in [0,1]')
    sad,shock,afraid,smile,pray,speak=[float(mood==h)*amount for h in EMOTIONS[1:]]
    blink=max(blink,pray)
    return np.array([sad,shock,afraid,smile,pray,speak,np.clip(blink,0,1),squint,talk])

def shape(base,d,values,look=(0,0),study=False):
    sad,shock,fear,joy,pray,speak,blink,squint,talk=values
    xyz=base.p
    x,y,z=xyz.T
    a=np.abs(x-.25);s=np.sign(x-.25)
    woman=float(d['sex']=='F')
    age=(d['age']-32)/38.
    b=d['bone'];fat=d['build']
    face=ease(-44.,-3.,z)
    def G(X,Y,W,H):
        return np.exp(-((a-X)/W)**2-((y-Y)/H)**2)*face
    v=xyz.copy()
    for k,c in [('weight',.39*fat),('age',.47*age),('gender',.34-.7*woman),
                ('jaw_sharpness',.73*b-.38*woman),('cheek_prominence',.43*b),
                ('brow_depth',.42*b),('nose_projection',.56*(d['bridge']-1))]:
        v+=base.read('morph_'+k)*(c*1000.)
    v[:,0]*=1+(d['wide']-1)*(.56+.44*ease(12,50,a))
    v[:,0]+=s*(31*(d['spacing']-1)-31*(d['wide']-1)*.67)*G(31,0,24,30)
    v[:,1]+=(d['chin']-1)*(y+64)*ease(-59,-92,y)*face
    v[:,2]+=G(0,-30,16,27)*41*(d['bridge']-1)
    v[:,0]+=s*G(13,-40,8,10)*(d['lip']-1)*10.
    v[:,1]+=G(0,-69,17,10)*(d['lip']-1)*(y+70)
    # Give the nasal bone and malar arch distinct light-facing planes.
    if not study:
        v[:,2]+=(3.7*b+.85)*G(29,17,28,8)+2.4*b*G(8,13,15,15)
        v[:,2]-=(2.55*b+1.5)*G(33,6,19,8)
        v[:,2]+=(4.9*b+1.8*fat+1.1)*G(44,-22,19,12)
        v[:,2]-=(4.2*b-3.8*fat+1.3)*G(49,-53,15,23)
        v[:,0]+=s*((4.8*b+fat*2.)*G(53,-20,20,18)+(b*6-3.5*woman+2.*fat)*G(56,-80,15,24))
        v[:,0]-=s*(5.3*b-2.*fat)*G(57,-51,13,20)
        v[:,2]+=G(0,-18,10,22)*(4.1*b+1.7)+G(1,-36,12,7)*2.7
        v[:,2]-=G(17,-39,4,10)*2.1+G(13,-44,7,3)*1.65
        v[:,2]+=G(1,-100,21,15)*4.-G(0,-84,18,5)*1.85
        v[:,1]-=(1.+3.2*max(age,0))*G(36,-45,17,20)
        v[:,2]+=G(31,-11,14,4.2)*(.85+1.2*age)
        v[:,2]-=G(28,-15,12,3.7)*(.74+.85*age)
        crease=a-(16-.49*(y+40))
        v[:,2]-=(.86+1.03*age)*np.exp(-(crease/2.6)**2-((y+55)/19)**2)*face
        v[:,2]+=1.7*G(14,-39,6.,4.5)+.9*G(2,-42,3,4)
        v[:,2]-=1.24*G(31,8,11,2.2)+.54*G(14,9,4,7)
        v[:,2]+=1.45*G(8,-58,12,5)+.65*G(0,-75,12,5)
        v[:,2]+=np.sin(x*.086+.2)*G(22,-17,29,62)*.54
        v[:,1]+=.55*np.sin(.082*x+.4)*G(28,15,23,33)
        v[:,0]+=.8*G(0,-32,10,22)
    # Character-specific plane changes affect the soft tissue over the jaw and orbit.
    g=np.sin(d['seed']*1.47)
    v[:,0]+=s*((4.5*g-4.1*woman+2.9*fat)*G(42,-83,23,24)+5.7*(d['lip']-1)*G(13,-43,9,8))
    v[:,1]+=(2.3*g-1.*woman)*G(0,-46,18,17)
    v[:,2]-=woman*(3.6*G(1,-99,28,17)+1.3*G(12,-31,10,17))
    v[:,1]+=woman*(4.6*G(0,-102,31,19)+1.25*G(34,18,24,12))
    v[:,2]+=(1.55*woman+.83*fat)*G(8,-68,19,10)+1.55*fat*G(32,-49,24,32)
    # Alter brow pitch, alar width, mouth span and jaw profile independently.
    tilt=float(d['tilt']);wing=float(d['wing']);span=float(d['mouth'])
    v[:,1]+=(a-30.)*tilt*G(30,8,23,23)
    v[:,0]+=s*wing*G(13,-38,8,12)+s*span*G(21,-69,13,13)
    v[:,2]+=(2.1*tilt+wing*.45)*G(13,-41,6,7)
    v[:,2]-=(.72+max(age,0)*1.32)*G(11,-46,7,2.7)
    v[:,1]+=float(d['height'])*(y+9.)*G(20,-41,65,81)
    v[:,2]-=age*1.25*G(35,-12,10,2.7)
    v[:,2]-=max(age,0)*1.35*G(24,-66,5,15)
    # Expressions are defined on rest landmarks. The same deltas move the hair anchors.
    brow=(7.7*shock+4.3*fear-2*pray+1.7*speak+1.25*joy)*G(32,20,26,12)
    brow+=(6.5*sad+4.2*fear)*G(16,18,12,13)-(2.6*sad+3*fear)*G(43,17,13,10)
    v[:,1]+=brow
    v[:,0]-=s*G(17,17,16,12)*(2.6*sad+2.62*fear+2.4*pray)
    v[:,2]+=1.3*brow/5.
    v[:,1]+=G(37,-28,17,15)*(6.6*joy+2*squint+2*fear)
    v[:,2]+=G(34,-32,19,19)*(3.8*joy+2*squint)
    part=13*shock+6*fear+11*talk*speak+3.1*joy
    corner=G(24,-69,12,11)
    v[:,1]+=(7.8*joy-4.35*sad-1.8*fear+1.6*speak)*corner
    v[:,0]+=s*((6*joy+3.3*fear-2.8*shock)*G(20,-70,15,13)-speak*3.2*(1-talk)*G(15,-70,18,10))
    v[:,2]-=corner*(5.*joy+1.4*fear)
    aperture=part*(.34*G(0,-82,34,26)+.73*G(0,-70,22,17))*ease(25,16,a)
    v[:,1]-=aperture*base.lower+part*.42*G(0,-102,38,22)
    v[:,2]-=part*.165*base.lower*G(0,-89,27,27)
    v[:,1]+=G(0,-66,19,8)*(3.05*joy+2.35*shock+2.3*fear+1.55*speak)*(1-base.lower)
    v[:,2]+=G(0,-71,18,15)*(shock+2*speak*(1-talk))
    v[:,0]+=speak*G(10,-70,18,11)*1.2
    # Lower teeth and tongue share a hinge, upper teeth stay put.
    ids=np.arange(32520,34893)
    h=part/92.
    ang=np.array([[1.,0.,0.],[0.,np.cos(h),np.sin(h)],[0.,-np.sin(h),np.cos(h)]])
    pivot=[0.,-28.,-65.]
    v[ids]=(v[ids]-pivot)@ang+pivot
    # Register the eyelids to the globe rather than floating textures.
    centres=[]
    for side in (-1,1):
        near=(np.abs(x-.2-side*31)<17)&(np.abs(y)<13)&(z>1)&(np.arange(len(x))<31750)
        delta=np.average(v[near]-xyz[near],axis=0,weights=np.exp(-((a[near]-31)/10)**2-(y[near]/6)**2))
        centre=base.centres[int(side>0)]+delta+[0,-.5,.15]
        centres.append(centre)
        u=a-31.
        lid=ease(17.,10.,abs(u))*ease(16.,5.,abs(y))*ease(-3.,8.,z)*(x*side>0)
        top=ease(-1.9,.1,y)
        lift=(.10+2.5*shock+1.75*fear+look[int(side>0)]*.080-.7*sad-2.4*squint-1.4*joy)*top
        lift+=(.32+min(0.,look[int(side>0)])*.05-.82*shock+.65*fear+2.9*squint+1.9*joy)*(1.-top)
        v[:,1]+=lid*lift*(1-blink)
        v[:,1]+=lid*blink*(2.28-9.16*top)
        v[:,2]+=.79*lid*np.exp(-((y-4.66)/1.45)**2)-.67*lid*np.exp(-((y-7.12)/1.18)**2)
        # Conform the front of both lid rims to the cornea.
        gap=v-centre
        h2=(gap[:,:2]**2).sum(1)
        radius=15.70+.75*blink
        mask=(np.abs(u)<16)&(abs(y)<12)&(z>5.8)&(x*side>0)&(h2<radius**2)
        v[mask,2]=np.maximum(v[mask,2],centre[2]+np.sqrt(radius**2-h2[mask]))
    w=ease(-150,-106,y)
    v=xyz+(v-xyz)*w[:,None]
    return v,np.asarray(centres)
