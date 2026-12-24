"""Photoreal textile surface controls; no new geometry or mapped texture.

The old Blender wet-surface override set all dry fabrics to roughness .74,
added a sharp .02 coat and ignored the authored sheen. This small optical
proxy preserves distinct dry materials and uses the existing wetness
response as deltas (not measured fabric-specific scattering fits).
"""
from __future__ import annotations

import math
from .materials import hex_to_rgb, srgb_linear
from .wardrobe_colors import require_wardrobe_hex

# Absorbency values are inherited from the existing weather.py artistic
# model, not experimental measurements. Optical sheen damping / roughness
# floor are documented visual assumptions.
TEXTILES = {"linen": .85, "wool": .7, "silk": .55, "cotton": .9, "denim": .95}


def fabric_surface_parameters(fabric: str, spec: dict, wetness: float) -> dict:
    if fabric not in TEXTILES:
        raise ValueError("Not a textile surface")
    w = float(wetness)
    if not math.isfinite(w):
        raise ValueError("Wetness must be finite")
    w = min(max(w, 0.), 1.)
    a = TEXTILES[fabric]
    return {
        "roughness": max(.12, float(spec["roughness"]) - .28 * w * a),
        "metalness": 0.0,
        "specular": .2 + .3 * w,
        "sheen": float(spec["sheen"]) * (1. - .6 * w * a),
        "sheen_roughness": .65,
        "coat": .35 * w * a,
        "coat_roughness": .16,
        "darken": .38 * w * a,
    }


def configure_textile_bsdf(bsdf, authored_color: str, darken: bool, fabric: str, spec: dict, wetness: float):
    p = fabric_surface_parameters(fabric, spec, wetness)
    # Direct continuous color attenuation in sRGB channels (before decode),
    # avoids previous per-frame hex quantization. Three.js Color equivalent.
    rgb = hex_to_rgb(require_wardrobe_hex(authored_color, "authored_color"))
    if darken:
        rgb = tuple(c * (1.-p["darken"]) for c in rgb)
    bsdf.inputs["Base Color"].default_value = (*srgb_linear(rgb), 1.)
    bsdf.inputs["Roughness"].default_value = p["roughness"]
    bsdf.inputs["Metallic"].default_value = p["metalness"]
    bsdf.inputs["Specular IOR Level"].default_value = p["specular"]
    bsdf.inputs["Sheen Weight"].default_value = p["sheen"]
    bsdf.inputs["Sheen Roughness"].default_value = p["sheen_roughness"]
    bsdf.inputs["Coat Weight"].default_value = p["coat"]
    bsdf.inputs["Coat Roughness"].default_value = p["coat_roughness"]
    return p
