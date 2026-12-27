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
    styles=('curl','straight','thin','bald','coil','wreath','under','shoulder')
    beards=('none','short','regular','long','salt')
    if row.get('hair','').isdigit():row['hair']=styles[int(row['hair'])]
    if row.get('beard','').isdigit():row['beard']=beards[int(row['beard'])]
    if row.get('sex') in ('0','1'):row['sex']=('M','F')[int(row['sex'])]
    if options.get('classic') and row.get('skin_classic'):row['skin']=row['skin_classic']
    if row.get('lid_follow'):row['lid_follow']=float(row['lid_follow'])
    row.update({k:v for k,v in options.items() if v is not None})
    for k in ('age','build','bone','wave','wide','bridge','chin','lip','spacing','tilt','wing','mouth','height','hairline','temple','roundness','link','cheekline','radix','hump','break_y','drop','tip_z','malar','gonion','slant','orbit','jut','neck','brow','skew','vault','occiput','ear','chin_pad','rest_lid'):row[k]=float(row[k])
    from swatches import measured
    row['skin']=measured(row['skin'])
    for k in ('skin','iris','dark'):row[k]=rgb(row[k])
    if row.get('beard_color'):row['beard_color']=rgb(row['beard_color'])
    for name in ('forehead_w','chin_w','ear_out','vault_w','nasion','ramus','face_depth','rim_height','temple_set','ear_height'):
        row[name]=float(row.get(name) or 0.)
    row['sun']=float(row.get('sun') or .66)
    if not 0<=row['sun']<=1:raise ValueError('sun must be between 0 and 1')
    row['wrinkles']=float(row.get('wrinkles',1.))
    if not (row['sex'] in ('M','F') and 0.<=row['wrinkles']<=2.):raise ValueError('sex / wrinkles')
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

def follow_lid(theta,d):
    if d.get('classic'):return theta*.074
    gain=float(d.get('lid_follow',.84))
    if not 0.<=gain<=1.:raise ValueError('lid_follow must be between zero and one')
    # Central fixation retains the approved rest aperture. Track vertical
    # limbus travel, rolling off before either lid compresses at the pole.
    factor=ease(.65,4.,abs(theta))
    arc=14.92*np.sin(np.deg2rad(theta))*(.91-.19*ease(-2.,9.,theta))
    return gain*((1.-factor)*theta*(.074/.84)+factor*np.clip(arc,-7.35,5.1))

def pose_values(mood,amount=1.,blink=0.,squint=0.,talk=.62):
    if mood not in EMOTIONS:raise ValueError(mood)
    if not all(0.<=a<=1. for a in (amount,blink,squint,talk)):raise ValueError('expression weights must lie in [0,1]')
    sad,shock,afraid,smile,pray,speak=[float(mood==h)*amount for h in EMOTIONS[1:]]
    blink=max(blink,min(1.,pray*2.65))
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
    if d.get('_uncaged'):
        v=xyz.copy()
    else:
        from scaffold import rest_cage
        def raw():
            options={k:t for k,t in d.items() if not k.startswith('_')}
            return shape(base,dict(options,_uncaged=True),pose_values('quiet'))[0]
        v=rest_cage(base,d,raw).copy()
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
    # Silhouette decisions are independent of the hair, skin and lighting.
    skull=ease(-88.,-39.,z)
    v[:,2]+=d['slant']*ease(12,69,y)*ease(83,42,a)*skull
    v[:,2]+=d['radix']*G(0,3.,10.8,14.2)
    v[:,2]+=d['hump']*G(0,d['break_y'],8.2,9.65)
    v[:,1]-=d['drop']*G(0,-37.,11.7,14.)
    v[:,2]+=d['tip_z']*G(0,-34.,12.3,13.)
    v[:,0]+=s*(.49*wing*G(10,-34,8,10)+.41*d['hump']*G(5,-9,4,13))
    # The malar arch is above the masseter. Move the gonial angle as a separate bone.
    arch=ease(28.,61.,a)*np.exp(-((y+21)/19.)**2)*skull
    angle=ease(21.,54.,a)*np.exp(-((y+75)/31.)**2)*skull
    v[:,0]+=s*((d['malar']-1.65)*arch+(d['gonion']-1.3*woman)*angle)
    v[:,1]+=d['gonion']*(-.85)*angle
    v[:,2]+=d['jut']*G(2,-99,29,14)
    v[:,2]+=.48*d['malar']*G(39,-32,21,16)
    v[:,2]-=d['orbit']*G(31,-.3,18,13)
    v[:,2]-=woman*(3.75*G(25,17,27,10)+1.1*G(0,11,11,11))
    v[:,2]+=woman*(1.6*G(31,-33,15,22)+.88*G(5,-75,13,6))
    v[:,0]-=s*woman*(4.15*G(29,-97,21,23)+1.5*G(22,-65,24,32))
    v[:,1]+=woman*(4.1*G(0,-100,32,18)+.85*G(32,17,23,10))
    # Narrow the neck gradually. The original seam is preserved below the transition.
    nw=ease(-52,-109,y)*ease(-10,-43,z)*(1.-ease(63,79,a))
    v[:,0]*=1.+(d['neck']-1.)*nw
    v[:,2]+=(z+76.)*(d['neck']-1.)*nw*.61
    # Small resting differences. Expressions use shared bilateral muscle weights.
    asym=d['skew']
    v[:,0]+=asym*(1.64*G(0,-29,16,20)-.98*G(0,-93,33,21))
    v[:,1]+=asym*s*(1.3*G(37,16,20,17)+.52*G(19,-69,14,10))
    v[:,2]+=asym*s*(1.1*G(39,-23,22,24)-.57*G(32,-63,18,12))
    # Vault, nuchal contour, pinna proportions and chin pad.
    v[:,1]+=float(d['vault'])*ease(35.,102.,y)
    v[:,2]-=float(d['occiput'])*ease(-91.,-168.,z)*ease(-100.,-31.,y)
    pinna=ease(65.,76.,a)*ease(-37.,-54.,z)*ease(-119.,-89.,z)*ease(26.,4.,y)*ease(-76.,-48.,y)
    v[:,1]+=(y+21.)*pinna*(d['ear']-1.)
    v[:,0]+=s*pinna*15.*(d['ear']-1.)
    v[:,2]+=(z+73.)*pinna*(d['ear']-1.)
    pad=d['chin_pad']
    v[:,0]+=pad*2.1*s*G(23.,-102.,19.,18.)
    v[:,2]+=pad*.94*G(0,-104.,16.,11.)
    v[:,2]+=1.12*G(12.,-39.,5.,5.)-1.42*G(7.,-44.,3.2,3.5)
    v[:,1]+=1.36*G(12.,-42.,4.,5.)-1.21*G(0.,-43.,3.1,5.)
    if woman:
        # Rebalance the gonial angle, lower cheek and lip profile without scaling the eyes.
        elder=ease(30.,76.,d['age'])
        youth=1.-elder
        v[:,0]-=s*(1.07*angle+1.21*G(26,-96,21,18)+1.24*G(39,-61,19,26))
        v[:,0]+=s*(2.35*G(47,-40,19,23)+1.44*G(29,-65,14,15))
        v[:,1]+=1.35*G(5,-101,41,15)+1.2*G(37,17,18,10)
        v[:,2]-=(1.25+.65*youth)*G(34,16,24,9)
        v[:,2]+=1.63*G(31,-3,22,12)+1.47*G(30,-31,20,19)
        v[:,2]-=(.9+3.*b)*G(45,-23,15,12)
        v[:,1]-=elder*(3.1*G(38,-51,21,26)+2.3*G(41,-77,16,11))
        v[:,2]+=elder*(1.32*G(36,-69,12,18)-1.38*G(39,-38,18,16))
        v[:,0]+=s*elder*1.56*G(35,-76,15,15)
        v[:,2]+=1.05*G(7,-20,11,17)-1.11*G(2,-40,12,10)
        v[:,0]-=s*1.42*G(16,-41,9,11)
        v[:,2]+=np.interp(y,[-120,-102,-93,-81,-72,-63,-50,-38,-21],
                [0.,3.85,3.45,-.17,-4.87,-4.36,-2.1,.31,0.])*ease(42.,7.,a)*ease(-14.,11.,z)
        v[:,1]+=1.55*G(6,-68,30,21)+.87*G(24,-68,9,8)
        v[:,0]+=s*2.07*G(22,-69,15,10)
        v[:,2]+=2.2*G(26,-65,13,13)-.74*G(0,-69,9,11)
        v[:,2]-=1.46*G(0,-36,9,10)+1.8*G(3,-22,11,23)*elder
        v[:,2]+=1.6*G(37,-52,17,26)-.94*G(38,-28,27,19)
        v[:,0]+=s*.95*G(44,-60,19,18)
        v[:,1]+=1.58*G(29,-67,13,12)-.98*G(1,-67,15,10)
        v[:,1]+=1.2*G(6,-101,24,11)
        v[:,2]-=1.93*G(4,-94,18,20)+.86*G(0,-30,14,21)
        v[:,2]+=1.09*G(13,-64,22,15)-.88*G(32,-30,16,15)
        v[:,2]+=1.1*G(33,-10,15,10)
        # Smooth only the transitions into the chin and upper cheek.
        zone=np.minimum(1.,G(10,-92,34,16)*ease(-80,-86,y)+.62*G(42,-50,20,23))
        j=base.ix
        ia=base.faces.ravel();ib=np.roll(base.faces,-1,1).ravel()
        cnt=np.bincount(ia,minlength=len(v))[j,None]
        for _ in range(4):
            avg=np.stack([np.bincount(ia,weights=c[ib],minlength=len(v))[j] for c in v.T],axis=1)/cnt
            v[j]+=.57*zone[j,None]*(avg-v[j])
    # Optional independent sculpt controls in mm, default zero on the established roles.
    v[:,0]+=s*(d.get('forehead_w',0.)*ease(16,48,a)*np.exp(-((y-46.)/34.)**2)*skull
             +d.get('chin_w',0.)*G(22,-95,21,17)
             +d.get('ear_out',0.)*pinna+d.get('vault_w',0.)*ease(32,74,a)*ease(6,46,y)
             +.38*d.get('ramus',0.)*angle)
    v[:,1]+=d.get('ramus',0.)*angle+d.get('nasion',0.)*G(0.,-8,11,19)
    if not woman:
        # Limit the *combined* lateral bulge of bone, masseter and lower cheek.
        # Work in 3D before posing. Never edit a projected silhouette per view.
        xx,yy,zz=v[base.ix].T
        for sign in (-1,1):
            mask=(sign*xx>18)&(zz>-41)
            high=mask&(yy<-41)&(yy>-54)
            low=mask&(yy<-69)&(yy>-86)
            extra=0.
            for theta in (.13,.35,.55):
                w=sign*xx*np.cos(theta)+zz*np.sin(theta)
                extra=max(extra,w[low].max()-w[high].max()+2.35)
            excess=min(extra,7.3)
            mask=(s==sign)*ease(20,46,a)*ease(-68,-16,z)*np.exp(-((y+79.)/23.5)**2)
            v[:,0]-=sign*mask*excess*1.31
            v[:,1]+=mask*excess*.43
            v[:,2]-=mask*excess*.24
    if not d.get('_uncaged'):
        from planes import fair
        fair(base,d,v)
        if woman:
            from relief import soften
            soften(base,d,v)
        # Preserve the order of the two halves of the vermilion after a
        # combination of narrow mouth, jaw taper and asymmetric lip volume.
        # Fit a smooth local material stretch before applying any expression.
        if not hasattr(base,'lip_join'):
            i,j=base.faces.ravel(),np.roll(base.faces,-1,axis=1).ravel()
            q=(a<8.)&(y<-58.)&(y>-82.)&(z>28.)
            use=q[i]&q[j]&(x[i]<.25)&(x[j]>.25)&(x[j]-x[i]>abs(y[j]-y[i]))&(x[j]-x[i]>.30)
            base.lip_join=i[use],j[use]
        i,j=base.lip_join
        width=((v[j,0]-v[i,0])/(x[j]-x[i])).min()
        if width<.05:
            restore=(x-.25)*ease(10.,3.5,a)*ease(-50.,-58.,y)*ease(-92.,-82.,y)*ease(16.,28.,z)
            v[:,0]+=restore*(.24-width)
    # Expressions are defined on rest landmarks. The same deltas move the hair anchors.
    pain=pray*d.get('_strain',0.)
    soft=joy*d.get('_soft',0.)
    if joy:neutral_mouth=v.copy()
    # The malar pad leads the corners, including on closed-mouth smiles.
    smile=(joy-soft*.26)*(1.+.57*(1.-joy))
    pad=(joy-.37*soft)*(1.+.64*(1.-joy))
    pad=max(pad,float(d.get('_cheek_lead',0.)))
    from acting import mix
    lower,wide,protrude,peel,tuck=d.get('_mouth',mix())*speak*talk
    brow=(6.75*shock+6.28*fear-.92*pray+1.48*speak+.78*smile)*G(33,19,29,12)
    brow+=(7.48*sad+2.96*fear+5.4*pain)*G(16,18,14,13)-(2.73*sad+1.8*pain)*G(43,17,14,11)
    brow+=(2.18+4.22*(1.-shock))*shock*G(44,19,21,12)
    brow-=fear*(2.99+1.08*(1-fear))*G(22,17,13,10)
    # Relax the outer brow and lift the medial part very slightly as the cheek rises.
    brow+=pad*(2.31*G(21,17,19,11)-1.47*G(49,15,12,11))
    v[:,1]+=brow
    v[:,0]-=s*G(17,17,16,12)*(2.87*sad+5.31*fear+.95*pray+3.24*pain)
    v[:,2]+=.226*brow
    # The fold is a shallow indentation with raised shoulders, not an albedo stripe.
    # It follows the brow and builds up with frontalis or lateral orbicularis action.
    furrow=(1.+.32*max(0.,age))*d.get('wrinkles',1.)
    drive=(shock+.73*fear+.45*sad+.19*speak+.085*smile)
    # Forehead detail is displaced once, on the refined surface in folds.
    for i in range(3):
        f=(y+1.8+i*2.8-(a-45)*(.25-i*.26))/1.4
        v[:,2]-=.196*furrow*(pad+.53*squint+.71*max(age,0))*np.exp(-f*f)*G(49,-4,8.,9.)
    # The ageing cheek loses high support. Nasolabial folds deepen as its mass descends.
    # A fuller high cheek in young men supports the orbital margin.
    # Fade it before the broader downward migration of the older cheek.
    young=(1.-woman)*ease(31.,20.,d['age'])
    v[:,1]+=young*(1.89*G(36,-33,21,18)+.69*G(30,-13,14,5))
    v[:,2]+=young*(2.45*G(36,-28,19,14)+1.41*G(27,-15,14,5)
                   -.84*G(32,-9,11,3)+1.27*G(46,6,10,9))
    v[:,0]+=s*young*1.86*G(46,-31,15,23)
    mature=ease(24.,74.,d['age'])
    v[:,1]-=mature*(2.1*G(39,-47,15,18)+1.14*G(29,-12,15,6))
    v[:,2]+=mature*(1.39*G(34,-55,10,14)-1.33*G(42,-31,17,15)-.78*G(21,-20,13,6))
    v[:,2]-=mature*.74*G(25,-55,16,22)*np.exp(-((a-16+.49*(y+40))/3.1)**2)
    v[:,2]+=mature*(1.11*G(35,-9,11,4)-.75*G(34,-15,15,3))
    for h in (-124.,-134.,-146.):
        groove=(y-h-.0029*a*a+.82*np.sin(.163*x+d['seed']))/2.03
        v[:,2]-=.73*mature*(np.exp(-groove**2)-.32*np.exp(-((abs(groove)-1.63)/.86)**2))*ease(-72,-25,z)*ease(52,29,a)
    v[:,2]-=(.67*fear+1.1*pain+.53*sad)*G(6,21,2.86,10)
    cheek=G(36,-29,23,19)
    v[:,1]+=cheek*(5.74*pad+2*squint+.23*fear-.81*sad+1.92*pain)
    v[:,2]+=G(35,-32,21,21)*(3.96*pad+2*squint-1.05*fear)
    v[:,1]+=G(32,-12.,16.,8.)*(1.31*pad+1.16*squint)
    v[:,2]+=G(35,-13.,18.,6.)*(1.79*pad+1.5*squint)
    v[:,1]+=pad*(1.67*G(43,-9,14,8)-.73*G(24,-7,9,8))
    v[:,2]+=pad*(1.75*G(41,-19,16,13)-.72*G(38,-10,12,2.8))
    fold=a-17.6+.43*(y+39)+.010*(y+48)**2
    v[:,2]+=pad*G(28,-53,21,21)*(3.14*np.exp(-((fold-7.)/8.5)**2)-.46*np.exp(-(fold/3.8)**2))
    part=5.28*shock+4.89*fear+lower+5.65*(joy-soft)+.81*pain
    corner=G(24,-69,16,15)
    arch=G(20,-70,19,16)*ease(1.,24.,a)
    v[:,1]+=(5.53*smile-5.35*sad-1.62*fear-2.64*pain+.14*wide)*corner+.89*smile*arch
    v[:,1]+=sad*(1.72*G(3,-74,14,7)-.9*G(30,-59,15,12))
    v[:,2]+=sad*(2.15*G(2,-75,15,6)+.97*G(14,-84,17,10))
    # A signed constant pull would push the two sides past the sagittal
    # plane on a rounded vowel. Carry speech continuously into the corners.
    widening=wide*ease(3.8,21.,a) if speak else wide
    v[:,0]+=s*((5.49*smile+(8.02+3.6*(1.-fear))*fear-2.5*shock+widening)*G(21,-69,17,15))
    v[:,2]-=corner*(1.86*smile+1.88*fear)
    opening=part*(.34*G(0,-82,34,26)+.73*G(0,-70,22,17))*ease(25,16,a)
    v[:,1]-=opening*base.lower+part*.42*G(0,-102,38,22)
    v[:,2]-=part*.165*base.lower*G(0,-89,27,27)
    v[:,1]+=G(0,-66,22,9)*(3.05*(joy-soft)+.76*shock+1.67*fear+peel)*(1-base.lower)
    v[:,1]+=(joy-soft)*G(14,-70,8.7,10)*ease(22,16,a)*(1.04-2.16*base.lower)
    v[:,2]+=G(0,-71,18,15)*(.8*shock+protrude)
    v[:,2]-=tuck*base.lower*G(4,-74,18,8)
    v[:,1]+=tuck*.35*base.lower*G(4,-74,18,8)
    v[:,1]+=G(25,-67,16,18)*.47*pray
    if joy:
        # Reduce the central notch, lift the lateral thirds and widen the cheek transition.
        v[:,1]+=smile*(.78*G(0,-71,9,11)+.82*G(16,-69,12,9))
        v[:,2]+=smile*(.88*G(34,-42,24,17)-.92*G(14,-67,13,13))
        # Average paired displacement vectors in opposite local coordinate frames.
        # Never mirror the neutral face or smooth through the lip opening.
        from bilateral import balance
        balance(base,neutral_mouth,v,smile)
        centre=ease(3.6,.54,a)*G(0,-70,6.,15.)
        v[:,0]-=(v[:,0]-neutral_mouth[:,0])*centre
        v[:,1]+=centre*(joy-soft)*(.37+.24*base.lower)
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
        if '_sockets' in d:
            from optics import proportions
            centre=d['_sockets'][int(side>0)]-[side*proportions(d)[0],0.,0.]
        centres.append(centre)
        u=a-31.
        lid=ease(17.,10.,abs(u))*ease(16.,5.,abs(y))*ease(-3.,8.,z)*(x*side>0)
        top=ease(-1.9,.1,y)
        lift=(.08-d["rest_lid"]+2.02*shock+4.05*fear+follow_lid(look[int(side>0)],d)-1.33*sad-1.84*squint+pad*(.74-.078*u)-.84*woman*ease(37.,74.,d["age"]))*top
        lift+=(.32+min(0.,look[int(side>0)])*.05*(1. if d.get('classic') else float(d.get('lid_follow',.84))/.84)-.56*shock-.61*fear+2.3*squint+pad*(.94+.031*u))*(1.-top)
        if not d.get('classic'):
            drive=float(d.get('lid_follow',.84))/.84
            vertical=look[int(side>0)]
            lift+=(1.-top)*drive*(.041*min(0.,vertical)+.051*max(0.,vertical))*ease(.65,5.,abs(vertical))
        if not d.get('_uncaged'):
            # Lift the mobile tarsal arch in repose, easing into the canthi.
            # Maintain the previously approved full blink and down-follow.
            mature=ease(39.,76.,d['age'])
            tone=2.39+.57*mature*woman-.35*woman-.32*(d['rest_lid']-.73)
            tone+=np.clip(2.2*d['tilt']-.21*(d['wide']-1.)*10.,-.3,.3)
            drive=max(0.,1.-.90*fear-.61*shock-.44*joy-.55*sad-.8*squint)
            # Fit the resting aperture to the limbus and leave the blink alone.
            tone+=-.69+1.16*(d["rest_lid"]-.56)+.24*mature*woman
            lift+=tone*ease(15.2,6.,abs(u))*top*drive
            lift-=(1.-top)*ease(14.7,5.8,abs(u))*drive*(.96-.24*mature*woman+.08*np.sin(.18*d["seed"]))
            if '_repose' in d:
                hi,lo=d['_repose'][int(side>0)]
                lift+=ease(14.,5.,abs(u))*(hi*top+lo*(1.-top))*drive
        # Preserve both canthi while the mobile upper margin rolls down.
        lateral=np.clip((u/11.)**2,0.,1.)
        v[:,1]+=lid*lift*(1-blink)*(1.-.52*lateral*top*ease(-2.,-18.,look[int(side>0)]))
        v[:,1]+=lid*blink*(2.47-9.90*top+3.48*lateral*top-.47*lateral*(1.-top))
        v[:,2]+=.79*lid*np.exp(-((y-4.66)/1.45)**2)-.67*lid*np.exp(-((y-7.12)/1.18)**2)
        # Conform the front of both lid rims to the cornea.
        gap=v-centre
        h2=(gap[:,:2]**2).sum(1)
        # Both lids run over the same globe. A smooth, slightly thicker closed
        # lid covers the cornea, with a shallow curved seam under its equator.
        radius=15.70+.94*blink
        cover=max(float(blink),.57*float(ease(-5.,-27.,look[int(side>0)])))
        if cover>0:
            lateral=ease(16.,9.,abs(u))*ease(15.,7.,abs(y))*ease(4.,11.,z)*(x*side>0.)
            v[:,2]+=cover*lateral*(.74*np.exp(-((y-6.2)/4.4)**2)-.26*np.exp(-((y-3.)/1.15)**2))
        mask=(np.abs(u)<16)&(abs(y)<12)&(z>5.8)&(x*side>0)&(h2<radius**2)
        v[mask,2]=np.maximum(v[mask,2],centre[2]+np.sqrt(radius**2-h2[mask]))
        if cover>0:
            zone=(h2<15.2**2)&(abs(u)<16)&(z>7.)&(x*side>0)&(abs(y)<13)
            hull=centre[2]+np.sqrt(16.52**2-h2[zone])
            arc=ease(14.8,9.3,np.sqrt(h2[zone]))*cover
            v[zone,2]+=arc*(hull+.22+.47*np.exp(-((y[zone]-6.7)/3.55)**2)+.32*top[zone]-v[zone,2])
            # The palpebral lining folds inward behind the eyelashes. Flattening
            # it on the same sphere as the outer skin creates two visible rims.
            lining=(z[zone]<16.1)&(np.arange(len(y))[zone]>=25300)
            v[zone,2]-=cover*lining*ease(15.8,12.,z[zone])*1.86
        if not d.get('_uncaged') and blink<1.:
            # Conjunctival return. Only the external margin rides over the
            # globe. Recess the internal wall behind its tangent continuously.
            lining=ease(15.1,11.3,z)*ease(-3.,3.,z)*(x*side>0.)*ease(14.,6.,abs(y))
            # GNM 4.0 has a reflected patch of lining vertices in each socket.
            ids=np.arange(len(z))
            inner=((ids>=25300)&(ids<25588))|((ids>=31424)&(ids<31712))
            taper=ease(4.1,1.4,abs(y+1.25))*ease(31.,23.,a)
            lining*=np.maximum(inner,taper)*ease(16.,10.,abs(u))*(1.-blink)**2
            lining=np.maximum(lining,(x*side>0.)*ease(1.,10.,z)*ease(17.2,20.8,a)*ease(27.,22.,a)*
                              ease(2.52,.38,abs(y+1.26))*ease(16.4,14.3,z)*(1.-blink)**2)
            interior=centre[2]+np.sqrt(np.maximum(0.,14.82**2-h2))-1.65
            v[:,2]-=lining*np.minimum(3.26,np.maximum(v[:,2]-interior,0.))
        if not d.get('_uncaged'):
            from optics import corners,proportions,reach
            v[:,0]+=corners(v-centre,side)*ease(-3.,4.,z)*(x*side>0.)
            move,span=proportions(d)
            window=ease(1.,13.,a)*ease(65.,47.,a)*ease(26.,10.,abs(y))*ease(-13.,4.,z)*(x*side>0.)
            v[:,0]+=window*(side*move+reach(v[:,0]-centre[0],span))
            centres[-1]=centre+[side*move,0.,0.]
    w=ease(-150,-106,y)
    v=xyz+(v-xyz)*w[:,None]
    if woman:
        # Sculpt the cervical section after the lower seam fade. Do not narrow the jaw with it.
        throat=ease(-61,-101,y)*ease(-165,-135,y)*ease(8.,-42.,z)*ease(116.,54.,a)
        size=(.159+.044*youth+.049*fat+.1*(d['neck']-.83))
        v[:,0]*=1.-size*throat
        v[:,2]-=(z+82.)*(.128+.075*youth)*throat
        v[:,2]-=(4.6-2.9*elder)*ease(-53,-5,z)*np.exp(-((y+118)/21.)**2)*ease(53,22,a)
    return v,np.asarray(centres)
