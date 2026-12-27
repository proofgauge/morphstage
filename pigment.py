"""Reflectance, roughness and relief from neutral GNM coordinates."""
import numpy as np
from anatomy import ease,linear

def regions(p,d):
    x,y,z=p.T;a=abs(x-.22)
    front=ease(-45,6,z)
    # The hairline winds back around the temple leaving the ear clear.
    r=np.arctan2(a,z+76.)
    # A low round arch and a straighter edge share a feathered temporal fringe.
    age=np.clip((d['age']-25.)/45.,0.,1.)
    q=d['seed']*.073
    curve=float(d['roundness'])
    arch=float(d['hairline'])+3.*age+np.sin(.117*x+.7*q)*1.24
    arch-=curve*22.*np.clip(r/.96,0.,1.)**1.88
    arch+=(float(d['temple'])+3.*age)*np.exp(-((r-.54)/.172)**2)
    arch+=1.24*np.sin(.241*x+q)+.59*np.sin(.571*x-z*.18)+1.2*np.sin(x*.029+q)
    arch-=ease(.59+.113*(1-curve),1.185,r)*(51.-15.*curve+age*4.)
    arch-=ease(1.48,2.46,r)*67.
    # Drop in front of the ear, leaving the ear itself bare.
    drop=np.exp(-((r-1.132)/.128)**2)
    arch-=drop*(28. if d['beard']!='none' else 12.)
    if d['sex']=='F':
        arch+=ease(.59,.93,r)*ease(1.47,1.28,r)*(2.*np.sin(y*.22+q)+2.7*np.sin(x*.59+z*.21))
    if d["hair"] in ("coil","wreath"):
        arch+=np.sin(7.1*r+np.sign(x)*.5+q)*3.7+np.sin(y*.34+x*.29+q)*1.87
        arch-=ease(1.08,1.41,r)*19.+ease(1.55,2.31,r)*6.
    parted=d['hair'] in ('under','wreath','coil')
    if parted:
        # A continuous rounded edge, with a short, soft part. Comb roots on
        # either side of it, with no isolated triangular point in the centre.
        curve=d['hairline']+1.4+1.1*age-8.4*(r/.69)**2
        curve+=.68*np.sin(.13*x+q)+.43*np.sin(.39*x+.115*z)+.24*np.cos(x*.67)
        curve+=1.8*np.exp(-((x-.85*np.sin(.04*z))/7.8)**2)
        arch+=(curve-arch)*ease(.93,.53,r)
        arch+=ease(.76,1.,r)*ease(1.44,1.16,r)*(5.3+1.7*np.sin(.36*z))
    fringe=y-arch
    scalp=.183*ease(-6.,2.,fringe)+.817*ease(-1.,9.,fringe)
    if parted:
        scalp=.075*ease(-11.,4.,fringe)+.925*ease(-.5,14.,fringe)
        part=np.exp(-((x-.62*np.sin(z*.039)) / 1.05)**2)*ease(38,63,y)*ease(-97,-60,z)
        scalp*=1.-.92*part
        side=ease(.76,.99,r)*ease(1.45,1.24,r)*ease(35.,8.,y)
        rear=ease(1.51,2.32,r)*ease(-16,-45,y)
        scalp*=1.-(.65 if d['hair']=='under' else .28)*side
        scalp*=1.-rear*(1.-(ease(-64,-21,y) if d['hair']=='under' else ease(-85,-54,y)))
    ear=ease(68,74,a)*ease(5,-12,y)*ease(-91,-59,z)*ease(-35,-50,z)
    scalp*=(1-ear)*ease(-87,-37,y)
    if d['hair']=='thin':scalp*=.84*ease(.42,1.51,r)*ease(105,61,y)+.052
    elif d['hair']=='bald':scalp*=0.
    sign=np.sign(x-.22)
    phase=d['seed']*.161
    path=np.clip((r-.208)/.965,0.,1.)
    line=-70.7+50.8*path**1.37+float(d["cheekline"])+2.6*np.sin(phase)+2.2*np.sin(.18*x+phase)
    line+=2.4*np.cos(6.*r+sign*phase)+.8*np.sin(.58*x+.21*y)
    fall=ease(-15,14,line-y)
    jaw=fall*ease(-135,-109,y)*ease(-71,-28,z)
    # Keep the vermilion and a small uneven gap below the lower lip free.
    gap=83.+3.7*np.sin(.24*a)+2.*np.cos(phase+sign)
    jaw*=1.-ease(30.,18.,a)*ease(-gap-4.,-gap+6.,y)
    jaw=np.maximum(jaw,ease(12.,4.,a)*ease(-80.,-90.,y)*ease(-114,-97,y)*front)
    bridge=ease(19.,26.,a)*ease(35.,27.,a)*ease(-86.,-67.,y)*ease(-47.,-65.,y)*front
    taper=np.clip(float(d["link"])+.217*np.sin(phase+sign*1.31),.04,.99)
    jaw=np.maximum(jaw,taper*bridge)
    jaw*=ease(1.53,1.19,r)
    side=ease(.87,1.12,r)*ease(1.431,1.222,r)*ease(-82,-45,y)*ease(18,-11,y)*ease(80,73,a)
    if d['hair']!='bald':jaw=np.maximum(jaw,.89*side)
    top=-47.8+.061*a-.021*a*a+1.05*np.sin(phase+.32*x)
    bot=-56.8-.005*a-.019*a*a+1.04*np.sin(phase+.36*x)
    lip=ease(2.1,-3.1,y-top)*ease(-2.3,2.2,y-bot)*ease(30,22,a)*ease(13,24,z)
    lip*=.4+.29*np.cos(phase)+(.6-.29*np.cos(phase))*ease(.41,7,a)
    lip=np.maximum(lip,bridge*taper*.63)
    if d['beard']=='none':jaw*=0;lip*=0
    return scalp,jaw,lip
def paint(p,d,study=False):
    x,y,z=p.T;a=np.abs(x-.22)
    red=ease(-44,12,z)
    def g(X,Y,W,H):return np.exp(-((a-X)/W)**2-((y-Y)/H)**2)*red
    skin=np.broadcast_to(d['skin'],p.shape).copy()
    age=np.clip((d['age']-24)/46,0,1)
    def tint(w,c):
        skin[:]+=w[:,None]*np.array(c)
    if not study:
        if d.get('classic'):
            tint(g(40,-27,27,19)+.74*g(4,-36,20,15)+1.1*ease(69,86,a)*ease(8,-14,y),(.0315,-.0155,-.009))
        else:
            # Base samples are from the forearm. Tint the face in rest coordinates.
            sun=d.get('sun',.66)
            cheek=g(40,-26,22,16)
            helix=ease(68,82,a)*ease(10,-7,y)*ease(-65,-44,y)
            bulb=g(4,-37,13,10)
            nose=g(4,-24,10,23)
            orbit=g(31,1,23,13)
            exposure=np.clip(.57+.22*g(8,37,46,31)+.37*cheek+.31*nose-.26*orbit
                             -.26*ease(-65,-119,y)+.18*ease(39,84,y),.16,1.)
            # A warm tan absorbs more short-wavelength light. Preserve each swatch's
            # lightness order and avoid compounding the redness of darker samples.
            skin*=1.-(sun*exposure[:,None])*[.232,.328,.385]
            tint(sun*(.62+exposure),(.005,-.002,-.009))
            blood=.60*(.80*cheek+.84*bulb+.23*g(19,-22,23,11))+.83*helix
            blood+=(1.-ease(26.,45.,d['age']))*(.32*cheek+.27*bulb+.25*helix)
            tint(blood*(.86+.14*np.sin(.046*x+d['seed'])),(.053,-.016,-.005))
            tint(g(35,-10,17,7)*(.55+.45*age),(-.045,-.041,-.022))
            tint(g(12,22,38,16),(.008,.005,-.006))
            tint(g(16,-45,7,8),(.013,-.007,-.009))
        tint(g(25,39,45,18),(.017,.015,-.009))
        tint(g(31,3,18,10)+g(28,-9,16,5)*.6+g(16,-3,4,8),(-.070,-.066,-.046))
        tint((g(17,-43,6,8)+g(6,-48,6,4))*(.24 if d['sex']=='F' else .75),(-.086,-.092,-.062))
        tint(ease(-5,8,z)*ease(22,15,a)*ease(-41,-45,y)*ease(-65,-60,y),(-.01,-.028,-.025))
        tint(g(51,-51,17,26)+g(14,-112,39,10),(-.024,-.017,-.014))
        tint(g(35,14.5,18,4)*(.42 if d['sex']=='F' else 1.),(-.085,-.062,-.047))
        tint(ease(-95,-128,y)*(.5+.5*red),(-.043,-.028,-.022))
        tint(g(32,-14,18,5)*age,(-.038,-.033,-.019))
    r=a/23
    seam=-70+1.35*np.sin(np.clip(r,0,1)*np.pi)
    dy=y-seam
    w=(8.1+2*np.exp(-((a-5)/4)**2))*(1-.76*r**2)
    mouth=ease(-1.1,1.4,w-abs(dy))*ease(24,19,a)*ease(16,29,z)
    tint(mouth,(.009,-.065,-.017))
    if d['sex']=='F':
        tint(mouth,(.032,-.009,-.003))
        tint(g(32,3,17,11),(.028,.018,.009))
    tint(mouth*(.34*ease(-1,3,dy)+np.exp(-(dy/1.48)**2)),(-.26,-.20,-.15))
    tint(g(10,-42,4,2.1),(-.12,-.10,-.06) if d['sex']!='F' else (-.036,-.031,-.02))
    scalp,beard,must=regions(p,d)
    coverage=scalp*(.24+.59*ease(.0,.92,scalp))
    # Feather painted root shadows over the same material-space transition.
    coverage*=.16+.84*ease(.14,1.,scalp)
    if d['hair']=='thin':coverage*=.41
    if not d.get('classic') and d['hair'] in ('curl','straight'):
        az=np.arctan2(a,z+76.)
        temple=ease(.42,.73,az)*ease(1.54,1.15,az)*ease(-19,2,y)
        coverage*=1.-.83*temple*ease(.96,.1,scalp)
    if d['hair'] in ('coil','wreath','under'):
        coverage*=ease(.16,.975,scalp)
        edge=np.arctan2(a,z+76.)
        coverage*=1.-.64*ease(1.36,2.4,edge)*ease(-14,-51,y)
        if d['hair']=='under':
            coverage*=.54+.11*ease(60,90,y)
            coverage*=1.-.18*np.exp(-((a-6.)/6.)**2)
        coverage*=1.-.62*np.exp(-((x-.7*np.sin(.04*z))/1.59)**2)*ease(41,56,y)*ease(-95,-67,z)
    chin=.51*beard+.38*must
    if d['beard']=='short':chin*=.75
    shade=np.maximum(coverage,chin)
    hair=d['dark']*.62
    skin=skin*(1-shade[:,None])+hair*shade[:,None]
    if d['beard']!='none':
        stubble=.14*ease(.015,.27,beard)*ease(.79,.22,beard)
        tint(stubble,(-.098,-.088,-.064))
    if d['beard']!='none':tint(g(47,-49,17,20),(-.026,-.018,-.009))
    # moist lip border, tear trough and shadow of upper lid
    tint(g(31,3.4,14,1.7),(-.065,-.055,-.043))
    tint(g(30,-5.5,11,1.4),(.001,-.008,-.004))
    inner=ease(23,10,z)*g(2,-69,28,9)+ease(-1,-18,z)*ease(-59,-37,z)*ease(30,12,a)*ease(-23,-57,y)*ease(-107,-85,y)
    tint(inner,(-.42,-.28,-.18))
    rough=.684-.21*g(1,-27,14,29)-.147*g(4,33,39,20)-.148*g(40,-22,17,11)+.049*chin-.156*mouth+.022*age
    if d["beard"]!='none':
        tint(ease(.01,.36,beard)*(1.-.71*beard),(-.048,-.043,-.033))
    return np.clip(skin,.018,.94),rough
