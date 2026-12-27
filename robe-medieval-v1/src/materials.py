"""Small periodic weave, embroidery and ring-relief recipes. Linear vertex dyes."""
from pathlib import Path
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
MATS={
 'Wool':('twill',.162,.94,0.), 'Flax':('plain',.133,.83,0.),
 'Leather':('grain',.193,.59,0.), 'Trim':('orphrey',.084,.47,.41),
 'Gold':(None,1,.39,.83),'Mail':('links',.091,.51,.72),
 'Wood':(None,1,.72,0.), 'Cord':('cord',.048,.79,0.),'Felt':('twill',.246,.96,0.)}
def build():
    out=ROOT/'maps'
    out.mkdir(exist_ok=True)
    rng=np.random.default_rng(417)
    n=256
    y,x=np.mgrid[:n,:n]/n
    s=lambda a:np.sin(2*np.pi*a)
    c=lambda a:np.cos(2*np.pi*a)
    def pack(key,color,h):
        a,b=[np.roll(h,1,i)-np.roll(h,-1,i) for i in (1,0)]
        normal=np.stack((a,b,np.ones_like(h)),2)
        normal=.5+.5*normal/np.linalg.norm(normal,axis=2,keepdims=True)
        if color.ndim==2:color=np.repeat(color[:,:,None],3,2)
        for tag,t in (('color',color),('normal',normal)):
            Image.fromarray(np.uint8(np.clip(t*255+.5,0,255))).save(out/(key+'_'+tag+'.jpg'),quality=94,subsampling=0)
    grain=rng.normal(0,1,x.shape)
    nap=.02*c(8*x+2*y+.4*s(4*y))+.013*c(7*y+3*x)
    twill=.065*c(26*(x-y)+.22*s(4*y))+.046*s(52*x)*s(52*y)
    pack('twill',.862+twill+nap+.069*grain,1.21*twill+.053*grain+nap)
    slub=rng.normal(0,.025,(n,1))
    weave=.045*(s(x*63)+c(y*69))+.038*c(x*32)*c(y*34)
    pack('plain',.905+weave+slub+.018*grain,weave*.86+.021*grain+slub)
    pack('grain',.834+.037*grain+nap+.041*s(13*x+s(8*y)),.036*grain+.025*c(x*36+y*5))
    pack('cord',.84+.128*c(12*x+10*y)+.035*grain,.33*c(12*x+10*y)+.08*s(36*x+30*y))
    def rings(cx,cy):
        dx=(x*8+cx)%1-.5
        dy=(y*12+cy)%1-.5
        r=np.hypot(dx*1.1,dy)
        return np.exp(-((r-.403)/.099)**2)*(.84+.16*c(dy))
    links=np.maximum(rings(0,0),rings(.5,.5))
    pack('links',.275+.71*links+.026*grain,1.12*links)
    diamond=abs((x*2)%1-.5)+abs(y%1-.5)
    motif=(abs(diamond-.39)<.046)|(diamond<.116)|(abs(y-.5)>.444)
    pat=np.where(motif[:,:,None],[.99,.79,.362],[.526,.215,.124])*(.886+.073*c(y*64+x*32)+.026*grain)[:,:,None]
    pack('orphrey',pat,motif*.48+weave)
if __name__=='__main__':build()
