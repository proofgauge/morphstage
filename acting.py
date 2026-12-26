"""Speech coarticulation, soft variants, and individual enamel crowns. Millimetres."""
import numpy as np
VISEMES=('rest','seal','open','wide','round','teeth')
# Lowering, lateral stretch, protrusion, upper lip lift, lower-lip tuck.
SHAPES=np.array([[0,0,0,0,0],[0,-.67,1.,-.48,1.1],[11.4,.38,.5,2.4,0],
                 [4.6,4.3,-.9,2.9,0],[7.35,-6.35,5.6,.98,0],[3.45,.62,.65,3.38,2.38]])
def mix(current='open',following=None,weight=0.):
    if not 0<=weight<=1:raise ValueError('viseme blend')
    i=VISEMES.index(current);j=VISEMES.index(following or current)
    return SHAPES[i]*(1-weight)+SHAPES[j]*weight
def line(i):
    # Illustrative syllables, no audio, transcription or voice model.
    beats=[(0,0),(3,1),(7,2),(11,3),(14,5),(19,4),(23,0),(26,1),(31,2),
           (35,5),(39,3),(44,4),(48,1),(51,0),(54,5),(59,2),(64,3),(68,1),(71,0)]
    for (a,k),(b,m) in zip(beats,beats[1:]):
        if a<=i<=b:
            t=(i-a)/(b-a)
            return VISEMES[k],VISEMES[m],t*t*(3.-2.*t)
    raise ValueError(i)

def crowns(d,neutral,drop,far):
    # Fit the upper incisal edge behind the oral fissure on this person's
    # neutral face. Coarse premolars are kept dark. Each tooth is disconnected.
    pivot=neutral[24011].copy();pivot[2]-=3.65
    scale=np.clip((neutral[20914,0]-neutral[27565,0])/45,.86,1.095)
    pos=[];faces=[];col=[];uv=[]
    rng=np.random.default_rng(1067+d['seed'])
    for jaw in ([1] if far else [1,-1]):
        for sign in [-1,1]:
            offset=.013
            for i,width in enumerate(([7.42,5.92,6.43,6.43,6.47,7.16] if jaw==1 else [5.43,5.9,6.3,6.6,7.1,8.6])[:4 if far else 6]):
                width*=scale
                mid=offset+width/2
                offset+=width+.009
                ang=mid/(27*scale)
                cx=27*scale*np.sin(ang)
                cz=29.8*scale*(np.cos(ang)-1.)
                lift=(.06,.53,.44,.82,1.27,1.58)[i]+rng.uniform(-.085,.085)
                cy=lift-.63+.0029*cx*cx if jaw>0 else -3.98-lift*.5
                tone=(.57 if jaw>0 else .163)*(.97**(max(d['age']-33,0)/9))
                tone*=([1.,.94,.89,.81,.41,.17][i])*rng.uniform(.96,1.03)
                n=4 if far else 12
                rings=[(0,.84,.6,.68),(2.7,.92,.78,.76)] if far else [(0.,.916,.56,.72),(.36,.998,.81,.92),(1.52,1.,.97,1.),(3.32,1.,1.,.95),(6.55,.986,.94,.72),(9.1,.68,.81,.43)]
                start=len(pos)
                for j,(dy,frac,thick,light) in enumerate(rings):
                    for m in range(n):
                        a=2*np.pi*(m+.5)/n
                        x,z=np.cos(a),np.sin(a)
                        if far:x=np.sign(x);z=np.sign(z)
                        dx=.5*width*frac*np.sign(x)*abs(x)**.22
                        dz=1.8*thick*np.sign(z)*abs(z)**.6
                        sweep=(mid+dx)/(27*scale)
                        px=sign*(27*scale+dz)*np.sin(sweep)
                        # Adjacent teeth share the same continuously curved dental arcade.
                        pz=(29.8*scale+dz)*np.cos(sweep)-29.8*scale
                        pz-=2.35*np.sin(sweep)**2+(1.75 if jaw<0 else 0.)
                        if jaw<0:pz-=1.39+.41*dy
                        py=cy+dy*jaw+.033*dx*sign
                        if jaw<0:py-=.95*drop;pz-=.28*drop
                        pos.append(pivot+[px,py,pz])
                        edge=(.75+.25*max(z,0)**.36) if not far else .73
                        col.append(np.array([1.,.857,.638])*tone*light*edge)
                        uv.append([(m+.5)/n,dy/10])
                        if j:
                            r=start+(j-1)*n
                            f=[r+m,r+(m+1)%n,r+(m+1)%n+n,r+m+n]
                            faces.append(f[::-1] if jaw*sign>0 else f)
                # Close the tips with quads, preserving the same topology in motion.
                for m in range(1,n//2):
                    f=[start,start+2*m-1,start+2*m,start+(2*m+1)]
                    faces.append(f if jaw*sign>0 else f[::-1])
    return dict(teeth=np.array(pos),teeth_rgb=np.array(col),teeth_uv=np.array(uv),teeth_faces=np.array(faces,int))

def wet_tissue(out,neutral,drop):
    """Oral mucosa just behind the arch and the forward surface of the tongue."""
    width=np.clip((neutral[20914,0]-neutral[27565,0])/45,.86,1.095)
    origin=neutral[24011].copy();origin[2]-=3.65
    t=np.linspace(-1.1,1.1,37)
    points=[];tones=[];uv=[];tri=[]
    # The top of the tongue rises near the incisors. Dark tissue is also
    # visible between the separated crowns, without connecting their mesh.
    levels=[(-10.-drop*.70,-5.,.34),(-6.-drop*.6,-3.5,.85),(-2.69-drop*.25,-1.61,1.),
            (-1.84-drop*.23,-2.73,.91),(-1.32-drop*.18,-5.2,.69),
            (0.,-10.,.19),(1.6,-4.,.32),(3.1,-2.8,.58),(6.,-2.35,.76),(8.2,-2.6,.57)]
    for j,(y,z,shade) in enumerate(levels):
        for i,ang in enumerate(t):
            c=np.cos(ang);x=27*width*np.sin(ang)
            h=y+.0029*x*x-.56*np.exp(-(x/2.8)**2)*(j<5)
            points.append(origin+[x,h,29.8*width*(c-1.)+z-2.35*np.sin(ang)**2])
            tones.append(np.array([.27,.055,.043])*shade*(.48+.52*c))
            uv.append([i/(len(t)-1),j/(len(levels)-1)])
            n=len(out['tongue'])+len(points)-1
            if i and j:
                tri.extend([[n-len(t)-1,n-len(t),n],[n-len(t)-1,n,n-1]])
    for field,more in [('',points),('_faces',tri),('_rgb',tones),('_uv',uv)]:
        key='tongue'+field
        out[key]=np.vstack((out[key],more))
