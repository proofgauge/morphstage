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
            offset=.01
            for i,width in enumerate(([8.32,6.58,7.1,6.6,7.,8.4] if jaw==1 else [5.43,5.9,6.3,6.6,7.1,8.6])[:3 if far else 6]):
                width*=scale
                mid=offset+width/2
                offset+=width+.275
                ang=mid/(27*scale)
                cx=27*scale*np.sin(ang)
                cz=29.8*scale*(np.cos(ang)-1.)
                lift=(.11,.88,.28,.89,1.32,1.58)[i]+rng.uniform(-.17,.17)
                cy=lift-1.64 if jaw>0 else -3.05-lift*.5
                tone=(.54 if jaw>0 else .193)*(.97**(max(d['age']-33,0)/9))
                tone*=([1.,.84,.67,.46,.22,.13][i])*rng.uniform(.96,1.03)
                n=4 if far else 12
                rings=[(0,.84,.6,.68),(2.7,.92,.78,.76)] if far else [(0.,.71,.41,.52),(.47,.947,.72,.87),(1.52,.988,.91,1.),(3.32,.987,1.,.9),(6.55,.9,.94,.68),(9.1,.68,.81,.43)]
                start=len(pos)
                for j,(dy,frac,thick,light) in enumerate(rings):
                    for m in range(n):
                        a=2*np.pi*(m+.5)/n
                        x,z=np.cos(a),np.sin(a)
                        if far:x=np.sign(x);z=np.sign(z)
                        dx=.49*width*frac*np.sign(x)*abs(x)**.49
                        dz=1.8*thick*np.sign(z)*abs(z)**.6
                        px=sign*(cx+dx*np.cos(ang)+dz*np.sin(ang))
                        pz=cz-dx*np.sin(ang)+dz*np.cos(ang)-(1.75 if jaw<0 else 0.)
                        # The crown roots recede inside the jaw. Keep central
                        # incisal edges visible without exposing the canines
                        # through a narrow cheek or a shallow lower lip.
                        pz-=(0.,1.1,2.85,3.4,3.4,3.4)[i]
                        if jaw<0:pz-=1.39+.41*dy
                        py=cy+dy*jaw+.033*dx*sign
                        if jaw<0:py-=.95*drop;pz-=.28*drop
                        pos.append(pivot+[px,py,pz])
                        edge=(.58+.42*max(z,0)**.36) if not far else .73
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
