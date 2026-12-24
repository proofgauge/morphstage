"""Explicit opt-in scalp controls; old scene defaults stay on legacy cards."""
from __future__ import annotations

import math
from .hair_groom import SPEC

SCALP_FIELDS = ("hair", "hair_color", "hair_density", "hair_present", "hair_detail", "hair_length_m")


def resolve_hair_controls(character: dict) -> dict:
    detail=character.get("hair_detail","legacy")
    present=character.get("hair_present",True)
    density=character.get("hair_density",1.)
    if detail not in ("legacy",SPEC["native"]["detail"]):
        raise ValueError("hair_detail must be legacy or native_strands")
    if type(present) is not bool:
        raise ValueError("hair_present must be a boolean")
    if type(density) not in (int,float) or not math.isfinite(density) or not 0.<=density<=1.:
        raise ValueError("hair_density must be a finite number in [0,1]")
    length=None
    if "hair_length_m" in character:
        length=character["hair_length_m"]
        if (type(length) not in (int,float) or not math.isfinite(length)
                or not SPEC["native"]["length_min_m"]<=length<=SPEC["native"]["length_max_m"]):
            raise ValueError("hair_length_m must be a finite 0.01–0.30 metre length")
        if detail=="legacy":
            raise ValueError("hair_length_m requires native_strands detail")
    return {"detail":detail,"present":present,"density":float(density),"length_m":length}


def validate_hair_render(controls: dict, render: dict):
    if (controls["present"] and controls["detail"]==SPEC["native"]["detail"]
            and (render.get("engine")!="cycles" or render.get("format") not in ("mp4","png_seq"))):
        raise ValueError("native_strands requires offline Cycles PNG sequence or MP4 rendering; GLB/FBX and Eevee do not include it")


def native_strand_count(controls: dict) -> int:
    if not controls["present"] or controls["detail"]!=SPEC["native"]["detail"]:
        return 0
    return int(math.floor(SPEC["native"]["count"]*max(SPEC["density_floor"],controls["density"])+.5))


def nominal_hair_length(controls: dict, style: str) -> float:
    if controls["length_m"] is not None:
        return float(controls["length_m"])
    profile = SPEC["styles"].get(style, SPEC["styles"]["short_textured"])
    return .5*(profile["length"][0]+profile["length"][1])
