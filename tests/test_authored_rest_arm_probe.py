"""Source-free strict upper joint representation and finite geometry tests."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.authored_rest_arm_probe import decode_upper,unit,RetargetError
from lib.constrained_retarget_prototype import axis_rotation
from lib.motion import SIGN
from lib.lbs import euler_xyz_matrix


def test_upper_existing_rom_and_sign_roundtrip():
    for name,sem in (("left_arm",(-1.,-2.,-23.)),("right_arm",(9.,-1.,-31.)),("left_elbow",(0.,0.,22.)),("right_elbow",(0.,0.,13.))):
        rom={name:{"flex":[-50,170],"yaw":[-90,90],"roll":[-80,90]}}
        R=euler_xyz_matrix(*(np.deg2rad(sem)*np.asarray(SIGN[name])))
        assert decode_upper(name,R,rom)==pytest.approx(sem,abs=3e-6)


def test_existing_disabled_elbow_axis_fails_instead_of_clamp():
    rom={"left_elbow":{"flex":[0,150],"yaw":[-5,5],"roll":[-80,80]}}
    with pytest.raises(RetargetError):
        decode_upper("left_elbow",axis_rotation([1,0,0],np.deg2rad(10.)),rom)
    with pytest.raises(RetargetError):
        decode_upper("left_elbow",axis_rotation([0,0,1],np.deg2rad(90.)),rom)


def test_bad_rotation_and_direction_rejected():
    rom={"left_arm":{"flex":[-50,170],"yaw":[-90,60],"roll":[-80,90]}}
    for R in (np.zeros((3,3)),np.diag([-1.,1.,1.]),np.eye(3)*np.nan):
        with pytest.raises(RetargetError):decode_upper("left_arm",R,rom)
    for a in ([0,0,0],[0,float("nan"),1],[1e308,1e308,1e308]):
        with np.errstate(over="ignore",invalid="ignore"):
            with pytest.raises(RetargetError):unit(a)
