"""Bounded skin reflectance proxy; no measured person texture is bundled."""
from __future__ import annotations

import math

import numpy as np

# Weyrich et al., SIGGRAPH 2006, Fig. 15, approximate regional mean estimates
# from the plot (Beckmann m, Torrance-Sparrow rho_s with Eq. 12 normalization).
CHEEK = (0.272, 0.234)
FOREHEAD = (0.267, 0.267)
NOSE = (0.234, 0.304)
SKIN_IOR = 1.38
WATER_IOR = 1.333
WATER_COAT_ROUGHNESS = 0.18
MICRO_BUMP_DISTANCE_M = 20e-6
MICRO_BUMP_SCALE_PER_M = 1200.0
MICRO_BUMP_STRENGTH = 0.45
REFLECTANCE_ATTR = "MS_SkinReflectance"
REST_ATTR = "MS_SkinRestMeters"
WETNESS_NODE = "MS_SkinWetness"


def beckmann_to_ggx_roughness(m: float) -> float:
    """Match normalized NDF half-width, not the whole lobe/BRDF."""
    if not math.isfinite(m) or not 0.0 < m < 1.0:
        raise ValueError("Beckmann roughness must be finite and between zero and one")
    lo, hi = 0.0, math.pi / 2.0
    for _ in range(48):
        a = (lo + hi) * 0.5
        ratio = math.exp(-(math.tan(a) / m) ** 2) / math.cos(a) ** 4
        if ratio > 0.5:
            lo = a
        else:
            hi = a
    a = (lo + hi) * 0.5
    alpha2 = math.sin(a) ** 2 / (math.sqrt(2.0) - math.cos(a) ** 2)
    # Principled / Three perceptual roughness squares to GGX alpha.
    return alpha2 ** 0.25


def _optics(pair: tuple[float, float]) -> tuple[float, float]:
    m, rho = pair
    # Their Eq.12 uses rho/pi, standard microfacet uses 1/(4*pi).
    # Blender IOR Level .5 means unscaled Fresnel; .5*(4*rho) is
    # a normal-incidence scale proxy, not a full fitted GGX model.
    return beckmann_to_ggx_roughness(m), min(1.0, 2.0 * rho)


DRY_CHEEK = _optics(CHEEK)
DRY_FOREHEAD = _optics(FOREHEAD)
DRY_NOSE = _optics(NOSE)


def clamp_wetness(w: float) -> float:
    w = float(w)
    if not math.isfinite(w):
        raise ValueError("Skin wetness must be finite")
    return min(1.0, max(0.0, w))


def dry_skin_attributes(positions: np.ndarray, head_skin: np.ndarray) -> np.ndarray:
    """Per-vertex (GGX perceptual roughness, IOR Level, 0) on neutral GNM.

    The sources are the original meter-space topology and the official skin/head
    mask. The soft nasal/forehead regions are proxies located on the neutral
    template, not measured per-person maps or painted color. Other skin uses
    cheek reflectance as an explicitly uncalibrated body approximation.
    """
    p = np.asarray(positions, dtype=np.float32)
    head = np.asarray(head_skin, dtype=bool)
    if p.ndim != 2 or p.shape[1] != 3 or head.shape != (len(p),) or not np.isfinite(p).all():
        raise ValueError("Skin attributes need finite neutral positions and a vertex mask")
    # GNM Y-up, +Z face. Eye centers are near Y=1.604, Z=.124;
    # the neutral nose tip is near (0,1.570,.160). Soft supports avoid seams.
    def zone(center, scale):
        delta = (p - np.asarray(center, np.float32)) / np.asarray(scale, np.float32)
        return np.exp(-0.5 * np.sum(delta * delta, axis=1)) * head

    nose = zone((0.0, 1.570, 0.156), (0.019, 0.025, 0.022))
    forehead = zone((0.0, 1.642, 0.130), (0.051, 0.031, 0.027)) * (1.0 - nose)
    values = np.zeros_like(p)
    base = np.asarray(DRY_CHEEK, np.float32)
    values[:, :2] = (
        base + nose[:, None] * (np.asarray(DRY_NOSE, np.float32) - base)
        + forehead[:, None] * (np.asarray(DRY_FOREHEAD, np.float32) - base)
    )
    return values


def surface_parameters(wetness: float) -> dict[str, float]:
    """Uniform fallback/Studio proxy and scalar film controls."""
    w = clamp_wetness(wetness)
    return {
        "roughness": DRY_CHEEK[0] * (1.0 - 0.25 * w),
        "ior": SKIN_IOR,
        "ior_level": DRY_CHEEK[1],
        "coat_weight": 0.8 * w,
        "coat_roughness": WATER_COAT_ROUGHNESS,
        "coat_ior": WATER_IOR,
        "bump_strength": MICRO_BUMP_STRENGTH * (1.0 - 0.6 * w),
    }


def bind_skin_attributes(mesh, asset: dict) -> None:
    """Set immutable point attributes once; animated vertex writes leave them intact."""
    p = asset["positions"]
    head = asset["masks"]["head"] & asset["masks"]["skin"]
    for name, value in ((REFLECTANCE_ATTR, dry_skin_attributes(p, head)), (REST_ATTR, p)):
        attr = mesh.attributes.new(name=name, type="FLOAT_VECTOR", domain="POINT")
        attr.data.foreach_set("vector", np.ascontiguousarray(value, dtype=np.float32).ravel())


def configure_skin_surface(mat, bsdf, wetness: float) -> None:
    """Use one bounded film control for roughness, water coat and micro normals."""
    value = surface_parameters(wetness)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf.inputs["IOR"].default_value = value["ior"]

    def socket(*names):
        for name in names:
            found = bsdf.inputs.get(name)
            if found is not None:
                return found
        raise RuntimeError(f"Skin Principled socket not available: {names}")

    specular = socket("Specular IOR Level", "Specular")
    coat_weight = socket("Coat Weight", "Clearcoat")
    coat_roughness = socket("Coat Roughness", "Clearcoat Roughness")
    coat_roughness.default_value = value["coat_roughness"]
    coat_ior = bsdf.inputs.get("Coat IOR")
    if coat_ior is not None:
        coat_ior.default_value = value["coat_ior"]

    wet = nodes.new("ShaderNodeValue")
    wet.name = WETNESS_NODE
    wet.outputs[0].default_value = clamp_wetness(wetness)

    optics = nodes.new("ShaderNodeAttribute")
    optics.attribute_name = REFLECTANCE_ATTR
    separate = nodes.new("ShaderNodeSeparateXYZ")
    links.new(optics.outputs["Vector"], separate.inputs[0])
    links.new(separate.outputs["Y"], specular)

    def wet_affine(slope: float, intercept: float):
        node = nodes.new("ShaderNodeMath")
        node.operation = "MULTIPLY_ADD"
        links.new(wet.outputs[0], node.inputs[0])
        node.inputs[1].default_value = slope
        node.inputs[2].default_value = intercept
        return node.outputs[0]

    rough = nodes.new("ShaderNodeMath")
    rough.operation = "MULTIPLY"
    links.new(separate.outputs["X"], rough.inputs[0])
    links.new(wet_affine(-0.25, 1.0), rough.inputs[1])
    links.new(rough.outputs[0], bsdf.inputs["Roughness"])
    links.new(wet_affine(0.8, 0.0), coat_weight)

    rest = nodes.new("ShaderNodeAttribute")
    rest.attribute_name = REST_ATTR
    noise = nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "3D"
    noise.inputs["Scale"].default_value = MICRO_BUMP_SCALE_PER_M
    noise.inputs["Detail"].default_value = 1.0
    links.new(rest.outputs["Vector"], noise.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = MICRO_BUMP_DISTANCE_M
    links.new(wet_affine(-0.6 * MICRO_BUMP_STRENGTH, MICRO_BUMP_STRENGTH), bump.inputs["Strength"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # Leave Coat Normal unlinked: the modeled water film follows the macro
    # surface rather than every dry micro furrow. No geometry displacement.


def update_skin_wetness(mat, wetness: float) -> None:
    mat.node_tree.nodes[WETNESS_NODE].outputs[0].default_value = clamp_wetness(wetness)
