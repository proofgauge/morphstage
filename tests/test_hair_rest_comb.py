"""Actual GNM rest-comb numeric regression, not artistic/dynamic acceptance."""
from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))

from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.hair_strands import prepare_scalp_binding,build_scalp_strands
from lib.hair_rest_comb import HeadSurface,SEARCH,build_scalp_rest_comb


def test_batched_head_neighbour_query_matches_brute_force():
    a=load_gnm_asset()
    p=a["positions"]
    binding=prepare_scalp_binding(a)
    field=HeadSurface(a,p,binding.cap)
    check=p[binding.cap[::43]].astype(np.float64)+np.array([.003,-.005,.004])
    hit=field.query(check)
    brute=np.linalg.norm(check[:,None,:]-field.positions[None,:,:],axis=2)
    idx=np.argmin(brute,axis=1)
    d=brute[np.arange(len(check)),idx]
    np.testing.assert_array_equal(hit.near,d<=SEARCH)
    np.testing.assert_allclose(hit.distance[hit.near],d[hit.near],atol=1e-10)
    normals=field.normals[idx[hit.near]]
    expected=((check[hit.near]-field.positions[idx[hit.near]])*normals).sum(axis=1)
    np.testing.assert_allclose(hit.signed[hit.near],expected,atol=1e-10)


def test_real_comb_keeps_roots_count_length_and_bounded_head_gap():
    a=load_gnm_asset()
    assert a["manifest"]["sourceWeightsSha256"]=="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    b=prepare_scalp_binding(a)
    rest=apply_morphs(a,{"height":.62,"muscle":.78,"weight":.32,"age":.22,"gender":.18},{})
    root=np.einsum("ni,nid->nd",b.barycentric,rest[b.cap[b.faces[b.root_faces]]])
    max_head_y=float(rest[b.cap,1].max())
    medians=[]
    for length in (.035,.10,.30):
        legacy=build_scalp_strands(a,rest,rest,binding=b,length_m=length)
        comb=build_scalp_rest_comb(a,rest,rest,binding=b,length_m=length)
        v=comb.bundle
        assert v.strand_count==120_000
        np.testing.assert_array_equal(v.binding.strand_ids,b.strand_ids)
        np.testing.assert_array_equal(v.radii,legacy.radii)
        assert float(np.max(np.linalg.norm(v.positions[:,0]-root,axis=1)))<5e-7
        assert len(np.unique(v.positions[:,0],axis=0))==120_000
        arc=np.linalg.norm(np.diff(v.positions,axis=1),axis=2).sum(axis=1)
        old_arc=np.linalg.norm(np.diff(legacy.positions,axis=1),axis=2).sum(axis=1)
        assert float(np.median(arc))>0.94*float(np.median(old_arc))
        assert float(np.median(arc))<1.04*float(np.median(old_arc))
        medians.append(float(np.median(arc)))
        assert np.isfinite(v.positions).all()
        # Actual checked near-head control points and guide paths. This is
        # deliberately not a finite triangle/curve/contact acceptance gate.
        assert comb.guide_near_count>0 and comb.guide_inside_count==0
        assert comb.child_near_count>600_000 and comb.child_inside_count==0
        assert comb.child_radius_gap_failures==0
        assert comb.child_min_signed_m is not None and comb.child_min_signed_m>0.
        assert comb.sample_inside_count==0
        assert comb.child_projected_points>0
        # No electric-looking crown rise for this fixed actual comb profile.
        assert float(v.positions[:,:,1].max())-max_head_y<.012
        if length==.10:
            assert np.median(v.positions[:,-1,1]-v.positions[:,0,1])<-.06
            assert float(legacy.positions[:,:,1].max())-max_head_y>.04
    assert medians[0]<medians[1]<medians[2]
    with pytest.raises(ValueError,match="Invalid rest-comb body"):
        build_scalp_rest_comb(a,rest,rest*np.nan,binding=b)


def _closest_actual_triangle_signed(point, triangles):
    """Independent exact nearest triangle/edge point, oriented local sign."""
    v0=triangles[:,0]
    ab=triangles[:,1]-v0
    ac=triangles[:,2]-v0
    raw=np.cross(ab,ac)
    n2=np.sum(raw*raw,axis=1)
    assert np.all(n2>1e-20)
    n=raw/np.sqrt(n2)[:,None]
    delta=point-v0
    projected=delta-raw*(np.sum(delta*raw,axis=1)/n2)[:,None]
    aa=np.sum(ab*ab,axis=1);bb=np.sum(ac*ac,axis=1);cc=np.sum(ab*ac,axis=1)
    da=np.sum(projected*ab,axis=1);dc=np.sum(projected*ac,axis=1)
    den=aa*bb-cc*cc
    u=(da*bb-dc*cc)/den;v=(dc*aa-da*cc)/den
    inside=(u>=0)&(v>=0)&(u+v<=1)
    closest=v0+projected
    d2=np.sum((point-closest)**2,axis=1);d2[~inside]=np.inf
    for x,y in ((triangles[:,0],triangles[:,1]),(triangles[:,1],triangles[:,2]),(triangles[:,2],triangles[:,0])):
        edge=y-x
        s=np.clip(np.sum((point-x)*edge,axis=1)/np.sum(edge*edge,axis=1),0.,1.)
        cand=x+s[:,None]*edge
        ds=np.sum((point-cand)**2,axis=1)
        pick=ds<d2
        d2[pick]=ds[pick]
        closest[pick]=cand[pick]
    i=np.argmin(d2)
    return float(np.dot(point-closest[i],n[i]))


def test_actual_athletic_walk_contact_repair_and_native_frame_roots():
    from lib.character import evaluate_character
    from lib.scene import load_scene
    from lib.hair_rest_comb import _rest_guides
    scene=load_scene(ROOT/"presets"/"athletic_walk.json")
    scene["render"].update(engine="cycles",device="CPU",format="png_seq")
    scene["character"].update(hair_detail="native_strands",hair_present=True)
    binding=None
    last_roots=None
    for time,length,density in ((0.,.035,1.),(.125,.04,1.),(.25,.04,.5)):
        scene["character"].update(hair_length_m=length,hair_density=density)
        e=evaluate_character(scene,time)
        a=e["asset"]
        if binding is None or density!=1.:
            binding=prepare_scalp_binding(a,density)
        comb=build_scalp_rest_comb(a,e["rest"],e["body"],binding=binding,length_m=length,wind=e["wind_force"])
        p=comb.bundle.positions
        expected=np.einsum("ni,nid->nd",binding.barycentric,e["body"][binding.cap[binding.faces[binding.root_faces]]])
        assert np.max(np.linalg.norm(p[:,0]-expected,axis=1))<5e-7
        assert comb.guide_inside_count==0
        assert comb.child_radius_gap_failures==0
        assert .90<=comb.guide_arc_min_ratio<=comb.guide_arc_max_ratio<=1.18
        if last_roots is not None:
            assert not np.array_equal(last_roots[:len(p)],p[:,0])
        last_roots=p[:,0].copy()
        if time==0:
            # The initial failed candidate had real negative triangle gaps
            # near the medial frontal hairline. Check exact actual triangles
            # independently at whatever rows need contact repair in this pose.
            field=HeadSurface(a,e["body"],binding.cap)
            uncorrected,_lengths=_rest_guides(a,binding,e["rest"],e["body"],
                                               "short_textured",length,e["wind_force"],field)
            original=field.query(uncorrected[:,1:].reshape(-1,3))
            bad=np.flatnonzero(original.near&(original.signed<0.))
            mask=a["masks"]["skin"]&a["masks"]["head"]
            f=a["indices"].reshape(-1,3);f=f[mask[f].all(axis=1)]
            faces=e["body"][f].astype(np.float64)
            repaired=comb.guide_paths[:,1:].reshape(-1,3)
            for index in bad:
                assert _closest_actual_triangle_signed(repaired[index].astype(np.float64),faces)>0.
