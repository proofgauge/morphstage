"""Wool upper panels, folded binding, fixed-grain sleeve cuffs and a wrapped cloth belt."""
import math
import numpy as np
from walk import unit, soft, ry, SIDES

TAU = math.tau


def torso(p, r, frame):
    # Horizontal stations from belt to shoulder seam. Coordinates relative
    # to the pelvis in metres. Ease gathers into the cloth above the sash.
    stations = [
        (.089,.177,.178,.025,.002),(.137,.181,.186,.026,.005),
        (.144,.188,.189,.027,.007),(.140,.199,.196,.026,.010),
        (.161,.205,.196,.026,.012),(.194,.204,.184,.035,.012),
        (.220,.201,.180,.039,.011),(.275,.202,.180,.040,.009),
        (.336,.208,.174,.045,.008),(.373,.213,.166,.039,.007),
        (.409,.221,.157,.031,.006),(.448,.226,.140,.024,.005),
        (.484,.222,.128,.015,.004),(.513,.203,.118,.008,.003),
        (.536,.159,.107,.002,.002),(.552,.103,.097,.003,.0015),
        (.553,.091,.088,.003,.001)]
    t = TAU*np.arange(96)/96
    result = []
    for k,(h,wide,depth,front,pleats) in enumerate(stations):
        u = (h-.09)/.46
        twist = .085*np.cos(3*t+.4)*(1-u) + .052*np.sin(5*u+2*t)
        a = t+twist
        fold = (np.cos(8*a+1.8*u)+.48*np.cos(12*a+.8)+.28*np.cos(5*a+3*u))
        gathers = pleats * fold
        # Diagonal pull of the leading shoulder into the waist.
        wrinkle = .005*np.sin(28*u+4*a+.7*np.sin(2*a))*np.exp(-((u-.23)/.24)**2)
        # More room across the chest than a circular section.
        power = .84 + .16*soft(.44,.55,h)
        room = .010 + .004*soft(.14,.34,h)
        x = (wide+gathers+wrinkle+.006)*np.sign(np.sin(t))*np.abs(np.sin(t))**power
        x -= .015*np.sin(t)**7*np.exp(-((h-.23)/.065)**2)
        z = front+(depth+room+gathers+wrinkle)*np.sign(np.cos(t))*np.abs(np.cos(t))**power
        z -= .034*soft(.20,.36,h)*(1-soft(.48,.56,h))*np.maximum(0,-np.cos(t))**.55
        y = h + .009*np.sin(3*t+u)*np.exp(-((u-.18)/.16)**2)
        y -= .063*soft(.425,.553,h)*np.maximum(np.cos(t),0)**5
        y -= .004*soft(.445,.53,h)*np.sin(t)**2
        y += .036*soft(.45,.53,h)*(1-soft(.54,.561,h))
        y += .013*soft(.48,.54,h)*np.sin(t)**2
        rib = np.column_stack([x,y,z])
        blend = float(soft(.134,.50,h))
        lower = rib @ r[0].T
        upper = rib @ r[3].T
        result.append(p[0] + lower*(1-blend)+upper*blend)
    return np.array(result)


def shirt(p, r, frame):
    # Cut out a rectangular underarm on each side. Each loop is joined
    # directly to a sleeve strip. The seam shares vertex IDs with the bodice.
    body = torso(p,r,frame)
    width = body.shape[1]
    half = 12
    top, pit = 14, 6
    keep = []
    for row in range(len(body)-1):
        for j in range(width):
            if pit <= row < top and any(-half <= j-idx < half for idx in (24,72)):
                continue
            k = (j+1)%width
            keep.append((row*width+j,row*width+k,(row+1)*width+k,(row+1)*width+j))
    points = list(body.reshape(-1,3))
    borders = [np.arange(len(body)*width-width,len(body)*width)]
    for side,_,arm in SIDES:
        mid = 24 if side>0 else 72
        loop = []
        for i in range(half):
            loop.append((top,mid-side*i))
        for i in range(top-pit):
            loop.append((top-i,mid-side*half))
        for i in range(2*half):
            loop.append((pit,mid+side*(i-half)))
        for i in range(top-pit):
            loop.append((pit+i,mid+side*half))
        for i in range(half):
            loop.append((top,mid+side*(half-i)))
        previous = np.array([row*width+j for row,j in loop])
        seam = np.array(points)[previous]
        base = p[arm+1]
        d = unit(p[arm+2]-base)
        out = side*unit(np.cross([0.,0.,1.],d))
        front = side*unit(np.cross(d,out))
        t = TAU*np.arange(len(loop))/len(loop)
        # Top half travels over the deltoid. The inner arc has a short run
        # to the underarm. Keep the cuff perpendicular to the upper arm.
        for u in (.08,.16,.25,.34,.43,.52,.61,.70,.79,.88,.96,1.):
            wave = .004*np.cos(t*5+.8*u)+.0025*np.cos(3*t+2.3*u)
            rad = .087 + wave + .002*math.cos(17*u)
            offset = rad*np.cos(t)
            depth = (rad+.01)*np.sin(t)
            along = .247 + .005*np.cos(t)
            cuff = base+along[:,None]*d+offset[:,None]*out+depth[:,None]*front
            cap = base-.082*d+(.143*np.cos(t))[:,None]*out+(.136*np.sin(t))[:,None]*front
            inner = np.maximum(0,-np.cos(t))
            cap += (.044*np.maximum(0,np.cos(t)))[:,None]*out
            cap[:,1] -= .204*(1-np.cos(t))*.5
            under = base+.26*d-.068*out
            cap = cap*(1-inner[:,None]**2)+inner[:,None]**2*under
            coords = (1-u)**2*seam + 2*u*(1-u)*cap + u*u*cuff
            coords += (.013*math.sin(math.pi*u)*np.sin(t))[:,None]*front
            ids = np.arange(len(previous))+len(points)
            points.extend(coords)
            for i in range(len(ids)):
                j = (i+1)%len(ids)
                face = (previous[i],ids[i],ids[j],previous[j])
                keep.append(face if side<0 else face[::-1])
            previous = ids
        borders.append(previous)
    return np.array(points), keep, borders


def dress(points, quads, borders, tree):
    """Ease sewn panels over the actual posed chest and deltoids."""
    from mathutils import Vector
    faces = np.asarray(quads)
    a = faces.ravel()
    b = np.roll(faces,1,axis=1).ravel()
    edges = np.unique(np.sort(np.stack([a,b],axis=1),axis=1),axis=0)
    left, right = np.vstack([edges,edges[:,::-1]]).T
    count = np.bincount(left,minlength=len(points))
    factor = np.maximum(1,count)[:,None]
    hold = np.zeros(len(points),bool)
    hold[np.concatenate(borders[1:])] = True
    garment = points.copy()
    active = np.where(count>0)[0]
    for k in range(11):
        radii = np.zeros_like(points)
        for i in active:
            if hold[i]:
                continue
            pt = Vector(garment[i])
            closest,normal,idx,distance = tree.find_nearest(pt)
            separation = normal.dot(pt-closest)
            if separation < .008:
                radii[i] = np.array(normal)*min(.033,.008-separation)
        garment += radii
        ease = np.zeros_like(garment)
        np.add.at(ease,left,garment[right])
        difference = ease/factor - garment
        difference[hold | (count==0)] = 0
        garment += max(0.,.38-.042*k)*difference
    return garment


def band(p, r):
    t = TAU*np.arange(96)/96
    loops=[]
    for u in np.linspace(0,1,15):
        fold = .0028*np.sin(18*u+1.1*np.sin(3*t))+.0025*np.cos(2*t-.5)
        belly = .008*(2*u-1)**2
        y = .143-.076*u+.008*np.sin(t-.25) + .004*np.sin(3*t+u)
        x = (.198+fold+belly)*np.sin(t)
        z = .021+(.204+fold+belly)*np.cos(t)
        loops.append(p[0]+np.column_stack([x,y,z]) @ r[0].T)
    return np.array(loops)


def tie(p,r,frame):
    # Short tucked return at the wearer's right. Offset follows the girdle.
    knot = p[0] + r[0] @ np.array([-.10,.096,.201])
    tail = []
    for u in np.linspace(0,1,18):
        t = np.linspace(-1,1,11)
        x = -.012*np.sin(3*u)-.036*u+.024*t
        y = -.187*u+.013*t*u
        z = .012*np.cos(t*4+1.8*u)+.054*math.sin(u*2.1)+.014*t+.010*u*math.sin(frame*.22-.6)
        tail.append(knot+np.column_stack([x,y,z]) @ r[0].T)
    return knot,np.array(tail)


def panel_faces(rows, cols, closed=True):
    width = cols if closed else cols-1
    return [(j*cols+i,(j+1)*cols+i,(j+1)*cols+(i+1)%cols,j*cols+(i+1)%cols)
            for j in range(rows-1) for i in range(width)]


def panels(p,rot,frame,cloth):
    yield 'Below the belt', cloth, True, .0045
    # The upper tunic has non-rectangular topology. Build it with shirt().
    yield 'Folded sash', band(p,rot), True, .006
    yield 'Tucked end', tie(p,rot,frame)[1], False, .0035
