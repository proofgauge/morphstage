"""Synthetic station oracle; no official human assets needed."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from diagnose_chiton_ring_reallocation import directed_clearance, ring_ratios, LOW, HIGH, CLEARANCE
from diagnose_chiton_ring_stations import stations_on_polygon, transitions, monotone_path


def test_nonuniform_original_material_ids_and_closing_edge():
    polygon = np.array([[-.1,-.1],[.1,-.1],[.1,.1],[-.1,.1]])
    points, arc, perimeter = stations_on_polygon(polygon,.025)
    np.testing.assert_allclose(perimeter,.8)
    assert np.max(np.diff(np.r_[arc,perimeter])) <= .025+1e-9
    # Real corner stations and nonuniform material coordinates; no equal
    # spacing assumption or edge rest-length rewrite.
    selected = np.array([0,3,8,13,16,23,24,29])
    ref = points[selected]
    y = np.array([.0,.01,.02,.01,.0,-.02,-.01,.0])
    rest = np.stack([ref[:,0],y,ref[:,1]],axis=1)
    hull = np.array([[-.03,-.03],[.03,-.03],[.03,.03],[-.03,.03]])
    valid = transitions(points,arc,perimeter,hull,rest,rest)
    path = monotone_path(points,valid,rest,0)
    np.testing.assert_array_equal(path,selected)
    ring = rest.copy()
    ring[:,[0,2]]=points[path]
    np.testing.assert_array_equal(ring,rest)
    lengths = np.linalg.norm(rest-np.roll(rest,-1,axis=0),axis=1)
    ratios = ring_ratios(ring,lengths)
    assert ratios.min()>=LOW and ratios.max()<=HIGH
    assert directed_clearance(ring[:,[0,2]],hull)>=CLEARANCE
    assert valid[-1,path[-1],len(points)-path[-1]-1]


def test_real_closure_must_be_compatible_and_strictly_monotone():
    points = np.stack([np.cos(np.arange(8)*np.pi/4),np.sin(np.arange(8)*np.pi/4)],axis=1)
    pre = np.stack([points[[0,1,3,5],0],np.zeros(4),points[[0,1,3,5],1]],axis=1)
    valid = np.zeros((4,8,4),dtype=bool)
    valid[0,0,0] = valid[1,1,1] = valid[2,3,1] = True
    valid[3,5,1] = True  # Ends at station 7, not the closing copy of 0.
    assert monotone_path(points,valid,pre,0) is None
    valid[3,5,2] = True
    np.testing.assert_array_equal(monotone_path(points,valid,pre,0),[0,1,3,5])
    # Starting at a wrapped station still closes exactly one revolution.
    assert monotone_path(points,valid,pre,1) is None


def test_spatial_clearance_checked_along_chord_not_only_station_endpoints():
    polygon = np.array([[-.1,-.1],[.1,-.1],[.1,.1],[-.1,.1]])
    points, arc, perimeter = stations_on_polygon(polygon,.05)
    hull = np.array([[-.04,-.04],[.04,-.04],[.04,.04],[-.04,.04]])
    # Corner-to-opposite corner chord crosses the actual hull even though
    # both stations are exterior and its original material length is exact.
    chosen = points[[0,8,12]]
    rest = np.stack([chosen[:,0],np.zeros(3),chosen[:,1]],axis=1)
    valid = transitions(points,arc,perimeter,hull,rest,rest)
    assert valid.shape[2]>=8
    assert not valid[0,0,7]
    assert monotone_path(points,valid,rest,0) is None
