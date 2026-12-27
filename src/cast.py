"""Selection, continuous contact scheduling, attention and metric hand-off."""
import csv,json
from pathlib import Path
from math import sin,cos,pi
from types import SimpleNamespace
import numpy as np
from . import bases as B

HERE=Path(__file__).resolve().parents[1]
MOODS=['listen','wait','walk','far']
ROLES=['attend','lean','read','bow','speak','watch','cradle','chat','cane','travel','child']
FIELDS='x y bearing height bulk age female hair beard variant skinR skinG skinB hairR hairG hairB beardR beardG beardB robeR robeG robeB mantleR mantleG mantleB bandR bandG bandB headWidth bridge chin eyeGap forehead seed action delay span phase seat pace clothWidth clothDrop sleeve belt hanger hue'.split()
KEYS='travel yaw tilt bow side breath hand open blink eyes footLX footLY footLZ footRX footRY footRZ arms sway lip engaged'.split()
def generate(n,mood,r):
    if mood=='listen':return json.loads((HERE/'seats.json').read_text())[:n]
    places=[]
    def place(x,y,rotation):
        places.append(dict(node='P%03d'%(len(places)+1),position=[float(x),float(y),0],
           forward=[float(sin(rotation)),float(cos(rotation)),0],chair_height=0))
    if mood=='walk':
        for i in range(n):
            row,col=divmod(i,5)
            place((col-2)*1.137+r.uniform(-.167,.167),(row-(n/5-1)/2)*1.79+r.uniform(-.228,.228)+.288*sin(3.49*col+1.01),0)
    else:
        w=np.sqrt(n*1.54)*(.972 if mood=='far' else .69)
        depth=.42 if mood=='far' else .67
        for _ in range(n):
            for tries in range(10000):
                x,y=r.uniform([-w,-w*depth],[w,w*depth])
                if all((x-p['position'][0])**2+(y-p['position'][1])**2>.914**2 for p in places):break
            else:raise ValueError('Too many anchors for the available area')
            place(x,y,pi+np.arctan2(x,(22 if mood=='far' else 9)+y)+r.uniform(-.39,.39))
    return places

def anchors(data,n,mood,r):
    count=n-(min(3,n//16) if mood=='wait' else 0)
    rows=generate(count,mood,r) if data is None else data
    if len(rows)<count:raise ValueError('Need more anchors')
    out=[]
    for i,a in enumerate(rows[:count]):
        x,y,z=a.get('seat_center_m',a.get('position',[0,0,0]))
        seat=a.get('chair_height',z if 'seat_center_m' in a else 0)
        if 'seat_center_m' not in a and abs(z)>1e-6:raise ValueError('Foot anchors must be on the z=0 floor')
        if mood=='listen' and not .36<=seat<=.55:raise ValueError('Use a seat height of 0.36 to 0.55 m')
        fw=np.array(a['forward'][:2],float)
        if not np.isfinite([x,y,z,seat,*fw]).all() or np.linalg.norm(fw)<.1:raise ValueError('Invalid anchor')
        out.append(dict(x=float(x),y=float(y),bearing=float(np.arctan2(*fw)),seat=float(seat),node=a.get('node',str(i))))
    return out
def shade(hexcode,mul=1):
    return (B.rgb(hexcode)**2*mul).clip(.002,1).tolist()
def assign(mood,n,seed,places,look):
    r=np.random.default_rng(seed)
    seats=anchors(places,n,mood,r)
    cloth=list(csv.DictReader((HERE/'wardrobe.csv').open()))
    patterns=['D8C39C','A59071','BBA080','774938','DCD4B2','72543E','AE754C','90734C','776957','D4BF98','89504A','85836E','725957']
    colors=['F2E6D0','E9DCC2','DACAA5','EDDFC1','C3B396','F3EBDC','CDC4AA','DBC7A3']
    roles=r.choice([0,1,2,3],len(seats),p=[.53,.17,.14,.16]) if mood=='listen' else r.choice([0,5,7,8],len(seats),p=[.45,.28,.158,.112])
    if mood=='listen':roles[min(len(seats)-1,5)]=4
    if mood=='walk':roles[:]=9
    if mood=='far':roles=r.choice([0,5,7],n)
    carriers=[]
    if len(seats)<n:
        choices=np.argsort([abs(p['y']+1.64)+abs(p['x'])*.072 for p in seats])
        for j in choices:
            if all(np.hypot(seats[j]['x']-seats[l]['x'],seats[j]['y']-seats[l]['y'])>1.85 for l in carriers):
                carriers.append(int(j));roles[j]=6
            if len(carriers)==n-len(seats):break
    if len(carriers)<n-len(seats):raise ValueError('Space the carrying adults further apart')
    actors=[];profiles=[]
    for i in range(n):
        child=i>=len(seats)
        anchor=seats[carriers[i-len(seats)] if child else i]
        action=10 if child else int(roles[i])
        sex=int(mood!='listen' and (r.random()<.378 or action==6))
        age=int(r.integers(1,4) if child else r.integers(26,48) if action==6 else r.integers(55,85) if action==8 else r.integers(41,85) if mood=='listen' else r.integers(16,78))
        old=float(np.clip((age-32)/48,0,1))
        near=[a for a in actors if (anchor['x']-a['x'])**2+(anchor['y']-a['y'])**2<1.33**2]
        for _ in range(90):
            hair=int(r.choice([0,1,4,7]) if sex else r.choice([0,1,2,3,4,5,6]))
            beard=int(0 if sex or age<18 else r.integers(1,5) if mood=='listen' else r.integers(0,5))
            index=int(r.integers(0,len(cloth)))
            model=cloth[index]
            variant=int(r.integers(0,8))
            if not any((a['hair'],a['beard'])==(hair,beard) and a['variant']==variant or
                a['variant']==variant or (mood!='listen' and a['wardrobe']==index+1) for a in near):break
        data=B.sample(r,i,bool(sex),age,hair,beard)
        size=float(r.uniform(.71,.85) if child else r.uniform(1.514,1.739) if sex else r.uniform(1.586,1.897))
        weight=float(.949+data['build']*.22+r.uniform(-.031,.082))
        gray=float(np.clip(old+r.uniform(-.31,.24),0,.93))
        h=B.mix(np.array(shade(data['dark'])),np.array(shade('C0B7A4')),gray*gray)
        b=B.mix(np.array(shade(data['beard_color'])),np.array(shade('E0D5C0')),min(1.,gray+.12)**2)
        robe=shade(model['robe_rgb'],r.uniform(.69,1.04))
        mantle=shade(patterns[int(r.integers(0,len(patterns)))],r.uniform(.72,1.02))
        band=shade(model['belt_rgb'])
        if mood=='listen':
            robe=shade('F6EAD4',r.uniform(.76,1.))
            mantle=shade(colors[variant],r.uniform(.83,1.0))
            band=shade('A17A45',r.uniform(.37,1.))
        frequency=float(r.uniform(.879,1.15))
        if mood=='walk':
            frequency=(.95+anchor['y']*.0094+r.uniform(-.013,.013))
        phase=float(i*2.39996+r.uniform(-.39,.39))
        gap=float(r.uniform(.578,1.61))
        delay=float(r.uniform(.06,2.045))
        a=dict(id=i,**anchor,role=ROLES[action],age=age,sex=sex,hair=hair,beard=beard,variant=variant,wardrobe=index+1,
               height=size,bulk=weight,phase=phase,frequency=frequency,delay=delay,
               head=data,cloth=model,body={'old':old,'breadth':weight,'height':size},
               starts=delay,span=gap,carrier=carriers[i-len(seats)] if child else None,look=look)
        p=[anchor['x'],anchor['y'],anchor['bearing'],size,weight,age,sex,hair,beard,variant,
           *shade(data['skin']),*h,*b,*robe,*mantle,*band,data['wide'],data['bridge'],data['chin'],
           data['spacing'],data['hairline'],float(r.uniform(.01,6.28)),action,delay,gap,phase,
           anchor['seat'],frequency,float(model['width']),float(model['drop']),float(model['sleeve']),
           float(model['belt_width']),int(model['outer']),float(r.uniform(-.07,.07))]
        assert len(p)==len(FIELDS)
        a['render']=dict(zip(FIELDS,p))
        actors.append(a);profiles.append(p)
    return actors,np.asarray(profiles,'f')

def profile(actors):
    # Sample at full resolution once. The larger mesh samples every row of the table.
    u,v=np.meshgrid(np.arange(64)*np.pi/32,np.linspace(0,1,17))
    s=np.array([a['render']['seed'] for a in actors])[:,None,None]
    u=np.broadcast_to(u,(len(actors),17,64))
    return (.52*B.folds(u,v,s)+.71*B.gathering(u,v,s)).astype('f')

def gait(a,clock):
    old=a['body']['old']
    w=SimpleNamespace(old=old,bulk=(a['bulk']-.98)*2)
    path=B.Walk(w,'walk',max(32.,clock[-1]*1.92+19),0,np.zeros(3),0,{j:(B.V([.105*j,0.,0.]),0.) for j in (-1,1)})
    # One short double-support rest every seven steps. Different walkers rest on different beats.
    stride=np.linalg.norm(path.centers[3]-path.centers[2])
    pace=a['frequency']*path.dt/stride
    sec=clock*pace+(a['id']%14)*path.dt*.542+3.1*path.dt
    cycle=7*path.dt+.53
    phase=sec%cycle
    approach=.052
    eta=phase.clip(0,7*path.dt)
    first=phase<approach;last=(phase>7*path.dt-approach)&(phase<7*path.dt)
    eta[first]=phase[first]**2*(2-phase[first]/approach)/approach
    d=7*path.dt-phase[last];eta[last]=7*path.dt-d**2*(2-d/approach)/approach
    times=(sec//cycle)*7*path.dt+eta+.19+2*path.dt
    frames=[]
    for t in times:
        p,_,feet,_,sway,swing,turn=path.sample(t)
        row=[p[2],swing,turn,sway,float(.0005<phase[len(frames)]<7*path.dt-.0005)]
        for side in [-1,1]:
            pt,angle,roll,lift=feet[side]
            row.extend([pt[0],pt[2]-p[2],lift])
        frames.append(row)
    data=np.array(frames);data[:,0]-=data[0,0]
    a['stride_m']=float(stride);a['speed_m_s']=float(a['frequency'])
    return data

def motion(actors,mood,frames,look):
    clock=np.arange(frames)/24
    K=np.zeros((frames,len(actors),len(KEYS)),'f')
    for i,a in enumerate(actors):
        q=K[:,i];phase=a['phase'];f=a['frequency']
        if mood=='walk':
            g=gait(a,np.arange(frames)/24)
            clock=g[:,0]/f
        start=a['delay'];goal=B.ease(start,start+a['span'],clock)
        role=a['role'];p=phase+clock*f*2.32
        offset=clock+phase
        duty=(clock*f*.276+phase*.346)%1
        t=B.ease(.17,.34,duty)*B.ease(.977,.758,duty)
        local=(look[0]-a['x'],look[2]-a['y'])
        aim=np.arctan2(*local)-a['bearing'];aim=(aim+np.pi)%(2*np.pi)-np.pi
        target=np.clip(aim,-.72,.72)
        y0=.47*sin(phase*1.37)
        q[:,1]=y0*(1-goal)+target*goal+.115*t*np.sin(p)
        q[:,2]=.051*np.sin(phase*3)+.039*t*np.cos(p*.74)
        eye=a['seat']+.937*a['height']/1.72 if mood=='listen' else a['height']-.111
        dip=np.clip(np.arctan2(eye-look[1],max(.02,np.hypot(*local))),-.24,.41)
        q[:,3]=(.085+.141*cos(phase))*(1-goal*.78)+.062*t*np.sin(p*1.34)+dip*goal
        q[:,4]=.013*sin(phase)+.014*np.cos(p)*t
        q[:,5]=.009*np.sin(p)*t
        q[:,6]=t*(.69+.31*np.sin(p))
        eyelift=B.ease(start-.14,start+.19,clock)
        q[:,9]=np.clip((target-q[:,1])*eyelift,-.29,.29)
        blink=np.exp(-((np.remainder(clock+phase+1.7,3.41/f)-1.45)/.058)**2)
        q[:,8]=np.clip(blink-B.follow_lid(np.degrees(-q[:,3])*.18,{})*.042,0,.999)
        if role in ('lean','chat'):
            q[:,1]+=.51*t*(1 if i%2 else -1);q[:,4]+=.044*t*(1 if i%2 else -1)
            q[:,2]+=.153*t*(1 if i%2 else -1)
        if role in ('read','bow','cradle'):
            q[:,3]+=(.478 if role=='read' else .308)*(.87-.79*goal+.49*t)
        if role in ('speak','chat'):
            q[:,7]=.5+.5*np.sin(12.8*clock+phase)
            q[:,18]=B.pose_values('speech',talk=.7)[5]*q[:,7]
        if role=='speak':q[:,6]=B.ease(.35,1.23,clock)*B.ease(3.82,3.09,clock)*(.927+.053*np.sin(6.2*clock))
        q[:,19]=np.maximum(t>.08,((clock>start)&(clock<start+a['span'])))
        q[:,10]=-.096;q[:,13]=.096
        q[:,11]=q[:,14]=.446 if mood=='listen' else 0
        if mood=='walk':
            q[:,0]=g[:,0];q[:,10:16]=g[:,5:11];q[:,16]=g[:,1];q[:,17]=g[:,3];q[:,19]=g[:,4]
            q[:,1]=q[:,1]*.47+g[:,2]
    for i,a in enumerate(actors):
        if a['carrier'] is not None:
            j=a['carrier']
            K[:,i,4]=K[:,j,4]
            K[:,i,5]=K[:,j,5]+actors[j]['height']*.533-1.
    return K
