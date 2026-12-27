"""Crowd subset of Morphstage. MIT, copyright 2026 proofgauge.
Body solver and foot contacts from motion-base-v1. Casting from head-v8
with a locally specified pigment palette. Folds from robe-7c-v2.
See FILES.md for source paths and adaptation details.
"""
from dataclasses import dataclass
from math import pi, sin, cos, sqrt
import numpy as np
V=np.array
X,Y,Z=np.eye(3)
FPS=24
EMOTIONS=('quiet','sad','surprise','fear','joy','prayer','speech')

def unit(x):
    return x / max(1.0e-10, np.linalg.norm(x))

def smooth(x):
    t = min(1.0, max(0.0, x))
    return t * t * (3 - 2 * t)

def ramp(a, b, x):
    return smooth((x - a) / (b - a))

def mix(a, b, u):
    return a + (b - a) * u

def ry(a):
    c, s = cos(a), sin(a)
    return V([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])

def align(a, b):
    a, b = unit(a), unit(b)
    x, y, z = np.cross(a, b)
    k = V([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    if a @ b < -0.999999:
        n = unit(np.cross(a, np.eye(3)[np.argmin(abs(a))]))
        return 2 * np.outer(n, n) - np.eye(3)
    return np.eye(3) + k + k @ k / (1 + a @ b)

@dataclass
class Step:
    side: int
    start: np.ndarray
    end: np.ndarray
    yaw: float
    finish: float

class Walk:
    """Contact schedule in world coordinates. A planted shoe never follows
    the root. A turn uses alternating footprints on an arc.
    """

    def __init__(self, actor, kind, duration, angle, at, yaw, feet):
        self.kind = kind
        old = max(actor.old, float(kind == "cane"))
        self.old = old
        self.step_time = {"cane": 0.73, "load": 0.64, "hurry": 0.395, "turn": 0.51}.get(
            kind, 0.53
        ) + 0.082 * old
        n = max(2, round((duration - 0.45) / self.step_time))
        if kind == "stop":
            n = max(5, n)
        if abs(angle) > n * 0.49:
            raise ValueError("Allow more time for the turn")
        self.T = duration
        self.dt = (duration - 0.42) / n
        # Indoor stride factor applied equally to the two published means.
        stride = mix(0.706, 0.668, old) * 0.704
        stride *= {"hurry": 1.016, "load": 0.83, "cane": 0.70, "turn": 0.57}.get(
            kind, 1.0
        )
        stride *= 1 - 0.065 * actor.bulk
        self.start = at
        self.first = feet.copy()
        self.yaw = yaw
        self.steps = []
        self.centers = [at]
        self.angles = [yaw]
        self.support = [feet.copy()]
        side = -1 if angle < 0 else 1
        for k in range(n):
            d = (
                0.0
                if kind == "stop"
                else stride * (0.73 if k == 0 or k == n - 2 else 1.0)
                if k < n - 1
                else 0.0
            )
            head = self.yaw + angle * min(1, (k + 1) / (n - 1))
            at = at + d * ry(0.5 * (head + yaw)) @ Z
            target = at + ry(head) @ V([0.121 * side, 0.0, -0.028])
            origin, prev = feet[side]
            self.steps.append(Step(side, origin, target, prev, head))
            feet = {**feet, side: (target, head)}
            self.centers.append(at)
            self.angles.append(head)
            self.support.append(feet)
            yaw, side = head, -side
        self.end, self.final, self.feet = at, yaw, feet

    def sample(self, t):
        n = len(self.steps)
        phase = np.clip((t - 0.19) / self.dt, 0.0, float(n))
        k = min(int(phase), n - 1)
        u = phase - k
        step = self.steps[k]
        side = step.side

        # Cubic Hermite root trajectory through double support midpoints.
        def mid(i):
            return (self.centers[max(0, i - 1)] + self.centers[i]) * 0.5

        a, b = mid(k), mid(k + 1)
        m0 = (b - mid(k - 1)) * 0.5 if k else 0.0
        m1 = (mid(k + 2) - a) * 0.5 if k < n - 1 else 0.0
        center = mix(a, b, smooth(u)) + u * (1 - u) * ((1 - u) * m0 - u * m1)
        head = mix(self.angles[k], self.angles[k + 1], smooth(u))
        planted = self.support[k].copy()
        flight = ramp(0.074, 0.955, u)
        pos = mix(step.start, step.end, flight)
        orient = mix(step.yaw, step.finish, flight)
        lift = sin(pi * u) ** 1.65
        pos = pos + ry(orient) @ X * (side * sin(pi * flight) * 0.018)
        planted[side] = (pos, orient)
        gait = ramp(0, 0.86, phase) * ramp(n, n - 0.86, phase)
        s = side * cos(pi * u)
        travel = (0.062 * mix(1, 57.84 / 67.63, self.old)) * (
            0.8 if self.kind == "cane" else 1.0
        )
        angle = (0.18 * sin(2 * pi * flight) + 0.115 * sin(pi * flight)) * mix(
            1, 0.81, self.old
        )
        foot = {j: (pt, y, 0.0, 0.0) for j, (pt, y) in planted.items()}
        foot[side] = (pos, orient, angle, travel * lift)
        arm = mix(53.4, 35.7, self.old) * pi / 360
        if self.kind == "hurry":
            arm = mix(64.6, 53.9, self.old) * pi / 360
        if self.kind == "stop":
            arm *= 0.19
            gait *= 0.6
        return (
            center,
            head,
            foot,
            gait,
            side * sin(pi * u),
            s * gait * arm,
            s * gait * mix(6.71, 4.44, self.old) * pi / 360,
        )

def solve(w, p, r, j, target, pole, base):
    a, b = np.diff(w.b[j : j + 3], axis=0)
    d = target - p[j]
    L = np.linalg.norm(d)
    n = d / L
    c = min(L, np.linalg.norm(a) + np.linalg.norm(b) - 0.0006)
    s = (a @ a - b @ b + c * c) / (2 * c)
    h = sqrt(max(0.0, a @ a - s * s))
    p[j + 1] = p[j] + s * n + h * unit(pole - n * (pole @ n))
    p[j + 2] = p[j] + c * n
    for k, v in ((j, a), (j + 1, b)):
        r[k] = align(base @ v, p[k + 1] - p[k]) @ base

def ease(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3.-2.*t)

def rgb(h):
    return np.array(list(bytes.fromhex(h)),float)/255.

def follow_lid(theta,d):
    if d.get('classic'):return theta*.074
    gain=float(d.get('lid_follow',.84))
    if not 0.<=gain<=1.:raise ValueError('lid_follow must be between zero and one')
    # Central fixation retains the approved rest aperture. Track vertical
    # limbus travel, rolling off before either lid compresses at the pole.
    factor=ease(.65,4.,abs(theta))
    arc=14.92*np.sin(np.deg2rad(theta))*(.91-.19*ease(-2.,9.,theta))
    return gain*((1.-factor)*theta*(.074/.84)+factor*np.clip(arc,-7.35,5.1))

def pose_values(mood,amount=1.,blink=0.,squint=0.,talk=.62):
    if mood not in EMOTIONS:raise ValueError(mood)
    if not all(0.<=a<=1. for a in (amount,blink,squint,talk)):raise ValueError('expression weights must lie in [0,1]')
    sad,shock,afraid,smile,pray,speak=[float(mood==h)*amount for h in EMOTIONS[1:]]
    blink=max(blink,min(1.,pray*2.65))
    return np.array([sad,shock,afraid,smile,pray,speak,np.clip(blink,0,1),squint,talk])

def sample(rng,index,female,age,style,beard):
    def r(a,b):return round(float(rng.uniform(a,b)),4)
    def pick(colors):return str(rng.choice(colors.split()))
    def tint(c):
        values=np.clip(np.round(255*rgb(c))+rng.integers(-6,7,3),8,246)
        return bytes(values.astype('uint8')).hex().upper()
    hair=tint(pick('231917 35211A 472D1F 36211B 5D3928 201A16 271D1B'))
    tone=pick("844B31 A35D3D AB6845 BD7F54 C1875C 8F5338 B87952 B07552 C78963 CD906B 9F5B39")
    return dict(id=('W' if female else 'M')+str(index+1).zfill(2),sex=int(female),age=age,
        seed=int(rng.integers(10000,99999999)),skin=tone,hair=style,dark=hair,
        beard=beard,beard_color=tint(hair),iris=pick('39251D 704222 594022 593724 543425 473D2A 392A1A'),
        build=r(-.54,.49),bone=r(.18,.89),wave=r(.60,.98) if style==0 else r(.19,.63),
        wide=r(.914,1.058) if female else r(.911,1.093),bridge=r(.866,1.144),
        chin=r(.877,1.135),lip=r(.84,1.23),spacing=r(.903,1.108),tilt=r(-.077,.092),
        wing=r(-1.95,2.06),mouth=r(-2.2,2.95),height=r(-.041,.049),
        hairline=r(54,62) if female else r(47,65),temple=r(.5,4.5) if female else r(.72,7.),
        roundness=r(.15,.86),link=r(.29,.97),cheekline=r(-3.,4.),radix=r(1.,7.3),
        hump=r(-3.05,5.2),break_y=r(-22,-10),drop=r(-3.1,4.6),tip_z=r(-3.85,3.08),
        malar=r(-4.2,3.87),gonion=r(-4.4,2.6) if female else r(-6.4,5.2),slant=r(-9.,5.3),
        orbit=r(-.8,3.73),jut=r(-3.8,5.1),neck=r(.78,.918) if female else r(.9,1.056),
        brow=r(.62,.86) if female else r(.76,1.25),skew=r(-.93,.93),vault=r(-7.7,9.2),
        occiput=r(-8.5,10.),ear=r(.85,1.13),chin_pad=r(-1.1,2.),rest_lid=r(.28,1.2),
        wrinkles=r(.72,1.29),forehead_w=r(-4.4,4.4),chin_w=r(-3.3,3.8),
        ear_out=r(-3.,4.),vault_w=r(-3.,4.),nasion=r(-3.,3.),ramus=r(-4.,4.),
        face_depth=r(-4.7,4.7),rim_height=r(-3.8,3.4),temple_set=r(-3.,3.),ear_height=r(-4.,4.))

def soft(a,b,x):
    u = np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)

from numpy import sin as nsin,cos as ncos,exp

def folds(a,t,seed,load=1.):
    # Each fold is a shifted, tapered ridge with slack taken from one side.
    # Different shoulders, staggered origins, and delayed release at the hem.
    b = np.zeros(np.broadcast_shapes(np.shape(a),np.shape(t)))
    for i in range(13):
        root = i*(2*pi/13)+.14*nsin(5.3*i+seed)+.16*seed
        bias = .14*nsin(3.6*i+2.4*seed)
        delta = a-root-bias*t-.044*nsin(4*t+1.31*i+seed)
        width = .096+.038*ncos(3.38*i+seed)+.046*t
        strength = (.016+.010*ncos(1.55*i+seed))*load
        g = 2-2*ncos(delta)
        b += strength*(exp(-g/width**2)-.44*exp(-(2-2*ncos(delta-.16))/(1.1*width)**2))
    return b

def gathering(a,t,seed):
    """Uneven folds. Each has a load point, a return crease and a free lower end."""
    out=np.zeros(np.broadcast_shapes(a.shape,t.shape))
    for k,origin in enumerate([.035,.39,.93,1.145,1.92,2.25,2.79,3.17,3.63,3.92,4.49,5.30,5.64]):
        q=seed+2.31*k
        pivot=origin+.083*nsin(q)+.023*ncos(3*q)
        b=a-pivot-.081*t*ncos(1.43*q)-.033*nsin(5*t+q)
        wid=(.072+.039*(1+nsin(1.6*q)))*(.83+.56*t)
        strength=(.013+.011*nsin(q)**2)*(.91+.29*ncos(2.17*q))
        strength=strength*soft(.11+.15*ncos(q),.52+.18*nsin(q),t)
        core=exp(-(2-2*ncos(b))/wid**2)
        valley=exp(-(2-2*ncos(b-.103-.048*t))/(.66*wid)**2)
        out+=strength*(core-.65*valley)
    out+=.0034*nsin(31*a+3*t+1.45*nsin(5*a+t))*(.58+.42*ncos(7*a-6*t))
    return out
