"""Place jaw, zygoma and eyelid guides on the same camera rays as the 3D landmarks."""
import sys, csv, argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy, numpy as np
import portrait as P

def line(coords,width,color,depth):
    # A ray through each 3D point intersects the camera overlay at constant depth.
    bpy.context.view_layer.update()
    cam=P.G.camera
    inv=np.array(cam.matrix_world.inverted())
    q=np.asarray(coords)[:,[0,2,1]]*[.001,-.001,.001]
    q=q@inv[:3,:3].T+inv[:3,3]
    q=q*(-depth/q[:,2:])
    mat=bpy.data.materials.new('Ink');mat.use_nodes=True
    nt=mat.node_tree;n=nt.nodes.new('ShaderNodeEmission')
    n.inputs[0].default_value=(*color,1.)
    nt.links.new(n.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    ink=bpy.data.curves.new('Guide','CURVE')
    ink.dimensions='3D';ink.bevel_depth=width*.001*depth/1.05;ink.bevel_resolution=3
    path=ink.splines.new('POLY')
    path.points.add(len(q)-1)
    for pos,pt in zip(q,path.points):pt.co=(*pos,1.)
    ink.materials.append(mat);obj=P.link(ink);obj.parent=cam
    obj.visible_shadow=False;obj.visible_glossy=False;obj.visible_diffuse=False

def overlay(p,angle):
    amber=(3.3,1.48,.20);blue=(.13,2.5,2.9);ink=(.023,.015,.008)
    def trace(points,c,r=.43):
        line(points,r+.28,ink,.64);line(points,r,c,.625)
    def marker(v,c):
        # Very short stroke, rounded by tracing a tight loop.
        t=np.linspace(0,2*np.pi,16)
        basis=np.array(P.G.camera.matrix_world)[:3,:2]
        circ=(np.stack([np.sin(t),np.cos(t)],1)@basis.T)[:,[0,2,1]]*[1,1,-1]
        line(v+circ*.92,1.23,ink,.602)
        line(v+circ*.74,.82,c,.590)
    for side in ('RL' if angle==0 else 'L'):
        ar,go,zy,en,ex=[p[k+side] for k in ('ar','go','zy','en','ex')]
        gn=p['gn'];s=1 if side=='L' else -1
        # The straight segments show precisely which three sites define the angle.
        trace([ar,go,gn],amber,.52)
        trace([ar,zy,ex+[s*2.,-14.,0.]],blue)
        trace([en,ex],blue,.30)
        for q in [ar,go,gn]:marker(q,amber)
        for q in [zy,en,ex]:marker(q,blue)
    if angle==0:
        trace([p['zyR'],p['zyL']],blue,.24)
        trace([p['goR'],p['goL']],amber,.24)
    if angle==90:
        trace([p['sn'],[p['sn'][0],p['pg'][1],p['sn'][2]],p['pg']],blue,.35)
        marker(p['sn'],blue);marker(p['pg'],amber)

def render(a):
    a.out.mkdir(exist_ok=True,parents=True)
    with a.points.open(encoding='utf8') as f:
        p={r['landmark']:np.array([float(r[k+'_mm']) for k in 'xyz']) for r in csv.DictReader(f) if r['id']==a.actor}
    with np.load(a.kit/a.actor/'near.npz',allow_pickle=False) as f:d=dict(f)
    # Match the renderer's world origin, including the raised female cranium.
    from anatomy import ZERO
    p={k:(v@d['rotation'])*float(d['scale'])+1000.*(d['origin']-ZERO) for k,v in p.items()}
    for angle in [0,45,90]:
        P.scene(460,528,17);P.shawl();P.setup(angle,'morning',.293)
        P.install(d,maps=a.kit/a.actor)
        overlay(p,angle)
        P.shot(a.out/(a.actor+str(angle)+'.png'))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for name in ('kit','points','out'):ap.add_argument(name,type=Path)
    ap.add_argument('--actor',default='G')
    render(ap.parse_args(sys.argv[sys.argv.index('--')+1:]))
