"""Opt-in actual scalp hair curves. Experimental, not connected to default rendering.

A binding samples the neutral scalp surface by area exactly once. Guide frames
are transferred from morphed rest to the *same evaluated posed* body, so no
100k-curve skin solver and no world-space hair roots. Actual strand positions
are interpolated in bounded batches. This is a groom, not a contact solver.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np

from .hair_groom import SPEC, _scalp, _smooth, _unit, srgb_to_linear
from .materials import hex_to_rgb

FULL_COUNT = SPEC["native"]["count"]
POINTS_PER_STRAND = SPEC["native"]["points_per_strand"]
LENGTH_MIN_M, LENGTH_MAX_M = SPEC["native"]["length_min_m"], SPEC["native"]["length_max_m"]
ROOT_RADIUS_MIN_M, ROOT_RADIUS_MAX_M = .000025, .000050
BATCH_SIZE = 8192


def _random(ids, salt):
    """Deterministic integer avalanche; independent dimensions via salt."""
    x = (np.asarray(ids, dtype=np.uint64) ^ np.uint64(salt)) & np.uint64(0xFFFFFFFF)
    x ^= x >> np.uint64(16)
    x = (x * np.uint64(0x7FEB352D)) & np.uint64(0xFFFFFFFF)
    x ^= x >> np.uint64(15)
    x = (x * np.uint64(0x846CA68B)) & np.uint64(0xFFFFFFFF)
    x ^= x >> np.uint64(16)
    return (x.astype(np.float64) + .5) / 4294967296.


@dataclass(frozen=True)
class ScalpBinding:
    cap: np.ndarray
    faces: np.ndarray
    neighbour: np.ndarray
    front: np.ndarray
    rear: np.ndarray
    edge: np.ndarray
    area_m2: float
    strand_ids: np.ndarray
    root_faces: np.ndarray
    barycentric: np.ndarray
    radius: np.ndarray
    vertex_count: int
    source_positions_id: int


@dataclass(frozen=True)
class StrandBundle:
    positions: np.ndarray  # [strand, control point, XYZ] in GNM Y-up metres
    radii: np.ndarray     # [strand, control point] in metres
    binding: ScalpBinding
    guide_count: int

    @property
    def strand_count(self) -> int:
        return int(len(self.positions))


def _strand_count(density):
    if not math.isfinite(density):
        raise ValueError("Invalid strand density")
    return int(math.floor(FULL_COUNT * min(1., max(SPEC["density_floor"], density)) + .5))


def prepare_scalp_binding(asset, density=1.0) -> ScalpBinding:
    p, hb, _eye, span, front, cut, cap, faces, _roots, _map = _scalp(asset)
    c = p[cap]
    tri = c[faces]
    area = .5 * np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1)
    if not np.isfinite(area).all() or np.any(area <= 1e-12):
        raise ValueError("Degenerate neutral scalp face")
    cdf = np.cumsum(area, dtype=np.float64)
    # Largest immutable neutral neighbour per cap vertex defines its local
    # tangent frame. This avoids azimuth flips under world head rotation.
    edges = np.concatenate([faces[:, [0,1]], faces[:, [1,2]], faces[:, [2,0]]])
    edges = np.concatenate([edges, edges[:, ::-1]])
    length2 = np.sum((c[edges[:, 0]]-c[edges[:, 1]]) ** 2, axis=1)
    order = np.lexsort((edges[:, 1], -length2, edges[:, 0]))
    e = edges[order]
    unique, first = np.unique(e[:, 0], return_index=True)
    if len(unique) != len(cap):
        raise ValueError("Unconnected scalp vertex")
    neighbours = e[first, 1]
    # A fixed full pool and independent hashed order preserve nested roots
    # when showing fewer strands. Every full-density stratum represents
    # the same fraction of neutral surface area.
    all_ids = np.arange(FULL_COUNT, dtype=np.int32)
    count = _strand_count(density)
    ids = all_ids[np.argsort(_random(all_ids, 0x4172B4E3))[:count]]
    # Form the complete immutable pool before taking a density prefix. The
    # restored source head has one tiny admitted face that can fall between
    # strata. Keep at least one root on each authentic face without changing
    # the budget, order, random attributes, or the <2 per-face error bound.
    area_sample = (all_ids + _random(all_ids, 0x91A5D8AB)) / FULL_COUNT * cdf[-1]
    full_faces = np.searchsorted(cdf, area_sample, side="right").astype(np.int32)
    counts = np.bincount(full_faces, minlength=len(faces))
    area_target = area * FULL_COUNT / cdf[-1]
    for absent in np.flatnonzero(counts == 0):
        donor_ok = (counts > 1) & (counts > area_target) & (np.abs(counts - 1 - area_target) < 2.)
        if not np.any(donor_ok) or abs(1. - area_target[absent]) >= 2.:
            raise ValueError("Unable to keep every source face represented within the area stratum bound")
        donor = int(np.argmax(np.where(donor_ok, counts-area_target, -np.inf)))
        transfer_id = int(np.flatnonzero(full_faces == donor)[-1])
        full_faces[transfer_id] = absent
        counts[donor] -= 1
        counts[absent] += 1
    if np.any(counts == 0) or np.max(np.abs(counts-area_target)) >= 2.:
        raise ValueError("Native scalp source area stratification failed")
    root_faces = full_faces[ids]
    r = np.sqrt(_random(ids, 0xB3E4A28A))
    t = _random(ids, 0x165667B1)
    bary = np.column_stack((1.-r, r*(1.-t), r*t)).astype(np.float32)
    radius = (ROOT_RADIUS_MIN_M + _random(ids, 0xC2B2AE35)
              * (ROOT_RADIUS_MAX_M-ROOT_RADIUS_MIN_M)).astype(np.float32)
    rear = _smooth((hb[2] - p[cap, 2]) / (SPEC["rear_span_fraction"] * span))
    edge = _smooth((p[cap, 1]-cut[cap]) / (.20*span))
    f = front[cap]
    for values in (cap, faces, neighbours, f, rear, edge, ids, root_faces, bary, radius):
        values.setflags(write=False)
    return ScalpBinding(cap, faces, neighbours, f, rear, edge,
                        float(cdf[-1]), ids, root_faces, bary, radius, len(p), id(asset["positions"]))


def _surface_frame(points, faces, neighbour):
    tri = points[faces]
    face_n = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    acc = np.zeros_like(points)
    for i in range(3):
        np.add.at(acc, faces[:, i], face_n)
    n_len = np.linalg.norm(acc, axis=1)
    if np.min(n_len) <= 1e-10:
        raise ValueError("Collapsed scalp normal")
    n = acc / n_len[:, None]
    edge = points[neighbour] - points
    edge -= n * (edge*n).sum(axis=1, keepdims=True)
    elen = np.linalg.norm(edge, axis=1)
    if np.min(elen) <= 1e-10:
        raise ValueError("Collapsed scalp tangent")
    u = edge / elen[:, None]
    return n, u, np.cross(n, u)


def _guide_paths(binding, rest, posed, style, length_m, wind):
    """Only cap guides receive frame transfer and approximate tip deformation."""
    cap, faces = binding.cap, binding.faces
    r = rest[cap].astype(np.float64)
    p = posed[cap].astype(np.float64)
    rn, ru, rv = _surface_frame(r, faces, binding.neighbour)
    pn, pu, pv = _surface_frame(p, faces, binding.neighbour)
    f, rear = binding.front, binding.rear
    rand = _random(cap, 0xD8163841)
    flow = np.stack((.22+(rand-.5)*.08,
                     .78*f-.98*rear-.15*(1.-f-rear),
                     -1.+.87*rear), axis=1)
    # Research-only artistic single crown whorl, not a claimed individual
    # follicle map. Source-space compact support; no root/radius/length edit.
    neutral=np.asarray(binding.cap,dtype=np.int64)
    # Neutral-ish morphed scalp local extent sets an artistic crown seed.
    # The source seed is the nearby upper crown guide, not a world-axis point.
    y_top=float(r[:,1].max())
    upper=r[:,1]>=y_top-0.027
    centroid=r[upper].mean(axis=0)
    desired_center=centroid+np.array([0.012,0.,-0.014])
    seed=np.argmin(np.linalg.norm(r[upper]-desired_center,axis=1))
    center=r[np.flatnonzero(upper)[seed]]
    delta=r-center
    radial=np.linalg.norm(delta[:,[0,2]],axis=1)
    az=np.stack((-delta[:,2],np.zeros(len(r)),delta[:,0]),axis=1)
    az=_unit(az-rn*(az*rn).sum(axis=1,keepdims=True),ru)
    # Gradual artistic transition; zero at the singular center and far crown.
    blend=.82*_smooth(radial/.011)*(1.-_smooth((radial-.032)/.040))*_smooth((r[:,1]-(y_top-.09))/.065)
    rt = _unit(flow - rn*(flow*rn).sum(axis=1, keepdims=True), ru)
    # Blend only the projected direction; do not alter any other parameter.
    rt=_unit(rt*(1.-blend[:,None])+az*blend[:,None],rt)
    # Transfer brush direction in the morphed scalp frame, not world axes.
    tangent = pu*(rt*ru).sum(axis=1, keepdims=True) + pv*(rt*rv).sum(axis=1, keepdims=True)
    tangent = _unit(tangent, pu)
    side = _unit(np.cross(pn, tangent), pv)
    profile = SPEC["styles"].get(style, SPEC["styles"]["short_textured"])
    if length_m is None:
        desired = .5 * (profile["length"][0]+profile["length"][1])
    elif not math.isfinite(length_m) or not LENGTH_MIN_M <= length_m <= LENGTH_MAX_M:
        raise ValueError("Hair length must be in the experimental 0.01–0.30 m range")
    else:
        desired = float(length_m)
    edge_floor = .34 + .31 * _smooth((desired-.06)/.12)
    lengths = desired * (.78 + .44*rand) * (edge_floor+(1.-edge_floor)*binding.edge)
    lengths *= 1.-(1.-profile["front_length_scale"])*f
    path = np.empty((len(cap), POINTS_PER_STRAND, 3), dtype=np.float64)
    path[:, 0] = p
    # Integrate equal nominal arc steps; the longer the hair, the more gravity
    # bends tips downwards. This is a bounded artistic guide, not contact physics.
    step = lengths / (POINTS_PER_STRAND-1)
    down = np.array([0., -1., 0.])
    for j in range(1, POINTS_PER_STRAND):
        q = (j-.5) / (POINTS_PER_STRAND-1)
        distance = lengths * q
        fall = _smooth((distance-.045)/.10)
        brush = _unit(tangent + pn * (.36*(1.-q)+.08), tangent)
        direction = _unit(brush*(1.-fall[:, None]) + down*fall[:, None], brush)
        path[:, j] = path[:, j-1] + direction*step[:, None]
    # Small bounded coherent wind displacement, zero at every root, no state.
    w = np.asarray(wind, dtype=np.float64)
    if w.shape != (3,) or not np.isfinite(w).all():
        raise ValueError("Invalid strand wind")
    # Scale by largest component first to avoid overflow for finite extremes.
    max_w = float(np.max(np.abs(w)))
    if max_w > 0:
        unit_w = w / max_w
        norm_w = float(np.linalg.norm(unit_w))
        w = unit_w * min(max_w, 3. / norm_w)
    u = np.linspace(0., 1., POINTS_PER_STRAND)
    path += w[None, None, :] * (.012 * np.minimum(1., lengths/.08)[:, None, None]) * u[None, :, None]**2
    return path.astype(np.float32), side.astype(np.float32)


def build_scalp_strands(asset, rest, posed, *, style="short_textured", length_m=None,
                        density=None, wind=(0., 0., 0.), binding=None):
    """Interpolate real independent strands from a bounded cap guide lattice.

    Supply rest and final posed body from the same evaluator frame. Reuse the
    immutable binding across frames but regenerate guide points each frame.
    """
    if binding is None:
        b = prepare_scalp_binding(asset, 1.0 if density is None else density)
    else:
        b = binding
        if b.source_positions_id != id(asset["positions"]):
            raise ValueError("Strand binding belongs to a different in-memory asset")
        if density is not None and _strand_count(density) != len(b.strand_ids):
            raise ValueError("Density changed; prepare a new strand binding")
    rest = np.asarray(rest)
    posed = np.asarray(posed)
    if rest.shape != (b.vertex_count, 3) or posed.shape != rest.shape or not np.isfinite(rest).all() or not np.isfinite(posed).all():
        raise ValueError("Invalid posed scalp body")
    guides, sides = _guide_paths(b, rest, posed, style, length_m, wind)
    n = len(b.strand_ids)
    points = np.empty((n, POINTS_PER_STRAND, 3), dtype=np.float32)
    u = np.linspace(0., 1., POINTS_PER_STRAND, dtype=np.float32)
    for start in range(0, n, BATCH_SIZE):
        stop = min(start+BATCH_SIZE, n)
        ids = b.strand_ids[start:stop]
        tri = b.faces[b.root_faces[start:stop]]
        bary = b.barycentric[start:stop]
        segment = np.einsum("ni,nipd->npd", bary, guides[tri], optimize=True)
        side = np.einsum("ni,nid->nd", bary, sides[tri], optimize=True)
        root = segment[:, :1].copy()
        jitter = (.88 + .24*_random(ids, 0x9E3779B9)).astype(np.float32)
        segment = root + (segment-root)*jitter[:, None, None]
        micro = ((.0012*(_random(ids, 0x94D049BB)-.5)).astype(np.float32)
                 [:, None, None] * side[:, None, :]
                 * (u*np.sin(np.pi*u))[None, :, None])
        segment += micro
        # Exactly the barycentric root on the current body, including movement.
        segment[:, 0] = root[:, 0]
        points[start:stop] = segment
    # Actual 50–100 micrometre diameter at shaft base, tapered at free tip.
    radii = (b.radius[:, None] * (1.-.86*u[None, :]**3)).astype(np.float32)
    if not np.isfinite(points).all() or not np.isfinite(radii).all():
        raise ValueError("Invalid interpolated strand")
    return StrandBundle(points, radii, b, len(b.cap))


def _native_arrays(bundle):
    p, r = bundle.positions, bundle.radii
    if (p.ndim != 3 or p.shape[1:] != (POINTS_PER_STRAND, 3) or
            r.shape != p.shape[:2] or not len(p) or len(p) > FULL_COUNT or
            not np.isfinite(p).all() or not np.isfinite(r).all() or np.any(r <= 0)):
        raise ValueError("Invalid native strand bundle")
    # GNM Y-up -> Blender Z-up, vectorized for bounded native API transfers.
    native = np.empty_like(p, dtype=np.float32)
    native[:, :, 0] = p[:, :, 0]
    native[:, :, 1] = -p[:, :, 2]
    native[:, :, 2] = p[:, :, 1]
    return native.reshape(-1), np.ascontiguousarray(r, dtype=np.float32).reshape(-1)


def _update_native_geometry(curves, bundle):
    p, r = _native_arrays(bundle)
    expected = bundle.strand_count * POINTS_PER_STRAND
    if len(curves.curves) != bundle.strand_count or len(curves.points) != expected:
        raise ValueError("Native hair topology changed; rebuild explicitly")
    offsets = np.empty(bundle.strand_count+1, dtype=np.int32)
    curves.curve_offset_data.foreach_get("value", offsets)
    if not np.array_equal(offsets, np.arange(bundle.strand_count+1, dtype=np.int32)*POINTS_PER_STRAND):
        raise ValueError("Native hair curve offsets changed")
    curves.attributes["position"].data.foreach_set("vector", p)
    radii = curves.attributes.get("radius")
    if radii is None:
        radii = curves.attributes.new("radius", "FLOAT", "POINT")
    radii.data.foreach_set("value", r)
    curves.update_tag()


def make_native_hair_object(name, bundle, color="#1b1410"):
    """Build actual Blender Hair Curves, not one object per strand.

    Experimental Cycles-only path; explicit failure on unsupported API.
    No collection/media/file import and no external dependency.
    """
    import bpy

    _native_arrays(bundle)  # validate before creating native resources
    curves = bpy.data.hair_curves.new(name)
    material = obj = None
    try:
        curves.add_curves([POINTS_PER_STRAND]*bundle.strand_count)
        _update_native_geometry(curves, bundle)
        material = bpy.data.materials.new(name+"_material")
        material.use_nodes = True
        nodes, links = material.node_tree.nodes, material.node_tree.links
        nodes.clear()
        output = nodes.new("ShaderNodeOutputMaterial")
        shader = nodes.new("ShaderNodeBsdfHairPrincipled")
        shader.parametrization = "COLOR"
        shader.inputs["Color"].default_value = (*srgb_to_linear(hex_to_rgb(color)), 1.)
        shader.inputs["Roughness"].default_value = .38
        shader.inputs["Radial Roughness"].default_value = .48
        shader.inputs["Random Roughness"].default_value = .12
        links.new(shader.outputs["BSDF"], output.inputs["Surface"])
        curves.materials.append(material)
        obj = bpy.data.objects.new(name, curves)
        bpy.context.collection.objects.link(obj)
        return obj
    except Exception:
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.hair_curves.remove(curves)
        if material is not None and material.users == 0:
            bpy.data.materials.remove(material)
        raise


def update_native_hair_object(obj, bundle):
    """Same-frame native update; mismatch is an error rather than stale hair."""
    _update_native_geometry(obj.data, bundle)


def set_native_hair_color(obj, color):
    material = obj.data.materials[0]
    shader = next((node for node in material.node_tree.nodes if node.type == "BSDF_HAIR_PRINCIPLED"), None)
    if shader is None:
        raise ValueError("Native hair material lacks its Hair BSDF")
    shader.inputs["Color"].default_value = (*srgb_to_linear(hex_to_rgb(color)), 1.)
