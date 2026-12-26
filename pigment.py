"""Reflectance, roughness and relief from neutral GNM coordinates."""
import numpy as np
from anatomy import ease,linear

def regions(p,d):
    x,y,z=p.T;a=abs(x-.22)
    front=ease(-45,6,z)
    # The hairline winds back around the temple leaving the ear clear.
    r=np.arctan2(a,z+76.)
    recession=4.*max(0.,(d['age']-32)/30.)
    line=62.+recession+6*np.sin(3.35*r-.45)+8.*np.exp(-((r-.51)/.18)**2)
    line-=46*ease(.56,1.24,r)+25*ease(1.04,1.4,r)+58*ease(1.57,2.30,r)
    line+=4.*np.sin(5*r+.43)+1.6*np.sin(x*.21)+1.1*np.sin(.45*x+z*.4)
    line-=28*np.exp(-((r-1.05)/.115)**2)
    ear=ease(74,84,a)*ease(0,-20,y)*ease(-82,-50,y)
    scalp=ease(-6,5,y-line)*(1-ear)*ease(-88,-26,y)
    scalp*=1.-ease(68,76,a)*ease(6,-16,y)*ease(-82,-49,z)
    if d['hair']=='thin':scalp*=.87*ease(.57,1.5,r)*ease(106,64,y)+.076
    elif d['hair']=='bald':scalp*=0.
    elif d['hair']=='shoulder':scalp=np.maximum(scalp,ease(58,68,y)*.94)
    t=np.clip((a-14)/49,0,1)
    line=-82.+51.*t**1.24-4.*np.sin(t*4)+2.6*np.sin(.14*x)
    jaw=ease(-14,10,line-y)*ease(-132,-111,y)*ease(-88,-34,z)
    jaw*=1-ease(66,78,a)
    jaw=np.maximum(jaw,ease(48,62,a)*ease(75,68,a)*ease(-103,-56,y)*ease(-10,-30,y)*ease(-58,-32,z))
    jaw*=1.-ease(30,17,a)*ease(-88,-76,y)
    jaw=np.maximum(jaw,.8*ease(14,7,a)*ease(-79,-86,y)*front)
    top=-47.4-.045*a-.014*a*a
    bot=-55.1-.028*a-.015*a*a
    lip=ease(3,-3,y-top)*ease(-2,2,y-bot)*ease(26,18,a)*ease(17,31,z)*(.51+.49*ease(.1,7,a))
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
        tint(g(40,-27,27,19)+.74*g(4,-36,20,15)+1.1*ease(69,86,a)*ease(8,-14,y),(.063,-.031,-.018))
        tint(g(25,39,45,18),(.018,.02,-.006))
        tint(g(31,3,18,10)+g(28,-9,16,5)*.6+g(16,-3,4,8),(-.11,-.108,-.075))
        tint(g(17,-43,6,8)+g(6,-48,6,4),(-.086,-.092,-.062))
        tint(ease(-5,8,z)*ease(22,15,a)*ease(-41,-45,y)*ease(-65,-60,y),(-.01,-.028,-.025))
        tint(g(51,-51,17,26)+g(14,-112,39,10),(-.024,-.017,-.014))
        tint(g(35,14.5,18,4),(-.085,-.062,-.047))
        tint(ease(-95,-128,y)*(.5+.5*red),(-.043,-.028,-.022))
        tint(g(32,-14,18,5)*age,(-.064,-.06,-.038))
    r=a/23
    seam=-70+1.35*np.sin(np.clip(r,0,1)*np.pi)
    dy=y-seam
    w=(8.1+2*np.exp(-((a-5)/4)**2))*(1-.76*r**2)
    mouth=ease(-1.1,1.4,w-abs(dy))*ease(24,19,a)*ease(16,29,z)
    tint(mouth,(.009,-.065,-.017))
    tint(mouth*(.34*ease(-1,3,dy)+np.exp(-(dy/1.48)**2)),(-.26,-.20,-.15))
    tint(g(10,-42,4,2.1),(-.12,-.10,-.06))
    scalp,beard,must=regions(p,d)
    coverage=scalp*(.57+.29*ease(.0,.9,scalp))
    if d['hair']=='thin':coverage*=.52
    chin=.59*beard+.32*must
    if d['beard']=='short':chin*=.75
    shade=np.maximum(coverage,chin)
    hair=d['dark']*.62
    skin=skin*(1-shade[:,None])+hair*shade[:,None]
    if d['beard']!='none':tint(g(47,-49,17,20),(-.037,-.019,-.007))
    # moist lip border, tear trough and shadow of upper lid
    tint(g(31,3.4,14,1.7),(-.108,-.095,-.071))
    tint(g(30,-5.5,11,1.4),(.047,-.057,-.031))
    inner=ease(23,10,z)*g(2,-69,28,9)+ease(-1,-18,z)*ease(-59,-37,z)*ease(30,12,a)*ease(-23,-57,y)*ease(-107,-85,y)
    tint(inner,(-.42,-.28,-.18))
    rough=.52-.095*g(0,-25,16,29)-.062*g(0,28,40,24)+.056*chin-.105*mouth+age*.033
    return np.clip(skin,.018,.94),rough
