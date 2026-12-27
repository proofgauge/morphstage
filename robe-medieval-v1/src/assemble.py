from layers import *
from pathlib import Path
from materials import ROOT

def build(name,act='stand',f=0,shape='mid'):
    parts.clear()
    m=stance(name,act,f,shape)
    body(m)
    legs(m)
    head(m)
    m.armpit=[]
    m.grips={s:limb(m,s) for s in (-1,1)}
    m.gap=0
    headdress(m)
    if m.cape:mantle(m)
    furniture(m)
    if m.scale!=1.:
        for group in parts.values():
            for chunks in group.values():
                for xyz,*_ in chunks:xyz*=m.scale
    return m

def export(name):
    m=build(name)
    (ROOT/'models').mkdir(exist_ok=True)
    mesh.save(ROOT/'models'/(name+'.glb'))

if __name__=='__main__':
    import sys
    for key in sys.argv[1:] or styles:export(key)
