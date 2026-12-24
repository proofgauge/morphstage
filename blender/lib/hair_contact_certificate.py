"""In-process exact-input contact proof replay experiment.

A different actual pose or groom must be verified again, never inferred from
earlier danger rows. No external certificate file or deserializer is provided.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import struct
import numpy as np

from .hair_strands import StrandBundle,POINTS_PER_STRAND
from .hair_triangle_contact import correct_native_triangle_contact


CONTACT_VERSION="morphstage-contact-e7733ee8fda80618630c5127e00a9e39020b0510"


def _array(h,name,x):
    a=np.ascontiguousarray(x)
    if a.dtype.kind not in "biuf":
        raise ValueError("Invalid native contact certificate array")
    header=(name+"|"+a.dtype.str+"|"+",".join(map(str,a.shape))).encode("ascii")
    h.update(struct.pack("<Q",len(header)))
    h.update(header);h.update(struct.pack("<Q",a.nbytes))
    h.update(memoryview(a).cast("B"))


def _original_gate(comb):
    if (comb.guide_inside_count or comb.child_radius_gap_failures
            or not np.isfinite(comb.guide_arc_min_ratio)
            or not np.isfinite(comb.guide_arc_max_ratio)
            or comb.guide_arc_min_ratio<.90 or comb.guide_arc_max_ratio>1.18):
        raise ValueError("Native scalp original guide/control-point gate failed")
    v=comb.bundle
    p=np.asarray(v.positions);r=np.asarray(v.radii)
    if (p.dtype!=np.float32 or r.dtype!=np.float32 or p.ndim!=3
            or p.shape[1:]!=(POINTS_PER_STRAND,3) or r.shape!=p.shape[:2]
            or not len(p) or not np.isfinite(p).all() or not np.isfinite(r).all()
            or np.any(r<=0)):
        raise ValueError("Invalid native scalp certificate points/radii")
    return v


def _input_digest(asset,posed,comb):
    v=_original_gate(comb);b=v.binding
    if b.source_positions_id!=id(asset["positions"]):
        raise ValueError("Native scalp binding belongs to a different source")
    if np.asarray(posed).shape!=np.asarray(asset["positions"]).shape or not np.isfinite(posed).all():
        raise ValueError("Invalid actual posed scalp source")
    h=hashlib.sha256();h.update(CONTACT_VERSION.encode("ascii"))
    _array(h,"source_positions",asset["positions"])
    _array(h,"posed_vertices",posed)
    _array(h,"actual_indices",asset["indices"])
    _array(h,"head",asset["masks"]["head"])
    _array(h,"skin",asset["masks"]["skin"])
    for name in ("cap","faces","neighbour","front","rear","edge","strand_ids",
                 "root_faces","barycentric","radius"):
        _array(h,"binding_"+name,getattr(b,name))
    h.update(struct.pack("<dQQ",b.area_m2,b.vertex_count,v.guide_count))
    _array(h,"guide_paths",comb.guide_paths)
    _array(h,"guide_lengths",comb.guide_lengths_m)
    _array(h,"original_points",v.positions)
    _array(h,"original_radii",v.radii)
    return h.hexdigest()


def _output_digest(bundle):
    h=hashlib.sha256();h.update(CONTACT_VERSION.encode("ascii"))
    _array(h,"verified_points",bundle.positions)
    _array(h,"verified_radii",bundle.radii)
    return h.hexdigest()


@dataclass(frozen=True)
class _ContactCertificate:
    version: str
    input_digest: str
    output_digest: str
    strand_count: int
    rows: np.ndarray
    points: np.ndarray

    @property
    def sparse_bytes(self):
        return self.rows.nbytes+self.points.nbytes


def certify_native_contact(asset,posed,comb):
    """Complete original and new gates before retaining exact changed rows."""
    original=_original_gate(comb)
    fingerprint=_input_digest(asset,posed,comb)
    result=correct_native_triangle_contact(asset,posed,original)
    if fingerprint!=_input_digest(asset,posed,comb):
        raise ValueError("Native scalp input changed during verification")
    if not result.accepted:
        raise ValueError("Native scalp contact proof failed; no certificate issued")
    fixed=result.bundle
    if (fixed.strand_count!=original.strand_count
            or not np.array_equal(fixed.positions[:,0].view(np.uint32),original.positions[:,0].view(np.uint32))
            or not np.array_equal(fixed.radii.view(np.uint32),original.radii.view(np.uint32))):
        raise ValueError("Native scalp proof changed root/radius/count")
    rows=np.flatnonzero(np.any(fixed.positions.view(np.uint32)!=original.positions.view(np.uint32),axis=(1,2))).astype(np.int32)
    if len(rows)>result.changed_strands:
        raise ValueError("Unexpected native scalp proof rows")
    points=np.array(fixed.positions[rows],dtype=np.float32,copy=True)
    rows.setflags(write=False);points.setflags(write=False)
    cert=_ContactCertificate(CONTACT_VERSION,fingerprint,_output_digest(fixed),
                             original.strand_count,rows,points)
    return cert,result


def replay_verified_contact(asset,posed,comb,certificate):
    """Only the byte-identical actual geometry may reuse a trusted in-process proof."""
    if not isinstance(certificate,_ContactCertificate) or certificate.version!=CONTACT_VERSION:
        raise ValueError("No matching native scalp contact proof")
    original=_original_gate(comb)
    if (certificate.strand_count!=original.strand_count
            or certificate.input_digest!=_input_digest(asset,posed,comb)):
        raise ValueError("Native scalp contact proof is for different actual geometry")
    rows=certificate.rows;points=certificate.points
    if (rows.ndim!=1 or rows.dtype!=np.int32 or points.dtype!=np.float32
            or points.shape!=(len(rows),POINTS_PER_STRAND,3)
            or np.any(rows<0) or np.any(rows>=original.strand_count)
            or np.any(np.diff(rows)<=0)
            or not np.isfinite(points).all()):
        raise ValueError("Invalid native scalp contact proof payload")
    p=original.positions.copy();p[rows]=points
    fixed=StrandBundle(p,original.radii,original.binding,original.guide_count)
    if certificate.output_digest!=_output_digest(fixed):
        raise ValueError("Native scalp contact proof output no longer matches")
    return fixed
