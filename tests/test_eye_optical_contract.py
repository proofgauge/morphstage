"""Real locally installed source labels and format tests, not replacement eyes."""
from __future__ import annotations
import json
import shutil
import numpy as np
import pytest

from blender.lib.gnm_io import GNM_DIR, load_gnm_asset
from blender.lib.eye_optics import (DIRS,ANGLES,calibrate_eye_optics,
                                    validate_eye_optics,optical_weights,expanded_eye_directions)
from tools.check_gnm_pack import check_pack


def real_optics():
    asset=load_gnm_asset()
    o=calibrate_eye_optics(asset["positions"],asset["masks"],asset["parts"],asset["manifest"]["sourceWeightsSha256"])
    return asset,o


def test_real_optics_exact_source_vertices_and_unchanged_geometry():
    asset,o=real_optics()
    assert o["directions"].shape==(770,3)
    assert 13.6<o["angles"][0]<13.9 and 22.2<o["angles"][1]<22.5
    eye=asset["masks"]["eye"]
    expected=np.where(asset["masks"]["pupil"][eye],2,np.where(asset["masks"]["iris"][eye],1,0))
    weights=optical_weights(o["directions"],o["angles"])
    assert np.array_equal(weights,np.eye(3)[expected])
    assert np.count_nonzero(expanded_eye_directions(o,asset["masks"])[~eye])==0
    if asset.get("eye_optics") is not None:
        assert np.array_equal(o["directions"],asset["eye_optics"]["directions"])
        assert np.array_equal(o["angles"],asset["eye_optics"]["angles"])


def test_reject_mask_swap_and_unphysical_optical_payload():
    a,o=real_optics()
    source=a["manifest"]["sourceWeightsSha256"]
    def validate(d=o["directions"],ang=o["angles"],m=a["masks"],parts=a["parts"]):
        return validate_eye_optics(d,ang,m,parts,source)
    p=a["masks"]["pupil"].copy()
    p[np.flatnonzero(p)[0]]=False
    p[np.flatnonzero(a["masks"]["iris"] & ~a["masks"]["pupil"])[0]]=True
    with pytest.raises(ValueError,match="digest"):
        validate(m={**a["masks"],"pupil":p})
    for x in (float("nan"),1.01):
        bad=o["directions"].copy();bad[0,0]=x
        with pytest.raises(ValueError):validate(d=bad)
    bad=o["directions"].copy();bad[0]=[0.,0.,-1.]
    # Select a source pupil explicitly rather than assuming first eye vertex.
    bad[np.flatnonzero(a["masks"]["pupil"][a["masks"]["eye"]])[0]]=[0.,0.,-1.]
    with pytest.raises(ValueError,match="label"):validate(d=bad)
    for values in ([float("nan"),22.],[14.,13.],[14.,14.05],[14.,181.]):
        with pytest.raises(ValueError):validate(ang=np.array(values,np.float32))
    with pytest.raises(ValueError,match="midpoint"):validate(ang=np.array([o["angles"][0]+.2,o["angles"][1]],np.float32))
    with pytest.raises(ValueError):validate(d=o["directions"][:-1])
    wrong=a["parts"]["eye"].copy();wrong[0]=np.flatnonzero(~a["masks"]["eye"])[0]
    with pytest.raises(ValueError,match="part geometry"):validate(parts={**a["parts"],"eye":wrong})


def test_optional_pack_is_append_only_and_malformed_declarations_rejected(tmp_path):
    a,o=real_optics()
    m=json.loads((GNM_DIR/"body.json").read_text());raw=bytearray((GNM_DIR/"body.bin").read_bytes())
    if DIRS not in m["chunks"]:
        for name,v in ((DIRS,o["directions"]),(ANGLES,o["angles"])):
            raw.extend(bytes((-len(raw))%4));data=v.astype("<f4").tobytes()
            m["chunks"][name]={"offset":len(raw),"bytes":len(data),"dtype":"float32","shape":list(v.shape)}
            raw.extend(data)
    for name in ("parts.bin","rig.json","gnm_body.glb","LICENSE.GNM.txt"):
        shutil.copy2(GNM_DIR/name,tmp_path/name)
    def write(meta):
        (tmp_path/"body.json").write_text(json.dumps(meta))
        (tmp_path/"body.bin").write_bytes(raw)
    write(m)
    loaded=load_gnm_asset(tmp_path)
    assert np.array_equal(loaded["positions"],a["positions"])
    assert np.array_equal(loaded["eye_optics"]["directions"],o["directions"])
    assert check_pack(tmp_path)[1]==[]
    bad={**m,"chunks":{k:v for k,v in m["chunks"].items() if k!=ANGLES}}
    write(bad)
    with pytest.raises(ValueError):load_gnm_asset(tmp_path)
    assert check_pack(tmp_path)[1]
    write(m)
    # A single nonfinite f32 at the exact sparse data boundary.
    data=bytearray(raw)
    off=m["chunks"][DIRS]["offset"]
    data[off:off+4]=np.array([np.nan],dtype="<f4").tobytes()
    (tmp_path/"body.bin").write_bytes(data)
    with pytest.raises(ValueError):load_gnm_asset(tmp_path)
    assert check_pack(tmp_path)[1]
