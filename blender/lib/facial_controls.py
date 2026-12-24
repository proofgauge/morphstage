"""Strict opt-in facial-groom scene contract, shared with Studio."""
from __future__ import annotations

import json
import math
from pathlib import Path
import re

SPEC = json.loads((Path(__file__).resolve().parents[2] / 'schema' / 'facial-groom-profiles.json').read_text())
REGIONS = tuple(SPEC['regions'])
FIELDS = ('facial_groom_detail', *(f'facial_{r}' for r in REGIONS))


def resolve_facial_controls(character: dict) -> dict:
    detail = character.get('facial_groom_detail', 'legacy')
    if detail not in ('legacy', 'native_strands'):
        raise ValueError('facial_groom_detail must be legacy or native_strands')
    regions = {}
    for region in REGIONS:
        key = f'facial_{region}'
        value = character.get(key, {})
        if type(value) is not dict:
            raise ValueError(f'{key} must be an object')
        if value.keys() - {'present', 'density', 'length_m', 'color'}:
            raise ValueError(f'{key} has unsupported fields')
        profile = SPEC['regions'][region]
        present = value.get('present', SPEC['default_present'])
        density = value.get('density', SPEC['default_density'])
        length = value.get('length_m', profile['length'])
        color = value.get('color', SPEC['default_color'])
        if type(present) is not bool:
            raise ValueError(f'{key}.present must be a boolean')
        if type(density) not in (float, int) or not math.isfinite(density) or not 0 <= density <= 1:
            raise ValueError(f'{key}.density must be a finite number in [0,1]')
        if type(length) not in (float, int) or not math.isfinite(length) or not profile['minimum'] <= length <= profile['maximum']:
            raise ValueError(f'{key}.length_m outside facial region length range')
        if type(color) is not str or re.fullmatch(r'#[0-9a-fA-F]{6}', color) is None:
            raise ValueError(f'{key}.color must be #rrggbb')
        regions[region] = dict(present=present, density=float(density), length_m=float(length), color=color.lower())
    return dict(detail=detail, regions=regions)


def facial_active(controls: dict, region: str) -> bool:
    value = controls['regions'][region]
    return controls['detail'] == 'native_strands' and value['present'] and value['density'] > 0


def validate_facial_render(controls: dict, render: dict):
    if any(facial_active(controls, r) for r in REGIONS) and (render.get('engine') != 'cycles' or render.get('format') not in ('mp4', 'png_seq')):
        raise ValueError('Native facial groom requests require offline Cycles PNG sequence or MP4; Studio is preview only, GLB is body-only')
