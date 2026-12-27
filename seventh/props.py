"""Studio props constructed in the same +Y up space as the garments."""
import numpy as np
from numpy import pi,sin,cos,array as V
from .cut import X,UP,Z,unit,panel,soft,mix


def box(center,dimensions,paint):
    verts = np.array([[x,y,z] for y in [-1,1] for x,z in
                     [(-1,-1),(1,-1),(1,1),(-1,1)]])*.5*V(dimensions)+center
    faces = np.array([(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)])
    # Independent face normals at hard timber edges.
    return verts[faces].reshape(-1,3),np.arange(24).reshape(-1,4),paint


def turned(start,end,radius,paint,n=28):
    d=unit(end-start)
    x=unit(np.cross(d,X if abs(d[0])<.85 else UP))
    z=np.cross(x,d)
    circle=np.arange(n)*2*pi/n
    if np.ndim(radius)==0:
        radius=[radius,radius]
    u=np.linspace(0,1,len(radius))
    v=mix(start,end,u[:,None])
    v=v[:,None,:]+V(radius)[:,None,None]*(cos(circle)[:,None]*x+sin(circle)[:,None]*z)
    v=np.concatenate([v[:1]*.002+.998*start,v,v[-1:]*.002+.998*end])
    return *panel(v)[:2],paint


def furniture(m,desk=True):
    oak='674734'
    seat_y=m.chair
    if m.role=='bishop' and m.action in ('sit','rise'):
        # A 46 cm padded seat, with the dimensions of the hall chair.
        # These props are in reference space until the common scale is applied.
        def timber(center,dims,paint=oak):
            return box(V(center)/m.scale,V(dims)/m.scale,paint)
        z=-.308*m.scale-.218
        yield timber([0,.405,z],[.512,.031,.436])
        yield timber([0,.439,z+.009],[.47,.042,.381],'613a2a')
        for side in (-.223,.223):
            yield timber([side,.461,z-.188],[.051,.922,.053])
            yield timber([side,.197,z+.182],[.047,.394,.047])
            yield timber([side,.349,z],[.036,.077,.375])
        for y,h in ((.602,.053),(.82,.151),(.9,.022)):
            yield timber([0,y,z-.188],[.45,h,.046])
    elif m.action in ('write','lookup','sit','rise'):
        yield box([0,seat_y-.02,-.441],[.49,.04,.302],oak)
        for x in (-.209,.209):
            for z in (-.55,-.33):
                foot=V([x,0,z])
                yield turned(foot,foot+(seat_y-.04)*UP,[.023,.026,.020,.019,.019,.020,.026,.026],oak)
            yield box([x,.174,-.44],[.024,.026,.226],oak)
    if m.action in ('write','lookup') and desk:
        y=seat_y+.262
        yield box([0,y-.018,.282],[.824,.036,.378],'805c3f')
        yield box([0,y-.054,.298],[.77,.044,.335],'62432e')
        for x in (-.354,.354):
            for z in (.152,.422):
                foot=V([x,0,z])
                yield turned(foot,foot+(y-.075)*UP,[.032,.031,.024,.024,.027,.034,.032,.038],oak)
        yield box([0,y+.0018,.258],[.42,.003,.289],'e6c995')
        for line in range(7):
            yield box([-.054,y+.0036,.34-.022*line],[.14,.0004,.0011],'85745c')
        yield turned(V([-.278,y,.278]),V([-.278,y+.076,.278]),[.027,.034,.032,.027,.016,.019],'413227')
        yield turned(V([-.278,y+.076,.278]),V([-.278,y+.081,.278]),.019,'332c27')
        grip=m.p[11]+V([.079,-.045,.088])
        tip=V([grip[0]+.016,y+.004+.006*m.lift,grip[2]+.028])
        end=grip+.129*unit(grip-tip)
        yield turned(tip,end,[.0004,.003,.003,.0037,.0032,.003,.0036],'422b1c',14)
        yield turned(end-.024*unit(end-tip),end-.019*unit(end-tip),.0038,'cea665',14)
    if m.role=='monk' and m.action=='walk':
        u=m.f/48
        travel=np.floor(u)+soft(.56,1,u%1)
        grip=m.p[21]+V([.015,.012,-.037])
        foot=V([-.385,.049*sin(pi*soft(.56,1,u%1)),.46+2*.208*travel])
        hand=m.body[(m.w.labels>=11)&(m.w.labels<32)]
        # Lay the shaft tangent to the inside of the curled fingers.
        for _ in range(3):
            d=unit(grip-foot)
            local=hand-grip
            rel=local-local[:,1,None]*d/d[1]
            allowance=.020**2-rel[:,2]**2
            use=allowance>0
            grip[0]+=np.max(rel[use,0]+np.sqrt(allowance[use]))
        end=grip+.065*unit(grip-foot)
        yield turned(foot,end,[.012,.014,.013,.013,.014,.015,.014,.017,.014,.015,.019],'614127')
        yield turned(end-.014*UP,end+.016*UP,[.017,.020,.022,.020,.013],'754f2e')
        yield turned(foot,foot+.033*unit(grip-foot),.014,'493a2c')
    if m.action=='receive':
        arrival=soft(.025,.61,m.f/79.)
        finger=m.p[20]-m.p[11]
        n=unit(V([0,finger[2],-finger[1]]))
        grip=.5*(m.p[20]+m.p[44])
        grip[0]=0
        # Fit across the fingers, forward of the thumbs. Maintain support
        # in hand space even before arrival to avoid jumps at first contact.
        axis=X
        tangent=np.cross(axis,n)
        grip+=.051*tangent
        labels=m.w.labels
        hands=m.body[((labels>=11)&(labels<32))|((labels>=35)&(labels<56))]
        local=hands-grip
        allowance=.0255**2-(local@tangent)**2
        use=allowance>0
        grip+=n*np.max((local[use]@n)+np.sqrt(allowance[use]))
        center=mix(V([1.11,1.25,.69]),grip,arrival)+.135*sin(pi*arrival)*UP
        yield turned(center-.274*axis,center+.274*axis,.024,'e6cfa0')
        for sign in (-1,1):
            a=center+sign*.274*axis
            for j in range(1,6):
                yield turned(a+(j-1)*sign*.0006*axis,a+j*sign*.0006*axis,.024-.004*j,
                             'ab8456' if j%2 else 'eddbbc')
        for dx in (-.051,.051):
            yield turned(center+(dx-.006)*axis,center+(dx+.006)*axis,.025,'8b392b')
