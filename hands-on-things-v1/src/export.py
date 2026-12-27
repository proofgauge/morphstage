"""One playable glTF per action. Rigid mesh parts share the 64-node hierarchy."""
from props import *
import argparse
import struct

def quats(r):
    q=Rotation.from_matrix(r).as_quat()
    flip=(q[:-1]*q[1:]).sum(1)<0
    q[1:]*=np.cumprod(np.where(flip,-1,1))[:,None]
    return q

def export(m,path):
    g=furnished(Motion(m))
    nodes=[];meshes=[];views=[];acc=[];buf=bytearray()
    channels=[];samplers=[]
    animation=dict(name=m.key,channels=channels,samplers=samplers)
    root=dict(name='placement',translation=[m.place.x,m.place.y,m.place.z],scale=[m.scale]*3,
              rotation=Rotation.from_euler('y',m.place.heading,degrees=True).as_quat().tolist(),
              children=[],extras={'mood':m.mood,'prop':m.prop,'fps':m.fps,'height':m.actor.height})
    nodes.append(root)
    def array(a,kind=5126,bounds=False,target=0):
        arr=np.ascontiguousarray(a,{5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[kind])
        if not np.isfinite(arr).all():raise ValueError('invalid array')
        view=dict(buffer=0,byteOffset=len(buf),byteLength=arr.nbytes)
        if target:view['target']=target
        d=dict(bufferView=len(views),componentType=kind,count=len(arr),
               type='SCALAR' if arr.ndim==1 else 'VEC%d'%arr.shape[1])
        if kind==5121:d['normalized']=True
        if bounds:
            d.update(min=np.atleast_1d(arr.min(axis=0)).tolist(),max=np.atleast_1d(arr.max(axis=0)).tolist())
        views.append(view);acc.append(d);buf.extend(arr.tobytes());buf.extend(bytes(-len(buf)%4))
        return len(acc)-1
    time=array(m.sec,bounds=True)
    ids={key:i+1 for i,key in enumerate(g.transform)}
    for key,(p,r) in g.transform.items():
        is_joint=isinstance(key,int)
        i=key%64 if is_joint else -1
        label=names[i] if is_joint else key
        d=dict(name=label)
        up=0
        if i>0:
            par=parent[i]+key-i
            up=ids[par]
            t,u=g.transform[par]
            r=T(u)@r
            local=apply(T(u),p-t)
            if not np.allclose(local,B[i]-B[parent[i]],atol=1e-8,rtol=0):raise ValueError(label)
            p=local
        nodes[up].setdefault('children',[]).append(ids[key])
        nodes.append(d)
        if key in g.g:
            v,f,c,_=g.merged(key)
            col=np.column_stack((np.clip(c,0,1),np.ones(len(c))))
            attr=dict(POSITION=array(v,bounds=True,target=34962),
                      COLOR_0=array(np.rint(255*col),5121,target=34962))
            index=array(f.ravel(),5123 if len(v)<65535 else 5125,target=34963)
            d['mesh']=len(meshes)
            meshes.append(dict(name=label,primitives=[dict(attributes=attr,indices=index,material=0)]))
        for field,values in [('translation',p),('rotation',quats(r)),('scale',g.stretch.get(key))]:
            if values is None:continue
            if field=='scale' and values.min()<=0:raise ValueError(label)
            d[field]=values[0].tolist()
            if abs(values-values[0]).max()<1.e-9:continue
            channels.append(dict(sampler=len(samplers),target=dict(node=ids[key],path=field)))
            samplers.append(dict(input=time,output=array(values),interpolation='LINEAR'))
    material=dict(doubleSided=True,pbrMetallicRoughness=dict(roughnessFactor=.78,metallicFactor=0.))
    gltf=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=nodes,meshes=meshes,
              materials=[material],animations=[animation],buffers=[dict(byteLength=len(buf))],
              accessors=acc,bufferViews=views)
    js=json.dumps(gltf,separators=(',',':'),allow_nan=False).encode()
    js+=b' '*(-len(js)%4)
    out=struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf),len(js),b'JSON')
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(out+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
    return ids

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('key',choices=list(INDEX)+['all'])
    ap.add_argument('--mood',choices=list(MOODS),default='plain')
    ap.add_argument('--prop');ap.add_argument('--coat',default='2d666c')
    for field,init in [('height',1.708),('speed',1.)]+list(vars(Place()).items()):
        ap.add_argument('--'+field,type=float,default=init)
    ap.add_argument('--out',type=Path,help='directory for all or .glb file for one')
    o=ap.parse_args()
    place=Place(**{k:getattr(o,k) for k in vars(Place())})
    for k in INDEX if o.key=='all' else [o.key]:
        m=Action(k,Person(o.height,o.coat),o.prop,place,o.speed,o.mood)
        file=(o.out or ROOT/'models')/(k+'.glb') if o.key=='all' else (o.out or ROOT/'models'/(k+'.glb'))
        export(m,file)
        print(file.name,m.n,file.stat().st_size,flush=True)
