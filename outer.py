"""Single rectangular outer sheet, evaluated in the moving actor frame."""
from pathlib import Path
import math,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors
from actors import soft,ry
from wear import Form,grid as panels,surf
NU,NV=96,54
ROWS,COLS=NV+1,NU+1
FOLD=12
_,Q,UV=panels(ROWS,COLS,closed=False)
Q=Q.reshape(-1,4)
UV=UV.reshape(-1,4,2)
IDS=np.arange(ROWS*COLS).reshape(ROWS,COLS)
TWOPI=math.tau
def grid(chest):
    # Angular and height bins of the inner costume. Use the true animated
    # body and each garment layer when testing the final cloth.
    x,y,z=chest.T
    r=np.hypot(x,z)
    a=np.arctan2(x,z)
    cells=np.zeros((172,128))
    i=np.clip(np.round(y*100).astype(int),0,len(cells)-1)
    j=np.round(a*128/TWOPI).astype(int)%128
    np.maximum.at(cells,(i,j),r)
    for _ in range(4):
        cells=np.maximum(cells,np.maximum(np.roll(cells,1,axis=0),np.roll(cells,-1,axis=0))-.004)
        cells=np.maximum(cells,np.maximum(np.roll(cells,1,axis=1),np.roll(cells,-1,axis=1))-.005)
    for _ in range(3):
        cells=.32*cells+.17*(np.roll(cells,1,axis=0)+np.roll(cells,-1,axis=0)+
                            np.roll(cells,1,axis=1)+np.roll(cells,-1,axis=1))
    return cells


def lookup(field,y,a):
    x=(a*(128/TWOPI))%128
    z=np.clip(y*100,0,len(field)-1.01)
    i,j=z.astype(int),x.astype(int)
    v,u=z-i,x-j
    j%=128
    k=(j+1)%128
    return (1-v)*((1-u)*field[i,j]+u*field[i,k])+v*((1-u)*field[i+1,j]+u*field[i+1,k])


def diffuse(square,passes):
    for _ in range(passes):
        p=np.pad(square,((1,1),(1,1)),mode='edge')
        square=.38*square+.155*(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])
    return square


def covering(b,w,layers,centers,fields,width,drop):
    # Stations along the warp from the forward brow edge to the back.
    # Each station is a U over the crown, shoulder or lower back.
    u,v=np.meshgrid(np.linspace(-1.,1.,COLS),np.linspace(0.,1.,ROWS))
    a=np.abs(u)
    s=np.sign(u)
    steps=[0,.12,.24,.39,.57,.77,1.]
    cross=[0,.08,.16,.26,.36,.51,.70,.85,1.]
    xk=[[0,.072,.105,.115,.145,.215,.23,.218,.198],
        [0,.071,.11,.13,.172,.247,.294,.301,.305],
        [0,.073,.115,.146,.191,.283,.342,.357,.361],
        [0,.078,.136,.183,.237,.304,.368,.392,.401],
        [0,.064,.124,.192,.251,.319,.375,.403,.413],
        [0,.057,.109,.18,.247,.311,.368,.403,.428],
        [0,.045,.103,.168,.234,.292,.359,.391,.425]]
    yk=[[1.715,1.695,1.633,1.535,1.425,1.292,1.095,.915,.771],
        [1.724,1.7,1.637,1.534,1.429,1.286,1.094,.918,.766],
        [1.646,1.627,1.577,1.499,1.426,1.29,1.11,.91,.746],
        [1.466,1.464,1.444,1.416,1.373,1.259,1.105,.922,.738],
        [1.268,1.267,1.256,1.225,1.191,1.13,1.027,.896,.72],
        [1.02,1.018,1.01,.988,.963,.922,.849,.766,.665],
        [.739,.729,.725,.715,.697,.663,.627,.58,.523]]
    zk=[[.144,.154,.163,.165,.177,.211,.229,.264,.292],
        [.028,.03,.052,.073,.095,.143,.176,.198,.213],
        [-.065,-.062,-.044,-.012,.047,.090,.131,.143,.118],
        [-.123,-.119,-.104,-.084,-.033,.005,.046,.048,.011],
        [-.17,-.17,-.164,-.152,-.112,-.069,-.036,-.037,-.065],
        [-.216,-.214,-.204,-.19,-.162,-.127,-.088,-.08,-.106],
        [-.282,-.277,-.272,-.262,-.239,-.215,-.196,-.178,-.165]]
    def interp(table):
        tmp=np.array([np.interp(a[0],cross,r) for r in table])
        return np.stack([np.interp(v[:,0],steps,t) for t in tmp.T],axis=1)
    x=interp(xk)*s
    y=interp(yk)-(width-2.)*.42*a*a-(drop-1.10)*v
    z=interp(zk)
    crest=soft(.42,.20,v)*soft(.33,.03,a)
    y+=.021*crest
    z-=.032*crest*soft(.085,.24,v)
    # Release more length below both elbows and round the two corners.
    y-=.13*soft(.36,1.,a)*(1.-soft(.22,.72,v))
    y-=.067*soft(1.03,.57,y)
    y-=.160*soft(.62,1.,v)*soft(1.15,.68,a)
    y+=.040*soft(.84,1.,v)*soft(.85,1.,a)
    # Fan out the back corners to leave a monotone span between
    # adjacent warp threads after rounding the hem.
    x+=.022*s*soft(.75,1.,a)*soft(.42,.9,v)
    z+=.03*soft(.39,.88,a)
    for _ in range(3):
        for k in (x,y,z):
            k[:,1:-1]=.25*(k[:,:-2]+k[:,2:])+.5*k[:,1:-1]
            k[1:-1]=.25*(k[:-2]+k[2:])+.5*k[1:-1]
    # The veil shares the wrapped sheet's radial contact and gravity fall.
    result=[]
    for f,(c,field) in enumerate(zip(centers,fields)):
        uncompressed=y
        gather=max(0.,.050-c[1]-np.min(y))
        y=y+gather*soft(.79,.32,y)*soft(.12,.75,v)
        z=z+gather*(.55*soft(.65,0.,v)-.84*soft(.35,1.,v))*soft(1.25,.42,y)
        z-=gather*(.38+.199*np.cos(15*a)) *soft(1.08,.43,y)*soft(.38,.88,v)
        z+=gather*.147*np.cos(17*a-1.4*v)*soft(.44,.97,a)*soft(.68,.12,v)
        xyz=np.stack([x,y,z],-1)
        a0=np.arctan2(x,z-.018)
        rr=np.hypot(x,z-.018)
        loose=soft(1.57,1.01,y)
        ripple=.005*(1.-np.cos(13*a0+4.4*y))*loose
        for center in (-2.78,-1.92,-.84,.81,1.67,2.52):
            angle=a0-center+.57*(1.25-y)*np.sign(center)
            ripple+=.036*np.exp(-((angle/.127)**2))*loose
        push=np.maximum(.0,lookup(field,y,a0)+.022-rr)*soft(1.58,1.41,y)
        extra=np.maximum(push,1.12*diffuse(push,3))+ripple
        xyz[:,:,0]+=extra*np.sin(a0)
        xyz[:,:,2]+=extra*np.cos(a0)
        xyz[:,:,1]-=.012*loose
        result.append(xyz.reshape(-1,3)+c-[0,0,.018])
    return np.array(result)


def dimensions(m):
    # Least-squares flat rectangular fit, in material coordinates. If
    # every row has the same width, the LS minimizer is the mean measured
    # path length. Use true surface paths, not UV bounds or a 3D box.
    grid=m.reshape(len(m),ROWS,COLS,3).astype(float)
    return np.array([np.linalg.norm(np.diff(grid,axis=i),axis=-1).sum(axis=i).mean(1) for i in (2,1)]).T



def bridge(xyz,skin,weight):
    # Vertical collision envelope of both shoulders. Radial projections
    # alone cannot see the top of a shoulder when the head is well forward.
    grid=np.zeros((112,112))
    def index(a):return np.clip(56.+a*100.,0.,110.99)
    a,b=index(skin[:,0]),index(skin[:,2])
    np.maximum.at(grid,(a.round().astype(int),b.round().astype(int)),skin[:,1])
    for _ in range(7):
        for i in (0,1):grid=np.maximum(grid,np.maximum(np.roll(grid,1,i),np.roll(grid,-1,i))-.006)
    h=diffuse(grid,2)
    a,b=index(xyz[:,0]),index(xyz[:,2])
    i,j=a.astype(int),b.astype(int)
    u,v=a-i,b-j
    y=(1.-u)*((1.-v)*h[i,j]+v*h[i,j+1])+u*((1.-v)*h[i+1,j]+v*h[i+1,j+1])
    gap=np.maximum(0.,y+.018-xyz[:,1])*weight
    return np.maximum(gap,1.15*diffuse(gap.reshape(ROWS,COLS),5).ravel())

def veil(b,w,parts,scale,dims,d):
    from poses import neutral
    actor=actors.make_actor('turn')
    p,r=neutral(actor)
    ref=actor.skin(p,r)
    ref[:,1]-=ref[:,1].min()
    loc=w.labels==5
    home=ref[loc].mean(0)
    base=ref[loc]-home
    out=[]
    for f,v in enumerate(b/scale):
        c=v[w.labels==1].mean(0)-ref[w.labels==1].mean(0)
        chest=np.concatenate([v[w.labels!=5]]+[g[0][f]/scale for g in parts.values()])
        field=grid(chest-c)
        guide=covering(None,None,None,[c],[field],*(dims/scale))[0]
        center=v[loc].mean(0)
        u,_,vt=np.linalg.svd(base.T@(v[loc]-center))
        # Register the crown to the measured head axes and extents.
        rotation=u@vt
        size=np.std((v[loc]-center)@rotation.T,0)/np.std(base,0)
        x=guide-c
        xx,y,z=x.T
        y=y.copy()
        col,row=np.meshgrid(np.linspace(-1,1,COLS),np.linspace(0,1,ROWS))
        col,row=col.ravel(),row.ravel()
        offset=d.get('offset',0.)/scale
        pin=d.get('pin',0.)
        tuck=soft(1.38,1.505,y)*soft(1.614,1.505,y)
        free=soft(.90,.465,y)*soft(-.335,-.10,c[1])
        # Warp threads go straight down once they clear the wrists.
        free*=soft(.78,.47,y)+.32*soft(.47,.78,y)
        # The neck takes up the excess before it reaches the acromion.
        x[:,0]*=1.-.145*tuck-.235*free
        x[:,2]+=.016*tuck*soft(.025,-.088,z)
        x[:,1]+=.025*soft(1.27,1.426,y)*soft(1.51,1.406,y)*soft(.08,.17,abs(xx))
        # Differential shoulder fall, lateral bias and delayed air pressure.
        phase=TWOPI*f/72.-1.8*free+1.55*col
        air=d.get('wind',0.)*.024*free
        x[:,0]+=offset*(.075+.59*free)+air*np.sin(phase)
        x[:,2]+=.028*pin*col*soft(1.60,1.25,y)+.74*air*np.sin(phase-.82)
        x[:,1]-=col*(1.58*offset+.036*pin)*soft(1.62,.75,y)
        x[:,2]-=.017*np.cos(23.*xx+pin+2.67*row)*soft(-.09,-.173,z)*free
        x[:,1]+=.027*soft(1.04,.34,y)*soft(.48,1.,row)
        bend=soft(1.264,1.554,y)[:,None]
        pos=x+c+(((x-home)*size)@rotation+center-x-c)*bend
        # A loaded warp over the back of a leaning neck is supported by
        # the occiput at one end and the shoulder blades at the other.
        back=soft(.135,.284,row)*soft(.16,.07,abs(xx))*soft(1.29,1.442,y)
        forward=soft(.095,.215,center[2]-c[2])
        pos[:,2]-=forward*back*.087
        pos[:,1]+=.040*forward*back
        roof=chest[(chest[:,1]-c[1]>1.22)&(chest[:,1]-c[1]<1.472)]-c
        pos[:,1]+=bridge(pos-c,roof,soft(1.365,1.445,y))
        xyz=pos-c
        a=np.arctan2(xyz[:,0],xyz[:,2])
        reach=lookup(field,xyz[:,1],a)
        dr=np.maximum(0.,reach+.024-np.hypot(xyz[:,0],xyz[:,2]))*soft(1.60,1.438,x[:,1])
        dr*=1.-soft(1.305,1.442,y)*soft(.12,.24,row)*soft(.225,.107,abs(xx))
        dr=np.maximum(dr,1.22*diffuse(dr.reshape(ROWS,COLS),5).ravel())
        pos[:,0]+=np.sin(a)*dr
        pos[:,2]+=np.cos(a)*dr
        # Back corners pass over the heels before settling on the floor.
        u,v=np.meshgrid(np.linspace(-1,1,COLS),np.linspace(0,1,ROWS))
        a=np.abs(u)
        k=soft(-.14,-.41,c[1]) *soft(1.27,.48,x[:,1]).reshape(ROWS,COLS)
        pos[:,2]-=((.061+.027*np.cos(19*u-1.7*v))*k*soft(.52,.935,v)).ravel()
        pos[:,0]+=(.025*k*np.sin(21*u+1.87*v)*soft(.255,.55,a)*soft(.85,.30,v)).ravel()
        # Once both knees take the load the rear crown of the hem
        # descends onto the fold over the heels.
        over=soft(-.337,-.426,c[1])*soft(.721,1.,v)*soft(.85,.33,a)
        pos[:,1]-=(.056*over).ravel()
        pos[:,2]+=(.013*over).ravel()
        for j in range(3):
            surf=pos.reshape(ROWS,COLS,3)
            d0=surf[1:-1,1:-1]
            damp=soft(1.18,1.41,y).reshape(ROWS,COLS)[1:-1,1:-1,None]
            d0+=.166*damp*(surf[2:,1:-1]+surf[:-2,1:-1]+surf[1:-1,2:]+surf[1:-1,:-2]-4*d0)
        px,py,pz=(pos-c).T
        # Shape the trailing panel with the actual left and right arm
        # supports. Free corners continue downwards from low hand contact.
        if pin:
            down=soft(1.36,1.11,py)*soft(-.32,-.09,c[1])
            sides=np.sign(px)
            support=np.zeros(len(px))
            nearest=chest-c
            for side in (-1.,1.):
                hand=(nearest[:,1]>.627)&(nearest[:,1]<1.087)
                reach=(side*nearest[hand,0]).max()+.024
                support[sides==side]=reach
            limit=support+.005*np.sin(7.8*py+pin)-.016*soft(.76,.42,py)
            over=np.logaddexp(0.,63*(abs(px)-limit))/63.
            pos[:,0]-=sides*over*down*.96
            px,py,pz=(pos-c).T
            # Lift the pinned shoulder, allow the free selvage to slide
            # down the other arm. The sash is not a second anchor.
            side=np.tanh(9.*px)*pin
            move=soft(1.68,1.48,py)*soft(.045,.245,abs(px))
            pos[:,1]+=.013*side*move*soft(1.448,1.25,py)+.085*side*soft(1.32,.55,py)
            pos[:,0]+=.008*move*soft(1.43,1.23,py)*np.sin(9*py+pin)
            pos[:,2]-=.022*np.sin(17.*px+pin-2.1*py)*soft(-.03,-.16,pz)*soft(1.41,1.09,py)
            # Pinch the hood immediately under the occipital ridge.
            nip=np.exp(-((py-1.497)/.057)**2)*soft(.165,.06,np.abs(px))
            pos[:,0]-=px*.103*nip
            px,py,pz=(pos-c).T
        # A hollow below the occiput seats the cloth on the shoulder line.
        nape=soft(-.012,-.088,pz)*np.exp(-((py-1.498)/.052)**2)
        pos[:,2]+=.020*nape*soft(.165,.06,abs(px))
        pos[:,2]-=.013*np.exp(-((py-1.428)/.053)**2)*soft(-.02,-.094,pz)*soft(.215,.102,abs(px))
        # A small number of pleats originate at the shoulder blades.
        # Make the crest narrower than the quiet interval between crests.
        depth=soft(-.025,-.115,pz)*soft(1.486,1.28,y)
        depth*=.25+.75*soft(-.37,-.06,c[1])
        line=px/(.51+.49*soft(1.47,.72,y))+.118*pin*(1.36-py)+.014*np.sin(py*6+pin)
        folds=np.zeros_like(px)
        for mark,sz,amt in [(-.244,.035,.023),(-.125,.023,.027),(.013,.049,.020),(.138,.027,.027),(.252,.042,.021)]:
            strength=.83+.57*pin*np.sin(17*mark+pin*3.1)
            folds+=amt*strength*np.exp(-((line-mark-.042*pin)/sz)**2)
        pos[:,2]-=depth*folds
        pos[:,1]-=.025*pin*soft(.42,.8,abs(col))*np.cos(row*4.)*free
        if pin:
            # The cloth bends over the shoulder line and folds back
            # under the occiput before resuming a nearly vertical fall.
            px,py,pz=(pos-c).T
            across=px-.38*(center[0]-c[0])
            hood=soft(.128,-.096,pz)*soft(.234,.081,abs(across))
            hinge=1.49+.069*pin*across-.026*forward-.075*abs(across)
            neck=np.exp(-((py-hinge)/.038)**2)
            drape=np.exp(-((py-hinge+.065)/.052)**2)
            excess=np.exp(-((py-hinge-.052)/.057)**2)
            pos[:,2]+=hood*(.022*neck-.011*excess-.017*drape)
            pos[:,0]-=.117*across*neck*hood
            # Two irregular shoulder folds turn into the longitudinal falls.
            x0=px-.24*pin*(1.41-py)
            relief=np.exp(-((x0-.129-.044*pin)/.025)**2)+.85*np.exp(-((x0+.14-.049*pin)/.019)**2)
            contact=soft(1.55,1.44,py)*soft(1.045,1.31,py)*soft(-.01,-.094,pz)
            pos[:,2]-=.021*contact*relief
            # Over the acromion the material changes direction quickly.
            # The high side retains the weave while the far side slips.
            radius=np.abs(px)
            support=soft(.076,.192,radius)*soft(.32,.206,radius)
            contact=soft(1.204,1.367,py)*soft(1.514,1.43,py)
            pos[:,1]+=(.031+.009*np.sign(px)*pin)*support*contact
            ridge=np.exp(-((radius-.205+.29*(py-1.31))/.038)**2)
            pos[:,2]-=.019*ridge*soft(-.02,-.111,pz)*soft(1.483,1.33,py)
            side=soft(.212,.302,radius)*soft(1.32,1.09,py)
            run=py*.123+.026*pin
            val=np.exp(-((pz+run-.109)/.041)**2)+.7*np.exp(-((pz+run-.217)/.026)**2)
            pos[:,0]+=.019*side*np.sign(px)*val
            pos[:,1]+=.013*soft(1.08,.61,py)*np.sin(22.*px+1.52*pin+3.24*row)
            # Pinched radial ridges radiate from the crown. Alter their
            # phase with the drape, and let the hem rise in between.
            px,py,pz=(pos-c).T
            line=px-(.025+.10*pin)*(1.52-py)
            trail=soft(1.563,1.357,py)*soft(-.033,-.125,pz)
            k=np.clip((1.51-py)/.69,0.,1.)
            step=.29+.71*soft(1.64,.88,py)
            raw=line/step
            ridges=np.zeros_like(px)
            for at,h,band in [(-.246,1.,.044),(-.072,.72,.029),(.121,.83,.041),(.228,.59,.031)]:
                ridges+=h*np.exp(-((raw-at-.035*pin)/band)**2)
            pos[:,2]-=.048*trail*(.46+.54*k)*ridges
            pos[:,1]+=soft(1.155,.52,py)*(.033-.046*ridges*trail+.062*soft(.208,.4,abs(px)))
            pos[:,1]+=.025*np.sin(8.*px-.87*pin)*k
            # A diagonal fold can carry the weight of an off-centre
            # corner. Suppress the row of identical hanging points.
            high=soft(1.32,.73,py)
            phase=px-.14*pin*(1.38-py)
            pleat=np.exp(-((phase-.133*pin-.046)/.034)**2)
            crest=soft(-.014,-.126,pz)*soft(1.513,1.235,py)
            pos[:,2]-=.039*pleat*crest
            pos[:,1]+=high*(.089*pin*np.sin(6.7*px-1.37*pin)-.018*pleat*crest)
            side=soft(.14,.29,abs(px))*soft(1.32,.84,py)
            pos[:,0]+=.008*side*np.sign(px)*soft(-.15,.05,pz)
            pos[:,2]-=.033*side*trail*np.exp(-((np.abs(px)-.274-.06*pin*(py-1.15))/.029)**2)
            pos[:,2]-=.028*soft(-.025,-.14,pz)*soft(1.611,1.389,py)*np.exp(-((px-1.1*offset+.184*pin*(1.46-py))/.029)**2)
            # Spread the neck tension rather than creasing the skin.
            for _ in range(2):
                q=pos.reshape(ROWS,COLS,3)
                mid=q[1:-1,1:-1]
                mid+=.192*soft(1.22,1.50,py).reshape(ROWS,COLS)[1:-1,1:-1,None]*(q[2:,1:-1]+q[:-2,1:-1]+q[1:-1,:-2]+q[1:-1,2:]-4*mid)
            # A shallow return follows the underside of the skull. Two
            # unequal creases start there, travel over the shoulders and
            # fan out toward the free edge.
            px,py,pz=(pos-c).T
            under=soft(.065,-.08,pz)*soft(.164,.070,abs(across))
            arc=py-hinge+.018*pin*np.sin(px*16.)
            pos[:,2]+=under*(.004*np.exp(-(arc/.043)**2)-.012*np.exp(-((arc-.068)/.063)**2))
            pos[:,0]-=.122*across*under*np.exp(-(arc/.051)**2)
            distance=px-.10*pin*(1.44-py)
            gather=.045+.107*soft(1.51,.78,py)
            streak=np.exp(-((distance-.90*gather)/.018)**2)+.74*np.exp(-((distance+gather)/.026)**2)
            pos[:,2]-=.016*streak*soft(-.04,-.12,pz)*soft(1.482,1.321,py)
            # Let a diagonal return break up the smooth side panel.
            x_edge=np.abs(px)+.37*(1.25-py)*pin*np.sign(px)
            tuck=soft(-.02,-.11,pz)*soft(1.426,1.23,py)
            pos[:,2]-=.044*tuck*np.exp(-((x_edge-.238)/.024)**2)
            pos[:,1]-=.037*tuck*np.exp(-((x_edge-.258)/.047)**2)*soft(1.014,.69,py)
            # Correct the edge lengths geometrically. Free warp and weft
            # respond to two independent displacements. The centre of
            # the crown and the shoulder contact stay fixed.
            weight=soft(1.24,.59,py)
            basis=np.stack([weight*col**2,weight*row**2])
            home_y=pos[:,1].copy()
            def measure(y):
                a=pos.copy()
                a[:,1]=y
                return dimensions(a[None])[0]
            for _ in range(3):
                length=measure(pos[:,1])
                jac=np.stack([(measure(pos[:,1]+step*.001)-length)*1000. for step in basis],1)
                shift=np.linalg.lstsq(jac,dims/scale-length,rcond=.01)[0]
                delta=.72*(np.clip(shift,-.044,.044)@basis)
                pos[:,1]=home_y+np.clip(pos[:,1]+delta-home_y,-.075,.075)
        out.append(pos*scale)
    return np.array(out)

def drape(w,b,parts,d,floor,seat,loop):
    dims=np.array([d['outer_width'],d['outer_drop']])
    is_veil=d['outer']==2
    offset=np.array([0.,floor,0.])
    local=b if floor==0. else b-offset
    inner=parts if floor==0. else {k:(g-offset,q,t) for k,(g,q,t) in parts.items()}
    if is_veil:
        g=veil(local,w,inner,d['scale'],dims,d)
        if not loop:
            for _ in range(2):g[1:-1]=.56*g[1:-1]+.22*(g[:-2]+g[2:])
    else:
        scale=d["scale"]
        if scale!=1.:
            inner={k:(g/scale,q,t) for k,(g,q,t) in inner.items()}
        g=mantle(local/scale,w,inner,dims/scale,0.,(seat-floor)/scale,loop)*scale
    if floor!=0.:g+=offset
    g=g.astype(np.float32)
    flat=dimensions(g)
    error=100*(flat/dims-1.)
    xx=np.ptp(g[:,:,0],axis=1)
    x0=np.stack([v[:,:,0].min(1) for v in [b,parts['robe'][0],parts['belt'][0]]]).min(0)
    x1=np.stack([v[:,:,0].max(1) for v in [b,parts['robe'][0],parts['belt'][0]]]).max(0)
    ratio=(np.maximum(x1,g[:,:,0].max(1))-np.minimum(x0,g[:,:,0].min(1)))/(x1-x0)
    return ('veil' if is_veil else 'mantle'),(g,Q,UV),dict(flat_metres=flat,flat_error_percent=error,width_ratio=ratio)
def hull(points,bend=0.):
    # Bound the hanging cloth by support planes through each body slice.
    # Intersect the planes with rays, then let neighbouring slices share load.
    a=np.arange(32)*TWOPI/32
    n=np.stack([np.sin(a),np.cos(a)],1)
    t=np.arange(128)*TWOPI/128
    proj=(np.stack([np.sin(t),np.cos(t)],1)@n.T)
    cells=np.zeros((172,len(a)))
    ii=np.round(points[:,1]*100).astype(int).clip(0,len(cells)-1)
    vv=points[:,0,None]*n[:,0]+points[:,2,None]*n[:,1]
    np.maximum.at(cells,ii,vv)
    cells+=.019
    for _ in range(3):
        cells[1:]=np.maximum(cells[1:],cells[:-1])
        cells[:-1]=np.maximum(cells[:-1],cells[1:])
    for i in range(len(cells)-2,-1,-1):
        cells[i]=np.maximum(cells[i],cells[i+1]-.0035)
    for i in range(1,len(cells)):
        cells[i]=np.maximum(cells[i],cells[i-1]-(.009+.005*bend))
    radius=np.min(cells[:,None,:]/np.maximum(proj,.001),axis=2)
    for _ in range(3):
        radius=.5*radius+.25*(np.roll(radius,1,axis=1)+np.roll(radius,-1,axis=1))
    return radius

def top_for_sit(robe):
    # Keep the elevated band and the pleats directly underneath it.
    return robe[(robe[:,1]<1.161)&(robe[:,0]>-.213)]

def mantle(b,w,parts,dims,floor,seat,loop):
    u,t=np.meshgrid(np.linspace(0,1,COLS),np.arange(ROWS)-FOLD)
    a=1.47+(TWOPI-.003)*u
    return_fold=np.maximum(0.,-t/FOLD)
    layer=soft(.0,.18,return_fold)
    base=np.maximum(0.,t/(NV-FOLD))
    front=np.cos(a)
    side=np.sin(a)
    shoulder=.5+.5*side
    output=[]
    for i,v in enumerate(b):
        c=v[w.labels==1].mean(0)-[0.,1.043,.042]
        sheet=np.concatenate([v[(w.labels<8)|(w.labels>=32)]]+[p[0][i] for p in parts.values()])-c
        sheet=sheet[(sheet[:,0]>-.162)|(sheet[:,1]<.996)]
        if seat>floor:
            sheet=np.vstack([sheet,parts["belt"][0][i]-c,top_for_sit(parts["robe"][0][i]-c)])
        field=hull(sheet,soft(-.07,-.40,c[1]) if seat>floor else 0.)
        crest=1.202+.269*side+.035*front+.013*np.sin(3*a-.2)
        # Round the fold over the load-bearing shoulder.
        high=soft(.53,.95,side)
        top=(parts['robe'][0][i]-c)
        ridge=top[(top[:,0]>.090)&(top[:,0]<.21),1].max()+.013
        crest=crest*(1-high)+(ridge-.018*front**2)*high
        hem=.234-.076*side+.047*np.cos(2*a-.42)
        rest=floor-c[1]+.029+.015*(1.-front)
        if seat>floor:
            rest=np.maximum(rest,seat-c[1]+.027-.35*soft(-.59,.0,front))
            sit=soft(-.085,-.42,c[1])
            crest+=.165*sit*soft(.73,-.68,side)-.053*soft(.54,.82,sit)*soft(1.,.91,sit)*soft(.0,-.54,side)
            crest-=.033*sit*np.exp(-((a-5.35)/.27)**2)
        end=np.maximum(hem,rest)
        def fall(amplitude,turn):
            fold_warp=return_fold**(1.+.32*sit) if seat>floor else return_fold
            y=crest-base*(crest-end)-fold_warp*np.minimum(crest-end-.021,turn*(.96+.20*side+.12*front))
            d=crest-y
            phase=a+(.72*front-.12)*d +.048*np.sin(5*a-.55+5*d)
            rhythm=np.zeros_like(d)
            for az,w0,strength in [(2.22,.166,.94),(2.92,.16,.84),(3.56,.136,.84),(5.42,.21,.93),(6.18,.17,1.),((7.01,.14,1.1) if seat>floor else (6.761,.115,.93))]:
                rhythm+=np.exp(-((phase-az)/w0)**2)*strength
            r=lookup(field,y,a)+.008+.030*soft(0,.074,return_fold)+amplitude*rhythm*(.16+.84*soft(.0,.28,d))
            # Alternating narrow pressure ridges in the doubled layer.
            edge_fold=np.exp(-((a-6.58-.66*d)/.118)**2)+np.exp(-((a-2.61-.78*d)/.156)**2)
            r+=.021*edge_fold*soft(.072,.39,d)
            # A fold over the knuckles exaggerates the apparent arm span.
            # Carry this fullness into the two diagonal chest folds instead.
            hand_load=soft(.19,.48,side)*soft(.30,.66,front)*soft(.13,.40,d)
            if seat<=floor:
                flat=lookup(field,y,a)+.007+.023*soft(0,.074,return_fold)
                r+=hand_load*(flat-r)*.92
            if seat>floor:
                # The lap takes the load in a seated pose. Tension dissipates
                # below the knees into several offset pleats along the warp.
                ridge=0.
                for az,sw,q,h0 in [(5.74,.35,.102,.029),(6.085,.020,.067,.040),(6.45,-.206,.079,.049),(6.785,-.29,.077,.034),(7.28,-.112,.101,.029)]:
                    ridge+=h0*np.exp(-((a-az-sw*d)/q)**2)
                r+=sit*ridge*soft(.05,.29,d)*1.32
                tray=.273/np.maximum(.16,np.abs(side))
                avoid=soft(seat+.157,seat+.008,y+c[1])*soft(.54,.14,front)*soft(-.69,-.51,front)
                r+=np.maximum(0.,tray+.03*layer-r)*avoid
            contact=high*soft(.052,.003,d)
            r=r*(1-contact)+(.165+.054*front**2+.033*layer)*contact
            y+=high*.008*soft(.076,.032,d)
            y[t==0]+=.007-.010*high[t==0]
            r[t==0]+=.015
            return np.stack([r*side,y,r*front],axis=-1)
        amp=.064
        turn=.44
        for step in range(5):
            p=fall(amp,turn)
            width,drop=dimensions(p.reshape(1,-1,3))[0]
            amp=np.clip(amp+.19*(dims[0]-width),0.,.14)
            turn=np.clip(turn+.78*(dims[1]-drop),.16,.94)
        output.append(p.reshape(-1,3)+c)
    return np.array(output)
