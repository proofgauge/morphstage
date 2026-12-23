from __future__ import annotations


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    raw = value.lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    r = int(raw[0:2], 16) / 255.0
    g = int(raw[2:4], 16) / 255.0
    b = int(raw[4:6], 16) / 255.0
    return (r, g, b)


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
