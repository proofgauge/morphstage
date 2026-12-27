"""Local sculpt in the undeformed material frame. Units are millimetres."""
import numpy as np
from anatomy import ease

def factors(d):
    # Deterministic variation around the supplied v7-relative sculpt.
    t=np.sin(d["seed"]*np.array([.419,.73,.157,.053,.922,.351]))
    return 1.+np.array([.067,.07,.095,.085,.08,.05])*t

def soften(base,d,v):
    # Preserve the fitted zygoma, mandibular angle, ear root and eye aperture.
    x,y,z=base.p.T
    x=x-.25
    a=abs(x)
    s=np.sign(x)
    age=ease(28.,76.,d['age'])
    full=d['build']
    front=ease(-33.,12.,z)
    def patch(ax,ay,rx,ry):
        return np.exp(-((a-ax)/rx)**2-((y-ay)/ry)**2)
    dx,dy,dz=v.T
    brow_k,nose_k,tip_k,lip_k,advance_k,arch_k=factors(d)
    # Carry through each underlying facial depth, including the sockets.
    dz+=.31*d.get('face_depth',0.)*ease(-51.,-2.,z)*ease(-115.,-97.,y)*ease(97.,58.,y)
    dy+=.292*d.get('rim_height',0.)*ease(-51.,-14.,z)*ease(-39.,-6.,y)*ease(66.,20.,y)*ease(9.,16.,a)
    # The upper frontal plane turns more slowly into the vault. Ease the
    # supraorbital arc back towards the forehead, away from the mobile lids.
    brow=ease(5.,15.,y)*ease(47.,24.,y)*ease(59.,39.,a)*front
    dz-=brow*1.5*brow_k
    dome=ease(15.,56.,y)*ease(105.,66.,y)*ease(-74.,-3.,z)*ease(71.,40.,a)
    dz+=dome*(7.85-.31*d['slant']+.23*d.get('face_depth',0.))
    # Nasal sidewalls, soft tip and alar groove. Keep the subnasale still.
    base_n=ease(-50.,-40.,y)*ease(13.,-9.,y)*ease(27.,18.,a)
    nose=base_n*ease(14.,27.,z)
    width=dx[19822]-dx[26478]
    dx-=s*nose*ease(0.,11.,a)*(1.015-.009*(width-38.))
    dx-=s*ease(0.,7.,a)*ease(15.5,9.,a)*patch(5.,-12.,8.,18.)*ease(6.,20.,z)*1.26*nose_k
    # Projection is measured from subnasale to pronasale in the local Z axis.
    projection=dz[26035]-dz[26037]
    tower=patch(0.,-34.,14.5,34.)*ease(-50.,-37.,y)*ease(11.,-8.,y)*ease(16.,33.,z)
    dz-=tower*.17*nose_k*projection
    dz-=nose*patch(16.,-38.,8.,12.)*1.58
    dy+=nose*patch(0.,-34.,13.,10.)*2.*tip_k
    # Fair the alar creases, keeping a soft change of plane around each nostril.
    area=ease(-50.,-45.,y)*ease(-26.,-35.,y)*ease(22.,15.,a)*ease(15.,27.,z)*ease(1.,7.,a)
    idx,nb=base.faces[:,[0,1,1,2,2,0,1,0,2,1,0,2]].reshape(-1,2).T
    take=area[idx]>.001
    i,j=idx[take],nb[take]
    ids=np.unique(i);weight=np.bincount(i)[ids,None]
    for _ in range(4):
        mean=np.stack([np.bincount(i,coord[j])[ids] for coord in v.T],1)/weight
        v[ids]+=area[ids,None]*.39*(mean-v[ids])
    # Round the caudal margin, raising the floor of the vestibule and
    # lowering the upper rim. Preserve the projecting apex and alar width.
    soft=patch(9.,-43.,6.,4.)*ease(2.,6.,a)*ease(16.,12.,a)*ease(24.,30.,z)
    dy+=soft*.52*(-1.-np.tanh((z-31.)/3.))
    dz+=soft*.82
    # High malar fat pad. Do not fill the lower cheek or move a canthus.
    upper=front*ease(57.,43.,a)*ease(14.,27.,a)*ease(-6.,-15.,y)
    dz+=upper*patch(33.,-24.-5.*age,18.,16.)*(4.28+1.45*full-.58*age)
    dz+=front*patch(18.,-31.,11.,14.)*ease(-7.,-19.,y)*1.26
    # Where a high orbital rim meets a projecting bridge, turn the inner
    # cheek forward to keep a single continuous plane below the eye.
    tall=ease(1.35,3.6,d.get('rim_height',0.))*ease(.4,3.1,d['tip_z'])
    dz+=tall*front*(2.43*patch(24.,-24.,13.,15.)*ease(-6.,-14.,y)
                    -1.70*patch(6.,-11.,9.,15.)*ease(18.,25.,z)
                    +1.35*patch(21.,50.,24.,27.)
                    +2.28*patch(18.5,-40.,6.2,13.)*ease(-54.,-44.,y)
                    +.98*patch(18.,-53.,7.,13.))
    dx-=s*tall*patch(13.,-29.,7.,15.)*ease(5.,12.,a)*ease(12.,24.,z)*.64
    dy+=tall*patch(26.,-66.,11.,9.)*ease(15.,21.,a)*ease(5.,14.,z)*.63
    dz+=tall*front*patch(12.,-71.,7.,6.)*.91
    # Roll into a smaller mental pad along the anterior mandible.
    taper=patch(32.,-91.,16.,18.)*ease(-67.,-85.,y)*ease(-115.,-101.,y)
    dx-=s*taper*ease(4.,20.,a)*ease(-28.,6.,z)*(3.40-.37*age)
    dz-=front*patch(0.,-105.,24.,9.)*.57
    # Move the whole oral vestibule with the corners, not just its skin.
    lower=ease(-51.,-63.,y)*ease(-102.,-81.,y)*ease(55.,27.,a)*ease(-31.,13.,z)
    dy-=lower*(2.92+.44*age)
    lip=ease(22.,13.,a)*ease(19.,31.,z)*ease(-52.,-62.,y)*ease(-89.,-78.,y)
    arch=patch(5.4,-64.,3.6,3.4)
    mid=.5*(dy[24018]+dy[24005])
    dy+=lip*(.13*lip_k*(dy-mid)+.57*arch*arch_k)
    profile=dz[24018]-dz[26037]
    advance=min(.905+.019*(profile-2.1)+.29*(advance_k-1.),4.58-profile)
    dz+=lip*advance
    # Blend the anterior laryngeal plane without narrowing the neck seam.
    dz-=ease(-38.,-9.,z)*patch(0.,-134.,12.,14.)*2.2
