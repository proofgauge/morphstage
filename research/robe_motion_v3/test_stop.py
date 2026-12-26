"""Exercise independent rejection paths on a fresh example, without publishing bodies."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wardrobe import ac,read,style,clothes,audit

def main(folder,gnm):
    ac.GNM_DIR=gnm
    w=ac.Playback()
    d=style(Path(__file__).with_name('wardrobe.csv'),11)
    b=read(folder/'mantle-walk-body.npz')[:5]
    fits,stats=clothes(w,b,d,0.,0.,False)
    def defects(body=b,pieces=fits,measurements=stats):
        return audit(w,body,pieces,d,0.,0.,False,measurements)[1]
    if defects():raise AssertionError(defects())
    def expect(err,label):
        if not any(i==2 and label in detail for i,detail in err): raise AssertionError((label,err))
        print('caught frame 2',label)
    v=b.copy()
    v[2,v[2,:,1].argmin(),1]=-.001
    expect(defects(v),'body floor')
    v=b.copy()
    v[2,:,0]+=.14
    expect(defects(v),'body one-frame jump')
    for part,expected,axis in [('robe','robe_body_pairs',2),('belt','belt_robe_pairs',0),('mantle','mantle_robe_pairs',0)]:
        v,q,t=fits[part]
        v=v.copy()
        v[2,:,axis]+=.13
        expect(defects(pieces={**fits,part:(v,q,t)}),expected)
    for key,value,label in [('width_ratio',1.35,'frontal width'),('flat_error_percent',-5.,'width outside'),('flat_error_percent',5.,'drop outside')]:
        col=stats[key].copy()
        col[2]=value
        expect(defects(measurements={**stats,key:col}),label)
    print('rejections OK')
if __name__=='__main__':
    main(*map(Path,sys.argv[sys.argv.index('--')+1:]))
