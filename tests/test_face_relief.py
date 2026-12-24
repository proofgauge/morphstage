"""Verified GNM face aperture, independent of the current eye material."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
sys.path.insert(0, str(ROOT / "tools"))

from export_gnm import body_relief_channels, landmark_relief  # noqa: E402
from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.lbs import linear_blend_skin  # noqa: E402
from lib.motion import evaluate_animation, solve_pose  # noqa: E402
from lib.scene import load_scene  # noqa: E402


def test_body_relief_does_not_use_facial_channels():
    asset = load_gnm_asset()
    anatomy = asset["anatomy"]
    positions, normals, skin = asset["positions"], asset["normals"], asset["masks"]["skin"]
    saved = {key: anatomy[key].copy() for key in ("landmark", "muscle", "fat", "facial", "brow")}
    restricted = body_relief_channels(positions, normals, skin, anatomy)
    changed = np.logical_or.reduce([restricted[k] != anatomy[k] for k in restricted])
    assert int(changed.sum()) > 1000
    assert np.all(asset["masks"]["head"][changed]) and np.all(skin[changed])
    assert not np.any(asset["masks"]["eye"][changed]) and not np.any(asset["masks"]["cornea"][changed])
    for settings in ((1.,0.,0.),(0.,1.,0.),(.15,.45,1.)):
        before = landmark_relief(positions,normals,anatomy,*settings)
        after = landmark_relief(positions,normals,restricted,*settings)
        # The same source-specific procedural relief remains exactly equal
        # everywhere except the genuine skin/head region.
        np.testing.assert_array_equal(before[~changed],after[~changed])
        assert np.linalg.norm(before[changed]-after[changed]) > 0.
    for key,value in saved.items():
        np.testing.assert_array_equal(anatomy[key],value)


def _perspective(body, head_mask, yaw_degrees, reference=None):
    # Reproduce the actual portrait camera design: 58mm focal length,
    # 24mm vertical sensor, 768px square, head bbox focus and 35mm lift.
    head=(body if reference is None else reference)[head_mask]
    mid=(head.min(axis=0)+head.max(axis=0))/2
    distance=max(.65,float(np.ptp(head[:,1]))*3.8)
    angle=np.deg2rad(yaw_degrees)
    origin=mid+np.array([np.sin(angle)*distance,.035,np.cos(angle)*distance])
    view=mid-origin
    view/=np.linalg.norm(view)
    right=np.cross(view,[0.,1.,0.])
    right/=np.linalg.norm(right)
    up=np.cross(right,view)
    xyz=body-origin
    z=xyz@view
    focal=768*58/24
    xy=np.column_stack((384+focal*(xyz@right)/z,384-focal*(xyz@up)/z))
    return xy,z


def _depth_region(xy,z,triangles,low,width,height):
    # Perspective-correct depth, no lighting or opaque corneal shell.
    p=xy[triangles]-low
    camera_z=z[triangles]
    left=np.floor(p.min(axis=1)).astype(int)
    right=np.ceil(p.max(axis=1)).astype(int)
    keep=((right[:,0]>=0)&(left[:,0]<width)&(right[:,1]>=0)&
          (left[:,1]<height)&(camera_z>0).all(axis=1))
    p,camera_z,left,right=p[keep],camera_z[keep],left[keep],right[keep]
    depth=np.full((height,width),np.inf)
    for triangle,zz,l,h in zip(p,camera_z,left,right,strict=True):
        x0,y0=np.maximum(l,0)
        x1,y1=np.minimum(h,[width-1,height-1])
        xx,yy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
        u,v=triangle[1]-triangle[0],triangle[2]-triangle[0]
        denom=u[0]*v[1]-u[1]*v[0]
        if abs(denom)<1e-12:
            continue
        px,py=xx-triangle[0,0],yy-triangle[0,1]
        b1=(px*v[1]-py*v[0])/denom
        b2=(u[0]*py-u[1]*px)/denom
        b0=1-b1-b2
        inside=(b0>=-1e-8)&(b1>=-1e-8)&(b2>=-1e-8)
        value=1/np.maximum(b0/zz[0]+b1/zz[1]+b2/zz[2],1e-9)
        patch=depth[y0:y1+1,x0:x1+1]
        np.minimum(patch,np.where(inside,value,np.inf),out=patch)
    return depth


def projected_aperture(asset,body,yaw_degrees=15.,reference=None):
    """Report each true iris interior visible through the skin aperture.

    Ignore the current cornea shader to isolate the geometric eyelid
    blockage. This CPU depth diagnostic cannot claim rendered eye color,
    physically refractive cornea, a correct pupil or a successful blink.
    """
    eye=asset["parts"]["eye"].reshape(-1,3)
    is_iris=asset["masks"]["iris"][eye].all(axis=1)
    ir=eye[is_iris]
    sx=asset["positions"][ir][:,:,0].mean(axis=1)
    part=(asset["parts"]["skin"].reshape(-1,3),
          eye[~is_iris],ir[sx>0],ir[sx<0])
    assert all(len(p)>0 for p in part)
    xy,z=_perspective(body,asset["masks"]["head"],yaw_degrees,reference)
    outline=xy[asset["masks"]["cornea"]]
    low=np.floor(outline.min(axis=0)-4).astype(int)
    high=np.ceil(outline.max(axis=0)+4).astype(int)
    width,height=high-low+1
    ds=np.asarray([_depth_region(xy,z,p,low,int(width),int(height)) for p in part])
    zmin=ds.min(axis=0)
    nearest=ds.argmin(axis=0)
    present=np.isfinite(zmin)
    count=[int(np.count_nonzero(present&(nearest==i))) for i in range(4)]
    possible=[int(np.count_nonzero(np.isfinite(ds[i]))) for i in (2,3)]
    return {"sclera":count[1],"left_iris":count[2],"right_iris":count[3],
            "left_fraction":count[2]/possible[0],"right_fraction":count[3]/possible[1]}


def test_real_open_eye_aperture_survives_body_morphs():
    asset=load_gnm_asset()
    scene=load_scene(ROOT/"presets"/"athletic_walk.json")
    original=scene["character"]["morphs"]
    animation={**scene["animation"],"clip":"idle",
               "posture":scene["character"].get("posture"),
               "gait":scene["character"].get("gait"),"pose":scene["character"].get("pose")}
    pose=evaluate_animation(animation,0.)
    joints,rotations,_,correctives=solve_pose(asset,pose)
    assert correctives["blink"]==0.
    def body(morphs):
        rest=apply_morphs(asset,morphs,correctives)
        return linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"],
                                 asset["skin_weight"],joints,rotations)
    # Same camera by actor shape; only body/face shape is tested. Both eyes
    # must remain substantially exposed at frontal and ±15 degree views.
    variants=(original,{**original,"muscle":0.},{**original,"muscle":1.},
              {**original,"weight":.8,"belly":.65},{**original,"age":.7},
              {**original,"gender":.82},
              {**original,"face_depth":.65,"brow_depth":.65,"nose_projection":.65})
    for morphs in variants:
        geometry=body(morphs)
        for angle in (0.,15.,-15.):
            result=projected_aperture(asset,geometry,angle,reference=geometry)
            assert result["left_fraction"]>.45 and result["right_fraction"]>.45,result
            assert result["sclera"]>100,result
