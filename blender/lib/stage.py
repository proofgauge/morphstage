from __future__ import annotations

STAGE_LOOK = {
    "clean_studio": {"ground": (0.07, 0.08, 0.10), "rain": 0.0},
    "cathedral": {"ground": (0.12, 0.11, 0.10), "rain": 0.0},
    "candlelit": {"ground": (0.05, 0.035, 0.025), "rain": 0.0},
    "golden_hour": {"ground": (0.16, 0.11, 0.07), "rain": 0.0},
    "rainy_cobblestone": {"ground": (0.06, 0.07, 0.08), "rain": 0.72},
    "moonlit": {"ground": (0.03, 0.035, 0.05), "rain": 0.0},
}

LIGHTING_TO_STAGE = {
    "clean_studio": "clean_studio",
    "studio_highkey": "clean_studio",
    "three_point": "clean_studio",
    "cathedral_glass": "cathedral",
    "caravaggio_candle": "candlelit",
    "golden_hour": "golden_hour",
    "rainy_dusk": "rainy_cobblestone",
    "moonlit_night": "moonlit",
}


def resolve_stage(scene: dict) -> str:
    stage = (scene.get("stage") or {}).get("preset")
    if stage in STAGE_LOOK:
        return stage
    preset = (scene.get("lighting") or {}).get("preset")
    return LIGHTING_TO_STAGE.get(preset, "clean_studio")


def apply_stage_weather(scene: dict) -> dict:
    stage = resolve_stage(scene)
    rain = STAGE_LOOK[stage]["rain"]
    if rain <= 0:
        return scene
    weather = dict(scene.get("weather") or {})
    weather["rain_intensity"] = max(float(weather.get("rain_intensity", 0.0)), rain)
    weather["wetness"] = max(float(weather.get("wetness", 0.0)), 0.35)
    scene = dict(scene)
    scene["weather"] = weather
    return scene
