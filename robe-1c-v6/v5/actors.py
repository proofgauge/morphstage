"""GNM 4.0 input reader and reproducible example motion. Metres, Y up, +Z forward.
Adapted from proofgauge/morphstage's GNM loader, LBS and walk studies 01-03 (MIT).
"""
import sys
import json
import math
from pathlib import Path
import numpy as np

GNM_DIR=Path('assets/gnm')
V4='262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353'
# The exporter writes these numeric types in little-endian form. Do not accept
# arbitrary NumPy dtypes from an external manifest.
_DTYPES = {
    "float32": np.dtype("<f4"),
    "uint32": np.dtype("<u4"),
    "uint16": np.dtype("<u2"),
    "int16": np.dtype("<i2"),
    "uint8": np.dtype("u1"),
}


def _read_chunk(blob: bytes, spec: dict) -> np.ndarray:
    if not isinstance(spec, dict):
        raise ValueError("Invalid GNM chunk specification")
    dtype = _DTYPES.get(spec.get("dtype"))
    start, size, shape = spec.get("offset"), spec.get("bytes"), spec.get("shape")
    if dtype is None or type(start) is not int or type(size) is not int:
        raise ValueError("Invalid GNM chunk dtype or byte range")
    if not isinstance(shape, list) or not 1 <= len(shape) <= 3 or any(
        type(dim) is not int or dim < 0 for dim in shape
    ):
        raise ValueError("Invalid GNM chunk shape")
    if (
        start < 0 or size < 0 or start % dtype.itemsize
        or math.prod(shape) * dtype.itemsize != size
        or start + size > len(blob)
    ):
        raise ValueError("GNM chunk is misaligned, truncated, or inconsistent with its shape")
    return np.frombuffer(blob, dtype=dtype, count=math.prod(shape), offset=start).reshape(shape).copy()


def load_gnm_asset(directory: Path | None = None) -> dict:
    root = Path(directory) if directory else GNM_DIR
    required = ("body.json", "body.bin", "parts.bin", "rig.json")
    missing = [name for name in required if not (root / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing GNM runtime files: {', '.join(missing)}. "
            "Run tools/export_gnm.py with verified official Body 4.0 weights."
        )
    try:
        manifest = json.loads((root / "body.json").read_text(encoding="utf-8"))
        if manifest.get("sourceWeightsSha256")!=V4 or manifest.get("vertexCount")!=37105:
            raise ValueError("Need the verified GNM Body 4.0 export")
        if manifest["schema"] != "morphstage.gnm.v1":
            raise ValueError("Unsupported GNM manifest schema")
        vertices, triangles, joints = (
            manifest["vertexCount"], manifest["triangleCount"], manifest["jointCount"]
        )
        if any(type(count) is not int or count <= 0 for count in (vertices, triangles, joints)):
            raise ValueError("Invalid GNM manifest counts")
        blob = (root / "body.bin").read_bytes()
        parts_blob = (root / "parts.bin").read_bytes()
        chunks = {name: _read_chunk(blob, spec) for name, spec in manifest["chunks"].items()}
        if any(not name.startswith("idx_") for name in manifest["parts"]):
            raise ValueError("Invalid GNM part names")
        parts = {name[4:]: _read_chunk(parts_blob, spec) for name, spec in manifest["parts"].items()}
        rig = json.loads((root / "rig.json").read_text(encoding="utf-8"))

        def check(name: str, dtype: str, shape: tuple[int, ...]) -> np.ndarray:
            array = chunks[name]
            if array.dtype != _DTYPES[dtype] or array.shape != shape:
                raise ValueError(f"Invalid GNM array layout: {name}")
            if dtype == "float32" and not np.isfinite(array).all():
                raise ValueError(f"Non-finite GNM array: {name}")
            return array

        positions = check("positions", "float32", (vertices, 3))
        normals = check("normals", "float32", (vertices, 3))
        uvs = check("uvs", "float32", (vertices, 2))
        indices = check("indices", "uint32", (triangles * 3,))
        skin_index = check("skinIndex", "uint16", (vertices, 4))
        skin_weight = check("skinWeight", "float32", (vertices, 4))
        joint_bind = check("jointBind", "float32", (joints, 3))
        joint_parent = check("jointParent", "int16", (joints,))
        bone_orient = check("boneOrient", "float32", (joints, 3, 3))
        if np.any(indices >= vertices) or np.any(skin_index >= joints):
            raise ValueError("GNM vertex or skin index is outside its declared range")
        if joint_parent[0] != -1 or np.any(joint_parent[1:] < 0) or np.any(
            joint_parent[1:] >= np.arange(1, joints)
        ):
            raise ValueError("Invalid GNM joint hierarchy")
        names = manifest["jointNames"]
        if (
            not isinstance(names, list) or len(names) != joints
            or any(not isinstance(name, str) or not name for name in names)
            or len(set(names)) != joints or rig["jointNames"] != names
        ):
            raise ValueError("GNM manifest and rig joint names do not agree")
        if rig["parents"] != joint_parent.tolist():
            raise ValueError("GNM manifest and rig joint hierarchy do not agree")
        if not isinstance(rig["rom"], dict) or not isinstance(rig["scapulohumeral"], dict):
            raise ValueError("Invalid GNM rig control metadata")

        for group in ("morphs", "correctives", "anatomy"):
            values = manifest[group]
            if (
                not isinstance(values, list) or not values
                or any(not isinstance(name, str) or not name for name in values)
                or len(set(values)) != len(values)
            ):
                raise ValueError(f"Invalid GNM names: {group}")
        morphs = {name: check(f"morph_{name}", "float32", (vertices, 3)) for name in manifest["morphs"]}
        correctives = {name: check(f"corr_{name}", "float32", (vertices, 3)) for name in manifest["correctives"]}
        anatomy = {name: check(f"anat_{name}", "float32", (vertices,)) for name in manifest["anatomy"]}
        masks = {
            name: check(f"mask_{name}", "uint8", (vertices,)).astype(bool)
            for name in ("skin", "eye", "cornea", "teeth", "tongue", "iris", "head")
        }
        if np.any(check("mask_iris", "uint8", (vertices,)) > 1) or np.any(masks["iris"] & ~masks["eye"]):
            raise ValueError("GNM iris is outside the eye interior")
        if "mask_pupil" in chunks:
            pupil = check("mask_pupil", "uint8", (vertices,))
            if np.any(pupil > 1) or not np.any(pupil) or np.any(pupil.astype(bool) & ~masks["iris"]):
                raise ValueError("Invalid GNM pupil source mask")
            masks["pupil"] = pupil.astype(bool)
        for name in ("skin", "eye", "cornea", "teeth", "tongue"):
            part = parts[name]
            if part.dtype != _DTYPES["uint32"] or part.ndim != 1 or part.size % 3 or np.any(part >= vertices):
                raise ValueError(f"Invalid GNM part indices: {name}")
        eye_bind = None
        if "eyeBindDeltas" in chunks:
            if "jointMorphs" in manifest or any(key.startswith("joint_morph_") for key in chunks):
                raise ValueError("Ambiguous full-rig and ocular bind extensions")
            eye_ids = [names.index(name) for name in ("left_eye", "right_eye")]
            if np.any(np.isin(joint_parent, eye_ids)):
                raise ValueError("Eye pivot must belong to a leaf joint")
            ocular = masks["eye"] | masks["cornea"]
            visible = np.zeros(vertices, dtype=bool)
            for part in ("eye", "cornea"):
                visible[parts[part]] = True
            if (not np.array_equal(ocular, visible) or
                    any(ocular[parts[part]].any() for part in ("skin", "teeth", "tongue"))):
                raise ValueError("Ocular masks disagree with rendered part geometry")
            for i in eye_ids:
                used = ((skin_index == i) & (skin_weight != 0)).any(axis=1)
                if not used.any() or np.any(used & ~ocular):
                    raise ValueError("Eye pivot weights must only affect ocular geometry")
            eye_bind = (eye_ids, check("eyeBindDeltas", "float32", (len(morphs), 2, 3)), joint_bind)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError(
            "Invalid or incomplete GNM runtime pack. "
            "Re-export verified official Body 4.0 weights with tools/export_gnm.py."
        ) from exc
    return {
        "manifest": manifest,
        "rig": rig,
        "positions": positions,
        "normals": normals,
        "uvs": uvs,
        "indices": indices,
        "skin_index": skin_index,
        "skin_weight": skin_weight,
        "joint_bind": joint_bind,
        "eye_bind": eye_bind,
        "joint_parent": joint_parent,
        "bone_orient": bone_orient,
        "morphs": morphs,
        "correctives": correctives,
        "anatomy": anatomy,
        "masks": masks,
        "parts": parts,
        "root": root,
    }

FACE_RELIEF = {"face_depth", "brow_depth", "nose_projection", "cheek_prominence", "jaw_sharpness"}
TORSO_BIPOLAR = {"chest_volume", "bust_size", "pectoral_definition", "ribcage_width", "waist_hip_ratio"}
BIPOLAR = FACE_RELIEF | TORSO_BIPOLAR


def apply_morphs(asset: dict, morphs: dict[str, float], extras: dict[str, float] | None = None) -> np.ndarray:
    posed = asset["positions"].astype(np.float32).copy()
    for name, delta in asset["morphs"].items():
        weight = float(morphs.get(name, 0.5 if name in BIPOLAR else 0.0))
        # Facial relief and torso proportion sliders are bipolar around the exported mean.
        signed = (weight - 0.5) * 2.0 if name in BIPOLAR else weight
        if signed:
            posed += delta * signed
    if extras:
        for name, delta in asset["correctives"].items():
            weight = float(extras.get(name, 0.0))
            if weight:
                posed += delta * weight
    return posed

def linear_blend_skin(
    positions: np.ndarray,
    bind_joints: np.ndarray,
    skin_index: np.ndarray,
    skin_weight: np.ndarray,
    posed_joints: np.ndarray,
    posed_rot: np.ndarray,
) -> np.ndarray:
    out = np.zeros_like(positions)
    for k in range(4):
        joint = skin_index[:, k].astype(np.int32)
        weight = skin_weight[:, k][:, None]
        rel = positions - bind_joints[joint]
        rotated = np.einsum("nij,nj->ni", posed_rot[joint], rel)
        out += weight * (rotated + posed_joints[joint])
    return out.astype(np.float32)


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
        self.a = load_gnm_asset(GNM_DIR)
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

def frame_axes(d,edge):
    a=unit(d)
    b=unit(edge-a*(a@edge))
    return np.stack([a,b,np.cross(a,b)],axis=1)


class Porter(Walker):
    def __init__(self):
        super().__init__()
        lean=apply_morphs(self.a,{"weight":.025,"muscle":.26,"belly":0.})
        # Do not restyle the head, fingers, or feet.
        keep = np.isin(self.labels,[5,6,7,58,59,62,63])
        for _,_,arm in SIDES:
            keep |= (self.labels>=arm+3)&(self.labels<arm+24)
        self.rest[~keep]=lean[~keep]
        weights,index=self.a['skin_weight'],self.a['skin_index']
        for _,_,arm in SIDES:
            h=arm+3
            junction=np.logical_and.reduce([((index==j)&(weights>.12)).any(1) for j in (h-1,h)])
            # In this export the wrist ring sits medial to its bind joint.
            # Register the hand as one rigid piece, easing through the distal
            # forearm. No finger controls or individual finger edits.
            wrist=self.rest[junction].mean(axis=0).astype(float)
            local=(self.labels>=h-1)&(self.labels<arm+24)
            u=soft(wrist[1]+.056,wrist[1]-.010,self.rest[:,1])
            u[self.labels>=h+1]=1.
            self.rest[local]+=u[local,None]*(self.b[h]-wrist)

    def sample(self,frame,blend=1.):
        p,r=super().sample(frame,blend)
        s=math.tau*frame/PERIOD
        b=self.b
        for side,leg,arm in SIDES:
            swing=side*.32*math.cos(s-.18)*blend
            upper=unit(np.array([side*(.46-.074*blend),-math.cos(swing),math.sin(swing)-.09]))
            lower=unit(np.array([side*(.080+.215*(1-blend)+.084*math.exp(-((swing+.04)/.2)**2)),
                                 -math.cos(swing+.21),math.sin(swing+.21)]))
            e,h=arm+2,arm+3
            bone=b[e]-b[e-1]
            r[e-1]=align(bone,upper)
            p[e]=p[e-1]+upper*np.linalg.norm(bone)
            wrist=b[h]
            r[e]=align(wrist-b[e],lower)
            # MCP spread runs from little finger to index, approximately forward.
            # Keep the long axis of the palm aligned with the forearm.
            hand=frame_axes(b[h+9]-b[h],b[h+5]-b[h+17])
            dest=frame_axes(lower,FRONT)
            r[h]=dest@hand.T
            p[h]=p[e]+r[e]@(wrist-b[e])+r[h]@(b[h]-wrist)
            for i in range(h+1,arm+24):
                parent=self.parents[i]
                r[i]=r[h]
                p[i]=p[parent]+r[parent]@(b[i]-b[parent])
        return p,r


def at(w,f,blend=1.):
    p,r=w.sample(f,blend)
    p[:,2]-=p[0,2]
    return p,r


class Stride(Porter):
    finish_edges=True

    def __init__(self):
        super().__init__()
        self.offset=None
        correction=np.zeros((2,PERIOD,3))
        poses=[self.skin(*self.sample(f)) for f in range(PERIOD+PERIOD//2)]
        for i,(side,leg,arm) in enumerate(SIDES):
            # Heel to toe roll. Measure the skin points, not the ankle joint.
            feet=np.asarray(poses[i*14:i*14+PERIOD])[:,np.isin(self.labels,(leg+2,leg+3))]
            for f in range(17):
                low=feet[f,:,1].argmin()
                correction[i,f,1]=.0015-feet[f,low,1]
                if f<16:
                    step=feet[f,low]-feet[f+1,low]
                    correction[i,f+1,[0,2]]=correction[i,f,[0,2]]+step[[0,2]]
            for f in range(17,PERIOD):
                correction[i,f]=(1-soft(16,PERIOD,f))*correction[i,16]+soft(16,PERIOD,f)*correction[i,0]
        self.offset=correction

    def foot(self,phase,side,leg):
        goal,pitch,tip=super().foot(phase,side,leg)
        index=int(side>0)
        f=(int(round(phase*PERIOD))+index*PERIOD//2)%PERIOD
        if self.offset is not None:
            goal+=self.offset[index,f]
        # Ease out of toe-off and into heel strike, only during swing.
        if f>16:
            ease_mm=(12,16,12,6,2,0,-4,-6,-9,-14,-10)
            goal[2]+=.001*ease_mm[f-17]
        return goal,pitch,tip

    def sample(self,frame,blend=1.):
        p,r=super().sample(frame,blend)
        if self.offset is not None:
            p[:,1]-=.0015*blend
        # Soften the reversal near full extension. Solve both legs again
        # against the same foot targets with the bind segment lengths.
        dip_mm=(2,0,4,8,5,3,2,1,0,0,1,3,8,4)
        sink=.001*dip_mm[frame%(PERIOD//2)]*blend
        p[:56,1]-=sink
        for side,j,_ in SIDES:
            p[j,1]-=sink
            u,v=np.diff(self.b[j:j+3],axis=0)
            axis=p[j+2]-p[j]
            d=np.linalg.norm(axis)
            n=unit(axis)
            pole=FRONT+np.array([side*.08,0,0])
            along=(u@u-v@v+d*d)/(2*d)
            p[j+1]=p[j]+along*n+np.sqrt(max(0.,u@u-along**2))*unit(pole-n*(pole@n))
            r[j]=align(u,p[j+1]-p[j])
            r[j+1]=align(v,p[j+2]-p[j+1])
        return p,r


class Playback(Stride):
    def sample(self,frame,blend=1.):
        p,r=super().sample(frame,blend)
        # Bring the forearms in at the ends of the swing after fitting.
        # Preserve elbow location and the hand as a rigid unit. Check the
        # new clearance against the finished mesh on every frame.
        for side,_,arm in SIDES:
            swing=side*np.cos(2*np.pi*frame/PERIOD-.18)
            turn=.012+(.14 if swing>0 else .085)*swing**2
            q=rz(-side*turn*blend)
            elbow=arm+2
            limb=slice(elbow,arm+24)
            p[limb]=p[elbow]+(p[limb]-p[elbow])@q.T
            r[limb]=q@r[limb]
        return p,r


def curve_fingers(w,p,r):
    for side,_,arm in SIDES:
        h=arm+3
        hand=r[h].copy()
        digits=[(h+1,0.),(h+5,1.),(h+9,1.11),(h+13,1.23),(h+17,1.32)]
        for start,strength in digits:
            for k in range(4):
                i=start+k
                parent=w.parents[i]
                p[i]=p[parent]+r[parent]@(w.b[i]-w.b[parent])
                angle=(.25,.67,.92,.92)[k]*strength
                if strength:
                    r[i]=hand@rz(-side*angle)
                else:
                    r[i]=hand@rx((.29,.39,.50,.50)[k])


def base_pose(w):
    p,r=at(w,0,0.)
    curve_fingers(w,p,r)
    return w.skin(p,r)


def make_actor(kind):
    w=Playback()
    if kind=='elder':
        variant=apply_morphs(w.a,{'age':.96,'muscle':.025,'weight':0.,'chest_volume':.39,'ribcage_width':.42})
    elif kind=='turn':
        variant=apply_morphs(w.a,{'gender':.98,'muscle':.03,'weight':.12,'hip':.32,
                               'bust_size':.81,'chest_volume':.60,'waist_hip_ratio':.28})
    else:
        return w
    mask=(w.labels<=9)|((w.labels>=32)&(w.labels<=33))|np.isin(w.labels,(56,57,60,61))
    w.rest[mask]=variant[mask]
    return w


def sample_clip(kind):
    w=make_actor(kind)
    clip=[]
    n={'worker':28,'elder':36,'turn':40,'stand':1}[kind]
    for f in range(n):
        t=f/max(1,n-1)
        if kind in ('worker','elder'):
            phase=f*PERIOD/n
            k=int(phase)
            u=phase-k
            pair=[]
            for j in (k,k+1):
                p,r=at(w,j)
                curve_fingers(w,p,r)
                pair.append(w.skin(p,r))
            xyz=(1.-u)*pair[0]+u*pair[1]
            if kind=='elder':
                # A shorter step and a thoracic stoop on a narrower frame.
                q=xyz.copy()
                y=q[:,1]
                hinge=soft(.82,1.21,y)
                center=np.array([p[0,0],.96,.018])
                xyz+=hinge[:,None]*((q-center)@rx(.235).T-(q-center))
                xyz*=np.array([.936,.966,.876])
                # Interpolating the slower gait can lift the contact patch
                # between heel and toe landmarks. Seat the support foot.
                for sign,leg,_ in SIDES:
                    phase_local=(phase+(PERIOD//2 if sign>0 else 0))%PERIOD
                    if phase_local<=16.:
                        mask=(sign*xyz[:,0]>0)&(xyz[:,1]<.16)
                        xyz[mask,1]-=xyz[mask,1].min()*soft(.16,.045,xyz[mask,1])
        else:
            p,r=at(w,0,0.)
            for side,_,arm in SIDES:
                for index,roll in [(arm+1,.062),(arm+2,.183)]:
                    q=rz(-side*roll)
                    chain=slice(index,arm+24)
                    p[chain]=p[index]+(p[chain]-p[index])@q.T
                    r[chain]=q@r[chain]
            curve_fingers(w,p,r)
            xyz=w.skin(p,r)
            if kind=='turn':
                # Look first, then let the chest and arms follow. Feet stay planted.
                look=soft(.06,.68,t)
                chest=soft(.17,.82,t)
                y=xyz[:,1].copy()
                span=soft(.145,.206,np.abs(xyz[:,0]))
                turn=np.maximum(soft(.916,1.31,y),span*soft(.50,.76,y))
                angle=.207*chest*turn+.88*look*soft(1.394,1.524,y)*(1.-soft(.082,.164,np.abs(xyz[:,0])))
                x,z=xyz[:,0].copy(),xyz[:,2].copy()
                xyz[:,0]=np.cos(angle)*x+np.sin(angle)*z
                xyz[:,2]=np.cos(angle)*z-np.sin(angle)*x
                xyz[:,0]*=.965-.035*soft(1.,1.35,y)
                xyz[:,1]*=.946
                xyz[:,2]*=.956
            xyz[:,1]-=xyz[:,1].min()
        clip.append(xyz.astype(np.float32))
    return np.array(clip)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('kind',choices=('worker','elder','turn','stand'))
    parser.add_argument('output',type=Path)
    parser.add_argument('--gnm',type=Path,default=GNM_DIR)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    GNM_DIR=args.gnm
    body=sample_clip(args.kind)
    with args.output.open('xb') as file:
        np.savez_compressed(file,body=body,fps=FPS)
    print(args.kind,body.shape)
