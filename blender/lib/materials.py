from __future__ import annotations


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    raw = value.lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    r = int(raw[0:2], 16) / 255.0
    g = int(raw[2:4], 16) / 255.0
    b = int(raw[4:6], 16) / 255.0
    return (r, g, b)


# Weyrich et al. (2006), forehead/cheek mean effective transport
# coefficients in mm^-1, Section 5.2/Table 1. Their inverse is a diffuse
# mean free path; use its wavelength-dependent scale as a Blender artist
# approximation, not a direct fit of Random Walk to a measured subject.
SKIN_TRANSPORT_MM_INV = (0.5508, 0.9791, 1.5497)
SKIN_SCATTER_LENGTH_M = tuple(0.001 / value for value in SKIN_TRANSPORT_MM_INV)
SKIN_SSS_SCALE_M = SKIN_SCATTER_LENGTH_M[0]
SKIN_SSS_RADIUS = tuple(value / SKIN_SSS_SCALE_M for value in SKIN_SCATTER_LENGTH_M)


def srgb_linear(color: tuple[float, float, float]) -> tuple[float, float, float]:
    """sRGB controls into scene-linear channels, as in THREE.Color(hex)."""
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055)**2.4 for c in color)


def configure_photoreal_skin_bsdf(bsdf, color: str) -> None:
    """Change color space and scattering distance only.

    Existing skin roughness, SSS weight, wetness coat, and IOR are not
    retuned here. This callable is deliberately testable without bpy.
    """
    bsdf.inputs["Base Color"].default_value = (*srgb_linear(hex_to_rgb(color)), 1.0)
    radius = bsdf.inputs.get("Subsurface Radius")
    if radius is None:
        raise RuntimeError("Blender does not expose skin subsurface scattering radius")
    scale = bsdf.inputs.get("Subsurface Scale")
    if scale is None:
        # Older Principled versions express radius directly in scene units.
        radius.default_value = SKIN_SCATTER_LENGTH_M
    else:
        radius.default_value = SKIN_SSS_RADIUS
        scale.default_value = SKIN_SSS_SCALE_M


def principled(name: str, color: str, roughness: float, metalness: float = 0.0, subsurface: float = 0.0, clearcoat: float = 0.0):
    import bpy

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    rgb = hex_to_rgb(color)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metalness
    if subsurface > 0:
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = subsurface
        elif "Subsurface" in bsdf.inputs:
            bsdf.inputs["Subsurface"].default_value = subsurface
        if "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.2, 0.1)
    if clearcoat > 0:
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = clearcoat
        elif "Clearcoat" in bsdf.inputs:
            bsdf.inputs["Clearcoat"].default_value = clearcoat
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = 0.08
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def photoreal_skin_material(name: str, color: str, wetness: float):
    from .skin_reflectance import configure_skin_surface, surface_parameters

    parameters = surface_parameters(wetness)
    mat = principled(name, color, parameters["roughness"], 0.0, 0.18)
    bsdf = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    configure_photoreal_skin_bsdf(bsdf, color)
    configure_skin_surface(mat, bsdf, wetness)
    return mat


def update_photoreal_skin_material(mat, color: str, wetness: float) -> None:
    from .skin_reflectance import update_skin_wetness

    bsdf = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    value = (*srgb_linear(hex_to_rgb(color)), 1.0)
    bsdf.inputs["Base Color"].default_value = value
    from .facial_diffuse import DIFFUSE_COLOR_NODE
    diffuse = mat.node_tree.nodes.get(DIFFUSE_COLOR_NODE)
    if diffuse is not None:
        diffuse.outputs[0].default_value = value
    update_skin_wetness(mat, wetness)


def material_for(kind: str, outfit_color: str, skin_hex: str):
    if kind == "skin":
        return principled("MS_Skin", skin_hex, 0.48, 0.0, 0.12)
    if kind == "hair":
        return principled("MS_Hair", "#1b1410", 0.62, 0.04)
    if kind == "shoe":
        return principled("MS_Shoe", "#1a1c20", 0.4, 0.15)
    if kind == "shirt":
        return principled("MS_Shirt", outfit_color, 0.66, 0.02)
    return principled("MS_Cloth", outfit_color, 0.74, 0.03)
