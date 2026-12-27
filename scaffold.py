"""A neutral facial control cage in mm. Internal supports are artistic approximations.
Solve once in material space, then wrap all tissue layers, including orbital and oral
linings, on the fitted rest coordinates. No measurements depend on a camera.
"""
import numpy as np
from anatomy import ease,unit
from landmarks import points,sizes,stats,PAIR,angle

def targets(p,d):
    old=sizes(p);sex=d['sex'];f=sex=='F'
    def compress(k,c,s,r=1.,centre=None):
        return c+s*np.tanh((old[k]-(c if centre is None else centre))*r/s)
    # Keep the frame and masseter breadth correlated but not locked together.
    zy=compress('zy_zy',121.3 if f else 139.,11.1 if f else 11.35,.87 if f else .72,143. if f else 144.)
    jaw=(.754*zy+12.9+.37*(old['go_go']-91.) if f else .53*zy+40.+.44*(old['go_go']-115.))
    go=np.clip(jaw,.794*zy if f else .756*zy,.895*zy)
    go=min(117.6 if f else 128.,go)
    # A named cast can retain a previously approved front frame exactly
    # even while secondary character shapes use a wider distribution.
    keep=float(d.get('frame_hold') or 0.)
    if f:
        go+=np.clip((old['go_go']-92.)*.19+(old['zy_zy']-144.)*.09,-3.7,2.62)
        go=min(.906*zy,go)
    if keep:
        ref=compress('zy_zy',123. if f else 139.,10. if f else 13.4,.81,143. if f else 144.)
        base=.53*ref+(40.2 if f else 40)+(.22 if f else .48)*(old['go_go']-(92 if f else 115))
        saved=min(114. if f else 128.,np.clip(base,(.794 if f else .756)*ref,.895*ref))
        zy+=keep*(ref-zy)
        go+=keep*(saved-go)
    inner=compress('en_en',30.34 if f else 30.93,2.27 if f else 3.16,.49,33.1)
    orbit=.5*(old['en_ex_R']+old['en_ex_L'])
    length=(30.38 if f else 32.18)+(1.33 if f else 2.03)*np.tanh((orbit-28.5)*.29)
    width=2*np.sqrt(max(1.,length**2-4.35**2))+inner
    return dict(zy=zy,go=go,en=inner,ex=width,
        ch=compress('ch_ch',45. if f else 48.7,6.8 if f else 5.74,1.42 if f else .87),
        al=compress('al_al',38.4 if f else 35.6,5.55 if f else 4.2,1.19 if f else .69,32. if f else 35.6),
        upper=compress('tr_g',57.4 if f else 56.5,10.6,2.65 if f else 1.32,48. if f else 42.),
        mid=compress('g_sn',58.45 if f else 59.05,4.9 if f else 6.35,1.16,66.),
        low=compress('sn_gn',68. if f else 70.,5.12 if f else 11.2,1.07 if f else 2.28,61.8 if f else 66.8),
        gon=compress('ar_go_me_R',123.4 if f else 126.,2.75 if f else 10.72,.62 if f else 2.99,116. if f else 123.),
        pg=compress('pg_sn',-2.62 if f else -3.15,2.41 if f else 4.26,.64,0. if f else 2.),
        ls=compress('ls_sn',2.1 if f else 1.6,1.83 if f else 2.58,1.04 if f else 1.42,2.2 if f else 3.1),
        li=compress('li_sn',.42 if f else -.22,2.56 if f else 2.95,.84 if f else 1.04,2.45))

def plan(b,d,v):
    p=points(b,v,d);m=sizes(p);t=targets(p,d)
    f=d['sex']=='F'
    delta={k:np.zeros(3) for k in p}
    for k in ['zy','go','ch','al','en','ex']:
        dx=(t[k]-m[k+'_'+k])*.5
        for side,sign in zip('RL',(-1.,1.)):
            delta[k+side][0]=sign*dx
    dm=m['g_sn']-t['mid']
    sn=dm*.39;g=sn-dm
    chin=sn-(t['low']-m['sn_gn'])
    delta['g'][1]=g;delta['sn'][1]=sn
    delta['tr'][1]=g+t['upper']-m['tr_g']
    delta['gn'][1]=delta['me'][1]=chin
    # Share the profile change with the maxilla and lower dental arcade.
    nz=.31*(m['pg_sn']-t['pg'])+.26*(m['li_sn']-t['li'])
    delta['sn'][2]=nz
    for k in ['pg','ls','li']:delta[k][2]=nz+t[k]-m[k+'_sn']
    delta['pg'][1]=chin
    # Solve the hinge / ramus / mandibular body triangle in the sagittal plane.
    for side in 'RL':
        h=p['ar'+side];corner=p['go'+side].copy()
        me=p['me']+[0.,chin,delta['pg'][2]*.74]
        lo,hi=-103.,-57.
        for _ in range(15):
            corner[1]=(lo+hi)*.5
            if angle(h,corner,me)>t['gon']:hi=corner[1]
            else:lo=corner[1]
        delta['go'+side][1]=corner[1]-p['go'+side][1]
    return p,delta

def build(b,d,calibration):
    p,delta=plan(b,d,calibration)
    xyz=b.p
    x,y,z=xyz.T
    a=abs(x-.25);s=np.sign(x-.25)
    f=d['sex']=='F'
    def u(k,i=0):return delta[k+'L'][i]
    front=ease(-84.,-39.,z)
    medial=ease(-27.,11.,z)
    # The cranial base, zygoma, two rami, orbital rings, maxilla and
    # symphysis have separate motion fields, defined throughout the volume.
    shift=np.zeros_like(xyz);dx,dy,dz=shift.T
    cheek=ease(30.,68.,a)*front*ease(-71.,-30.,y)*ease(68.,-13.,y)
    # Taper across the cheek to the lateral canthus. Carry the pinna with
    # the temporal bone, but leave the occiput and neck seam alone.
    cheek+=ease(62.,75.,a)*ease(-128.,-84.,z)*(1.-front)*ease(-77.,-28.,y)*ease(46.,-12.,y)
    dx+=s*u('zy')*cheek
    orbit=ease(0.,14.,a)*ease(67.,47.,a)*ease(-17.,3.,z)*ease(31.,9.,abs(y))
    across=np.clip((a-16.7)/27.75,0.,1.)
    dx+=s*orbit*((1.-across)*u('en')+across*u('ex')-cheek*u('zy'))
    dx+=s*u('al')*ease(4.,17.,a)*ease(36.,19.,a)*ease(11.,22.,z)*ease(20.,6.,abs(y+39.))
    dx+=s*u('ch')*ease(0.,22.,a)*ease(45.,25.,a)*medial*ease(24.,8.,abs(y+69.))
    # Fill the mandibular body between the chin and the angle. A small
    # belly follows the masseter between its two new attachments.
    arc=ease(-42.,-80.,y)*ease(-110.,-87.,y)
    ramus=ease(20.,57.,a)*ease(-86.,-53.,z)*arc
    muscle=ease(39.,59.,a)*ease(-84.,-46.,z)*ease(-89.,-64.,y)*ease(-28.,-61.,y)
    dx+=s*(u('go')*ramus+muscle*(.21*u('go')+.94*d['bone']+.80*d['build']))
    if f:
        # Continue the lower border from the masseter to the mental tubercles.
        dx+=s*ease(7.,31.,a)*ease(59.,42.,a)*ease(-49.,-16.,z)*np.exp(-((y+92.)/17.)**2)*3.4
        # Bound the filled muscle by the span between its two attachments.
        # The ear remains independent of the masseter.
        t=targets(p,d)
        mix=ease(-28.,-85.,y)
        shell=.5*(t['zy']*(1.-mix)+t['go']*mix)+.46
        excess=np.maximum(0.,abs(calibration[:,0]+dx)-shell)
        dx-=s*excess*ease(-21.,-49.,y)*ease(-102.,-76.,y)*ease(-79.,-53.,z)*ease(78.,70.,a)
        dx+=s*1.93*ease(19.,39.,a)*ease(63.,51.,a)*ease(-56.,-17.,z)*np.exp(-((y+90.)/12.)**2)
    # Invert the known scale of the soft-tissue wrap, not an image-space contour.
    neck=ease(-52,-109,y)*ease(-10,-43,z)*(1.-ease(63,79,a))
    gain=(1+(d['wide']-1)*(.56+.44*ease(12,50,a)))*(1.+(d['neck']-1.)*neck)
    if f:
        young=1.-ease(30.,76.,d['age'])
        size=.159+.044*young+.049*d['build']+.1*(d['neck']-.83)
        gain*=1.-size*ease(-61,-101,y)*ease(-165,-135,y)*ease(8.,-42.,z)*ease(116.,54.,a)
    dx/=np.maximum(.48,gain)
    # Cranial vault and supraorbital support, nasal floor and symphysis.
    g=delta['g'][1];sn=delta['sn'][1];tr=delta['tr'][1];ch=delta['gn'][1]
    vertical=g+(tr-g)*ease(16.,d['hairline']+2.,y)
    vertical+=(sn-g)*ease(-8.,-48.,y)+(ch-sn)*ease(-56.,-105.,y)
    face=ease(-62.,5.,z)*ease(86.,53.,a)
    dy+=vertical*face*ease(109.,70.,y)
    dy+=ramus*(u('go',1)-vertical*face)
    # Advance/retract the maxilla, incisor supports and chin in profile.
    ap=np.interp(y,[-151.,-111.,-96.,-77.,-63.,-50.,-35.,-6.],
                 [0.,.90*delta['pg'][2],delta['pg'][2],delta['li'][2],delta['ls'][2],delta['sn'][2],delta['sn'][2],0.])
    dz+=ap*ease(47.,15.,a)*ease(-23.,10.,z)
    # Submental plane sweeps back to the hyoid while the cervical diameter stays fixed.
    if f:
        pad=ease(-103.,-116.,y)*ease(-139.,-121.,y)*ease(45.,10.,a)*ease(-41.,-17.,z)
        dy+=pad*ease(12.,-4.,z)*5.8
        dz-=pad*ease(9.,-19.,z)*2.1
    # Independent depth of the facial block and height of the orbital rim.
    # Keep the cranial base, costal neck transition and back of the head fixed.
    # Additional rows use these dimensions to retain variation after fitting.
    depth=float(d.get('face_depth',0.))
    level=float(d.get('rim_height',0.))
    slope=float(d.get('temple_set',0.))
    dz+=depth*ease(-68.,-2.,z)*ease(-134.,-110.,y)*ease(91.,62.,y)
    dy+=level*ease(-57.,-14.,z)*ease(-41.,-6.,y)*ease(66.,20.,y)
    dx+=s*slope*ease(34.,59.,a)*ease(84.,54.,y)*ease(-57.,-1.,y)*ease(-127.,-85.,z)
    dy+=float(d.get('ear_height',0.))*ease(59.,73.,a)*ease(-34.,-60.,z)*ease(-117.,-88.,z)*ease(-89.,-54.,y)*ease(38.,4.,y)
    # Keep the lower pinna on its temporal attachment. A jaw displacement
    # should not rotate the lobe into a triangular extension of the mandible.
    lobe=ease(64.,76.,a)*ease(-28.,-62.,y)*ease(-79.,-62.,y)*ease(-112.,-87.,z)*ease(-47.,-66.,z)
    dx+=lobe*(s*(.88*u('zy')-1.7)-dx)
    dy-=lobe*1.25
    # Avoid a hollow between the zygoma and the temporal fossa.
    dx+=s*.31*max(0.,-u('zy'))*ease(45.,66.,a)*ease(-20.,3.,y)*ease(54.,13.,y)*ease(-94.,-41.,z)
    return xyz+shift

def rest_cage(b,d,raw):
    key=tuple((k,str(v)) for k,v in sorted(d.items()) if k not in
              ('skin','iris','dark','beard_color','lid_follow','small','wrinkles','sun') and not k.startswith('_'))
    if not hasattr(b,'supports'):b.supports={}
    if key not in b.supports:
        if len(b.supports)>=10:b.supports.pop(next(iter(b.supports)))
        b.supports[key]=build(b,d,raw())
    return b.supports[key]
