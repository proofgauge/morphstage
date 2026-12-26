"""A short, unhurried two-step walk on the main GNM v4 mesh. Metres, Y up, +Z forward."""
import math
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'blender'))
from lib.gnm_io import load_gnm_asset, apply_morphs
from lib.lbs import linear_blend_skin

FPS, PERIOD, STEP = 24, 28, .54
PICKS = (0, 7, 18, 25)
SIDES = ((-1,56,8), (1,60,32))
UP = np.array([0.,1.,0.])
FRONT = np.array([0.,0.,1.])


def unit(v):
    return v / max(np.linalg.norm(v), 1e-10)


def rx(a):
    c,s = math.cos(a), math.sin(a)
    return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])


def ry(a):
    c,s = math.cos(a), math.sin(a)
    return np.array([[c,0.,s],[0.,1.,0.],[-s,0.,c]])


def rz(a):
    c,s = math.cos(a), math.sin(a)
    return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])


def align(a,b):
    x,y = unit(a), unit(b)
    i,j,k = np.cross(x,y)
    cross = np.array([[0,-k,j],[k,0,-i],[-j,i,0]])
    return np.eye(3) + cross + cross@cross/(1+np.dot(x,y))


def soft(a,b,x):
    u = np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)


class Walker:
    def __init__(self):
        self.a = load_gnm_asset(ROOT / "assets/gnm")
        self.b = self.a["joint_bind"].astype(float)
        self.parents = self.a["joint_parent"]
        # Keep the source face, scalp and fingers. Only the body volume is styled.
        self.rest = apply_morphs(self.a, {"weight":.35, "muscle":.31, "belly":.13})
        self.labels = self.a["skin_index"][np.arange(len(self.rest)),self.a["skin_weight"].argmax(axis=1)]
        self.soles = {}
        for side, leg, arm in SIDES:
            ankle = leg+2
            foot = self.rest[np.isin(self.labels, (ankle, ankle+1))].astype(float)
            self.soles[side] = foot - self.b[ankle]
        self.faces = np.concatenate([self.a["parts"][name].reshape(-1,3)
                                     for name in ("skin","eye","teeth","tongue")])

    def foot(self, phase, side, leg):
        # During stance the forefoot landmark is fixed in world space.
        # A small heel rock resolves onto a flat sole, then a toe pivot.
        p = phase if side < 0 else phase+.5
        f = p % 1
        step = math.floor(p) - (.5 if side > 0 else 0.)
        toe_time = .57
        rise = soft(.395,toe_time,f)
        fall = soft(.68,1.,f)
        foot_angle = math.radians(-12*(1-soft(0,.09,f)) + 39*rise - 51*fall)
        toe_bend = math.radians(-28*(rise-soft(.57,.77,f)))
        pivot = self.b[leg+3]-self.b[leg+2]
        pitch, tip = rx(foot_angle), rx(foot_angle+toe_bend)
        # Anchor heel on landing, then the toe joint at push-off.
        a = np.array([0.,-.074,-.042]) if f<.24 else pivot
        correction = (a - pitch@a)[2]
        travel = soft(toe_time,1.,f)
        if f > toe_time:
            h = np.array([0.,-.074,-.042])
            touchdown = (h-rx(math.radians(-12))@h)[2]
            correction = (1-travel)*(pivot-rx(math.radians(39))@pivot)[2]+travel*touchdown
        z = .225 + 2*STEP*(step + travel) + correction
        sole = self.soles[side]
        v = sole@pitch.T
        front = sole[:,2] > pivot[2]
        v[front] = (sole[front]-pivot)@tip.T + pitch@pivot
        clearance = .039*math.sin(math.pi*max(0,f-toe_time)/(1-toe_time))**2
        y = .0015 - np.min(v[:,1]) + clearance
        x = side*(.072 + .012*math.sin(math.pi*max(0,f-toe_time)/(1-toe_time))**2)
        return np.array([x,y,z]),pitch,tip

    def sample(self, frame, blend=1.):
        phase = frame / PERIOD
        s = phase*math.tau
        sway = -.032*math.sin(s-.24)
        yaw = .091*math.cos(s)
        root = np.array([blend*sway,.890,2*STEP*phase])
        hips = np.array([sway, .884-.016*math.cos(2*s-.45), root[2]])
        pelvis = ry(yaw) @ rz(-.048*math.sin(s-.18))
        feet = {}
        for side, leg, arm in SIDES:
            goal, pitch, tip = self.foot(phase,side,leg)
            if blend < 1:
                goal = blend*goal + (1-blend)*np.array([side*.092,.081,root[2]-.03])
                pitch = tip = np.eye(3)
            feet[side] = goal, pitch, tip
            offset = pelvis@(self.b[leg]-self.b[0])
            db = goal-hips-offset
            length = sum(np.linalg.norm(self.b[i+1]-self.b[i]) for i in (leg,leg+1))-.003
            max_height = goal[1]+math.sqrt(max(.01,length**2-db[0]**2-db[2]**2))-offset[1]
            hips[1] = min(hips[1],max_height)
        root[1] = (1-blend)*root[1]+blend*hips[1]
        b = self.b
        pos = np.zeros_like(b)
        rot = np.repeat(np.eye(3)[None],len(b),axis=0)
        pos[0] = root
        rot[0] = ry(yaw*blend) @ rz(-.048*math.sin(s-.18)*blend)
        for i in range(1,8):
            yaws = (0.,.35,-.42,-1.15,-.65,-.1,-.1,-.1)
            bends = (0.,.04,.056,.062,.034,-.012,-.012,-.012)
            rot[i] = ry(yaws[i]*blend*yaw) @ rx(bends[i]) @ rz(.013*math.sin(s)*blend)
            parent = int(self.parents[i])
            pos[i] = pos[parent]+rot[parent]@(b[i]-b[parent])

        for side, leg, arm in SIDES:
            goal, pitch, tip = feet[side]
            hip = root+rot[0]@(b[leg]-b[0])
            u = b[leg+1]-b[leg]
            v = b[leg+2]-b[leg+1]
            direction = unit(goal-hip)
            length = np.linalg.norm(goal-hip)
            pole = FRONT+np.array([side*.08,0,0])
            along = (u@u-v@v+length*length)/(2*length)
            reach = math.sqrt(max(0.,u@u-along*along))
            knee = hip + along*direction + reach*unit(pole-direction*(pole@direction))
            pos[leg:leg+4] = [hip,knee,goal,goal+pitch@(b[leg+3]-b[leg+2])]
            # Preserve the resting foot's slight outward splay.
            rot[leg:leg+4] = [align(u,knee-hip),align(v,goal-knee),pitch,tip]

            rot[arm] = rot[3]
            pos[arm] = pos[3]+rot[3]@(b[arm]-b[3])
            pos[arm+1] = pos[arm]+rot[arm]@(b[arm+1]-b[arm])
            swing = side*.305*math.cos(s-.18)*blend
            upper = unit(np.array([side*.453,-math.cos(swing), math.sin(swing)-.09]))
            # Leave room at the hip for the gathered side folds.
            flare = .16 + .11*math.exp(-((swing+.035)/.20)**2)
            lower = unit(np.array([side*flare,-math.cos(swing+.20), math.sin(swing+.20)]))
            for i, axis in ((arm+1,upper),(arm+2,lower)):
                bone = b[i+1]-b[i]
                rot[i] = align(bone,axis)
                pos[i+1] = pos[i]+axis*np.linalg.norm(bone)
            for i in range(arm+3,arm+24):
                parent = self.parents[i]
                rot[i] = rot[parent]
                pos[i] = pos[parent]+rot[parent]@(b[i]-b[parent])
        return pos,rot

    def skin(self, pos, rot):
        return linear_blend_skin(self.rest,self.b,self.a["skin_index"],self.a["skin_weight"],pos,rot)
