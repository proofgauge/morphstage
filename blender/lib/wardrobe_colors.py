"""Validate only the authored wardrobe palette, before resolving material defaults."""
from __future__ import annotations

import re

_HEX = re.compile(r"#(?:[a-fA-F0-9]{3}|[a-fA-F0-9]{6})")
_FIELDS = ("primary", "secondary", "trim", "accessory_color", "gem_color", "leather_color")


def require_wardrobe_hex(value, path: str) -> str:
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        raise ValueError(f"{path} must be #RGB or #RRGGBB")
    return value


def check_wardrobe_colors(actor: dict, path: str) -> None:
    if "outfit_color" in actor:
        require_wardrobe_hex(actor["outfit_color"], f"{path}.outfit_color")
    if "wardrobe" not in actor:
        return
    values = actor["wardrobe"]
    if not isinstance(values, dict):
        raise ValueError(f"{path}.wardrobe must be an object")
    for key in _FIELDS:
        if key in values:
            require_wardrobe_hex(values[key], f"{path}.wardrobe.{key}")
