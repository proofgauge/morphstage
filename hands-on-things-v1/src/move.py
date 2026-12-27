from timeline import *
import copy
def stance(m,side):
    t=m.u
    shift=m.shift.copy()
    foot,up=m.steps.get(side,(0*t,0*t))
    if m.key in ['shut','welcome','open','pause-exit']:
        start=-.039 if m.key=='shut' else 0
        shift=start+(.039 if start else -.039)*ramp(abs(foot),0,.577)
        if start:foot=foot+.577
        if m.key=='pause-exit':
            q=ramp(t,*((.71,.853) if side==-1 else (.859,.997)))
            foot=foot+q*(.668 if side==-1 else .552)
            shift+=q*.039;up+=np.sin(pi*q)*.069
    elif m.key=='car':
        q=ramp(t,*((.015,.129) if side==-1 else (.126,.242)))
        shift=.177*(1-q);up+=.119*np.sin(q*pi)
        foot=foot-.242*(1-q)
    if m.key=='wake':foot=foot+.618
    if m.key in ['kneel','bow']:
        # Feet move to the kneeling rest position one at a time.
        q=ramp(t,.451 if side==-1 else .626,.625 if side==-1 else .796) if m.key=='kneel' else 1+t*0
        up+=.086*np.sin(q*pi)
        foot=foot-.365*q
    sole=rollcurve(side).at(0)[1]
    y=sole+up
    if m.key=='wake':y+=m.seat
    goal=xyz(side*.119+shift,y,foot-.066)
    fixed=up<.000001
    # Exact lock from the first instant of support until the next lift.
    for i in np.flatnonzero(fixed[1:] & fixed[:-1])+1:goal[i]=goal[i-1]
    return goal,fixed

class Motion:
    def __init__(self,m,partner=False):
        t=m.u;n=m.n
        self.m=m
        self.p=p=np.zeros((n,64,3))
        self.r=r=np.broadcast_to(I,(n,64,3,3)).copy()
        self.support={};self.errors={};self.grasps=[];self.partner=None
        self.counter=partner
        sit,knee=m.sit,m.knee
        h=m.lean*(.58+.42*np.sin(t*pi))
        bend=m.bend+h
        lo=m.travel
        y=.883-.004*np.cos(t*7)
        y=y*(1-sit)+(m.seat+.091)*sit
        z=lo-.309*sit
        y=y*(1-knee)+.519*knee
        if m.key=='bow':
            y-=.008*m.fold
            z-=.162*m.fold
            bend= m.bend+h*(1-m.fold)
        if m.key=='wake':
            y=m.seat+.112+0*t;z=-.112+0*t
        p[:,0]=xyz(m.shift,y,z)
        r[:,0]=pitch(bend*.139)
        # Lower pelvis only when necessary to preserve support and femur length.
        anchors={}
        for s,k,j in SIDES:
            goal,lock=stance(m,s)
            self.support[k+2]=lock
            hip=apply(r[:,0],B[k]-B[0])
            a,b=np.linalg.norm(np.diff(B[k:k+3],axis=0),axis=1)
            q=goal-p[:,0]-hip
            cap=goal[:,1]-hip[:,1]+np.sqrt(np.maximum(1e-6,(a+b-.002)**2-q[:,0]**2-q[:,2]**2))
            y=p[:,0,1]
            p[:,0,1]=.5*(y+cap-np.hypot(y-cap,.019))
            anchors[k]=(goal,hip)
        for s,k,j in SIDES:
            goal,hip=anchors[k]
            p[:,k]=p[:,0]+hip
            pole=unitv(np.cross(goal-p[:,k],X))
            if m.key=='wake':pole=unitv(np.cross(goal-p[:,k],X))
            self.errors[k]=ik(p,r,k,goal,pole,I)
            p[:,k+3]=p[:,k+2]+B[k+3]-B[k+2]
        r[:,1]=pitch(.82*bend);r[:,2]=pitch(1.07*bend)
        r[:,3]=yaw(.162*m.pan)@pitch(bend)
        r[:,4]=yaw(.5*m.pan)@pitch(.753*bend+.248*m.look)
        r[:,5]=yaw(m.pan)@pitch(.498*bend+m.look)
        if m.key=='wake':r[:,5]=pitch(bend+.214)
        if m.key=='bow':
            r[:,1]=r[:,2]=r[:,3]=r[:,4]=pitch(bend)
            r[:,5]=pitch(bend-.296*m.fold)
        r[:,6:8]=r[:,5,None]
        for j in range(1,8):
            a=parent[j]
            p[:,j]=p[:,a]+apply(r[:,a],B[j]-B[a])
        for s,k,j in SIDES:self.arm(s,j)
        if m.extra and not partner:
            q=copy.deepcopy(m);q.extra=None;q.hands={}
            bp=m.objects['book'][0]*[-1,1,-1]+Z*.959
            q.add('shared',bp)
            q.hold(-1,'shared','edge',[-.129,-.034,0],(.0,.58) if m.key=='take' else (.42,1.))
            self.partner=Motion(q,True)
            a=self.partner
            a.p[:]=apply(ry(pi),a.p)+Z*.959
            a.r[:]=ry(pi)@a.r
    def arm(self,s,j):
        m=self.m;t=m.u;p=self.p;r=self.r
        a=j+1;h=j+3
        p[:,j]=p[:,3]+apply(r[:,3],B[j]-B[3])
        signed=.099*np.sin(t*pi*6)*s if len(m.steps) else 0*t
        idle=p[:,j]+apply(r[:,3],xyz(.271*s,-.465+signed*.21,.093+signed))
        target=idle
        W=pitch(1.249-signed*1.65)
        amount=t*0
        style='relaxed';kind='rod'
        hand=m.hands.get(s)
        if m.key in ('open','shut','welcome','pause-exit') and s==-1:
            target=p[:,j]+xyz(-.154,-.513,.031+signed*.29)
        if m.key=='sort' and s==-1:
            kind='staff'
            mask=0*t
            for i,pp in enumerate(m.coins):
                u=.308*i
                a0=ramp(t,u,u+.056)*(1-ramp(t,u+.231,u+.295))
                mask+=a0
                fix=pp+grip(s,kind)[0]
                if i==0:target=fix
                else:target=mix(target,fix,ramp(t,u-.077,u+.056))
                self.grasps.append((s,'coin'+str(i),kind,pp,m.mat(I),(t>=.056+u)&(t<=.231+u)))
            target[:,1]+=.088*sum(np.sin(np.pi*ramp(t,x,x+.128)) for x in [.231,.539])
            W=m.mat(I);amount=.63+.37*mask
        elif hand:
            style=hand.pose;kind=hand.k
            if hand.name:
                b,c=hand.a,hand.b
                def fade(d):
                    return (ramp(t,b-d,b) if b>0 else 1)*(1-ramp(t,c,c+d) if c<1 else 1)+0*t
                w=grip(s,kind)[0]
                target=hand.center+apply(hand.orient,w)
                blend=fade(.29)
                target=mix(idle,target,blend)
                if m.key=='welcome':
                    ext=ramp(t,.719,.987)
                    target=mix(hand.center+apply(hand.orient,w),xyz(.518,1.298,1.062),ext)
                    target[:,2]+=.096*np.sin(pi*ext)
                    style='flat'
                amount=fade(.231)
                W=hand.orient@pitch((1-blend)*1.086)
                if m.key=='welcome':
                    W=yaw(1.257*ext)@pitch(-.075*ext)@roll(1.36*ext)
                self.grasps.append((s,hand.name,kind,hand.center,hand.orient,(t>=b)&(t<=c)))
            else:
                target=hand.center;W=hand.orient
                amount=t*0
        elif m.key in ['close','underline','sort','mend','choose','ignite','phone']:
            target=xyz(s*.264,m.desk+.102,.225)
            W=pitch(t*0+.139)@roll(-s*1.387+0*t);style='flat'
        elif m.key in ['bow','kneel']:
            q=m.fold if m.key=='bow' else m.knee
            target=mix(idle,xyz(s*.237,.047+.274*(m.key=='kneel'),.519+m.travel),q)
            W=pitch((1-q)*.996)@roll(-s*q*pi*.5)
            style='flat'
        # Protract the shoulder on the original clavicle arc, then solve the elbow.
        axis=apply(r[:,3],B[a]-B[j])
        d=target-p[:,j]
        diff=np.linalg.norm(d-axis,axis=1)
        follow=ramp(diff,.348,.586)*.94
        direction=unitv(mix(unitv(axis),unitv(d),follow))
        r[:,j]=alignv(axis,direction)@r[:,3]
        p[:,a]=p[:,j]+apply(r[:,j],B[a]-B[j])
        pole=V([s*1.12,-.67,-.34])
        if m.key in ('open','shut','welcome','pause-exit') and s==-1:pole=V([-.12,-.68,-.7])
        if m.key=='phone' and s==-1:pole=V([-1.16,-1.28,.32])
        if m.key=='wake':pole=V([s*.9,-.36,.45])
        self.errors[h]=ik(p,r,a,target,pole,r[:,3])
        fingers(p,r,s,W,kind,amount,style)
