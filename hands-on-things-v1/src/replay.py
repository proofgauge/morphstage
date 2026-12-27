"""Read the encoded key samples back through the node tree, including placement."""
from export import *
from audit_actions import norm
import csv

def check(m,file):
    g=furnished(Motion(m))
    blob=file.read_bytes()
    magic,version,size,length=struct.unpack_from('<4sIII',blob,0)
    if (magic,version,size)!=(b'glTF',2,len(blob)):raise ValueError(file)
    doc=json.loads(blob[20:20+length])
    def get(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        if a['componentType']!=5126:raise ValueError(i)
        return np.frombuffer(blob,'<f4',v['byteLength']//4,28+length+v['byteOffset']).reshape(a['count'],-1)
    track={}
    clip,=doc['animations']
    for c in clip['channels']:
        aim=c['target']
        sam=clip['samplers'][c['sampler']]
        np.testing.assert_allclose(get(sam['input']).ravel(),m.sec,atol=5e-7,rtol=0)
        track[aim['node'],aim['path']]=get(sam['output'])
    keys=[None]+list(g.transform)
    place=ry(m.place.heading*pi/180.)
    shift=V([m.place.x,m.place.y,m.place.z])
    visited=set();worst=[]
    def walk(i,p,R,D):
        n=doc['nodes'][i]
        if i in visited:raise ValueError(i)
        visited.add(i)
        def field(name,d):
            return np.broadcast_to(track.get((i,name),n.get(name,d)),(m.n,len(d)))
        a=field('translation',[0,0,0])
        q=field('rotation',[0,0,0,1])
        if np.any((q[1:]*q[:-1]).sum(1)<0):raise ValueError(i)
        p=p+apply(R,D*a)
        R=R@Rotation.from_quat(q.copy()).as_matrix()
        D=D*field('scale',[1,1,1])
        if i:
            key=keys[i]
            t,U=g.transform[key]
            pos=shift+apply(place,t*m.scale)
            err=norm(p-pos)
            if key in g.g:
                v=get(doc['meshes'][n['mesh']]['primitives'][0]['attributes']['POSITION'])
                np.testing.assert_array_equal(v,g.merged(key)[0])
                d=m.scale*g.stretch.get(key,1.)
                diff=R*D[:,None,:]-(place@U)*np.broadcast_to(d,D.shape)[:,None,:]
                err+=norm(v).max()*np.linalg.norm(diff,axis=(-1,-2))
            worst.append(err.max()*1000)
        for child in n.get('children',[]):walk(child,p,R,D)
    walk(0,0.,I,1.)
    if len(visited)!=len(keys) or max(worst)>.002:raise ValueError((file,max(worst)))
    return max(worst)

if __name__=='__main__':
    with (ROOT/'tables'/'playback.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['action','keys','max_position_error_bound_mm','GLB_bytes'])
        for key in INDEX:
            m=Action(key)
            file=ROOT/'models'/(key+'.glb')
            w.writerow([key,m.n,check(m,file),file.stat().st_size])
    m=Action('take',Person(1.886),'book',Place(.841,.493,3.,.1,-2.,57.),1.25,'weary')
    file=ROOT/'work'/'moved.glb'
    export(m,file)
    print('two actors, scaled and rotated',check(m,file))
