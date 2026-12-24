import type { LightingPreset } from '../humanoid/morphs';

export interface SunState {
  azimuth_deg: number;
  elevation_deg: number;
  intensity: number;
  temperature_k: number;
  /** Blender Cycles photoreal soft_daylight only; Studio preview rejects this option. */
  angular_diameter_deg?: number;
}

export interface LightingState {
  preset: LightingPreset;
  hdri: string | null;
  hdri_strength: number;
  sun: SunState;
  exposure: number;
  shadow_lift: number;
  contrast_ratio: number;
}

export const PRESET_LIGHTING: Record<
  LightingPreset,
  { sun: SunState; exposure: number; shadow_lift: number; contrast_ratio: number; background: string }
> = {
  three_point: {
    sun: { azimuth_deg: 42, elevation_deg: 48, intensity: 1, temperature_k: 5400 },
    exposure: 0,
    shadow_lift: 0.1,
    contrast_ratio: 4,
    background: '#0c0e12',
  },
  dramatic_rim: {
    sun: { azimuth_deg: 198, elevation_deg: 22, intensity: 1.35, temperature_k: 4300 },
    exposure: -0.25,
    shadow_lift: 0.05,
    contrast_ratio: 8,
    background: '#07080c',
  },
  soft_daylight: {
    sun: { azimuth_deg: 48, elevation_deg: 52, intensity: 1.15, temperature_k: 5800 },
    exposure: 0.08,
    shadow_lift: 0.14,
    contrast_ratio: 3,
    background: '#8aa0b8',
  },
  studio_highkey: {
    sun: { azimuth_deg: 28, elevation_deg: 40, intensity: 1.2, temperature_k: 5600 },
    exposure: 0.35,
    shadow_lift: 0.38,
    contrast_ratio: 2,
    background: '#c5c8ce',
  },
  clean_studio: {
    sun: { azimuth_deg: 32, elevation_deg: 44, intensity: 1.1, temperature_k: 5600 },
    exposure: 0.12,
    shadow_lift: 0.22,
    contrast_ratio: 2.6,
    background: '#2a2e36',
  },
  cathedral_glass: {
    sun: { azimuth_deg: 180, elevation_deg: 36, intensity: 1.25, temperature_k: 6800 },
    exposure: 0.04,
    shadow_lift: 0.12,
    contrast_ratio: 5,
    background: '#12141c',
  },
  caravaggio_candle: {
    sun: { azimuth_deg: 58, elevation_deg: 38, intensity: 1.55, temperature_k: 2100 },
    exposure: -0.35,
    shadow_lift: 0.07,
    contrast_ratio: 10,
    background: '#0a0706',
  },
  golden_hour: {
    sun: { azimuth_deg: 112, elevation_deg: 12, intensity: 1.45, temperature_k: 3200 },
    exposure: 0.12,
    shadow_lift: 0.11,
    contrast_ratio: 5.5,
    background: '#3a2418',
  },
  rainy_dusk: {
    sun: { azimuth_deg: 248, elevation_deg: 9, intensity: 0.72, temperature_k: 7600 },
    exposure: -0.18,
    shadow_lift: 0.2,
    contrast_ratio: 4.2,
    background: '#151a22',
  },
  moonlit_night: {
    sun: { azimuth_deg: 142, elevation_deg: 34, intensity: 0.92, temperature_k: 8200 },
    exposure: 0.28,
    shadow_lift: 0.3,
    contrast_ratio: 6.5,
    background: '#050814',
  },
};

export function kelvinRgb(kelvin: number): [number, number, number] {
  const temp = Math.max(1000, Math.min(12000, kelvin)) / 100;
  let red: number;
  let green: number;
  let blue: number;
  if (temp <= 66) {
    red = 255;
    green = 99.4708025861 * Math.log(temp) - 161.1195681661;
    blue = temp <= 19 ? 0 : 138.5177312231 * Math.log(temp - 10) - 305.0447927307;
  } else {
    red = 329.698727446 * (temp - 60) ** -0.1332047592;
    green = 288.1221695283 * (temp - 60) ** -0.0755148492;
    blue = 255;
  }
  const clamp = (v: number) => Math.max(0, Math.min(255, v)) / 255;
  return [clamp(red), clamp(green), clamp(blue)];
}

export function kelvinHex(kelvin: number): string {
  const [r, g, b] = kelvinRgb(kelvin);
  const hex = (v: number) => Math.round(v * 255).toString(16).padStart(2, '0');
  return `#${hex(r)}${hex(g)}${hex(b)}`;
}

export function sunPosition(sun: SunState, distance = 6): [number, number, number] {
  const az = (sun.azimuth_deg * Math.PI) / 180;
  const el = (Math.max(0, Math.min(90, sun.elevation_deg)) * Math.PI) / 180;
  return [Math.sin(az) * Math.cos(el) * distance, Math.sin(el) * distance + 0.4, Math.cos(az) * Math.cos(el) * distance];
}

export function resolveLighting(input: Partial<LightingState> | undefined, preset: LightingPreset): LightingState {
  // Three.js directionalLight has no equivalent finite sun angular diameter.
  // Refuse an explicitly authored Blender-only setting instead of silently ignoring it.
  if (input?.sun && Object.prototype.hasOwnProperty.call(input.sun, 'angular_diameter_deg')) {
    throw new Error('lighting.sun.angular_diameter_deg is Blender Cycles-only; Studio preview does not support it (Blender専用・Studio非対応).');
  }
  const base = PRESET_LIGHTING[preset] ?? PRESET_LIGHTING.three_point;
  return {
    preset,
    hdri: input?.hdri ?? null,
    hdri_strength: input?.hdri_strength ?? 0.6,
    sun: { ...base.sun, ...(input?.sun ?? {}) },
    exposure: input?.exposure ?? base.exposure,
    shadow_lift: input?.shadow_lift ?? base.shadow_lift,
    contrast_ratio: input?.contrast_ratio ?? base.contrast_ratio,
  };
}

export function lightingForPreset(preset: LightingPreset, hdriStrength = 0.6): LightingState {
  return resolveLighting({ hdri_strength: hdriStrength }, preset);
}

export const LIGHTING_LABELS: Record<LightingPreset, { en: string; ja: string }> = {
  three_point: { en: 'Three point', ja: '三点照明' },
  dramatic_rim: { en: 'Dramatic rim', ja: 'ドラマチックリム' },
  soft_daylight: { en: 'Soft daylight', ja: '柔らかい昼光' },
  studio_highkey: { en: 'Studio high-key', ja: 'ハイキー' },
  clean_studio: { en: 'Clean studio', ja: 'クリーンスタジオ' },
  cathedral_glass: { en: 'Cathedral glass', ja: '大聖堂のステンドグラス' },
  caravaggio_candle: { en: 'Caravaggio candle', ja: 'カラヴァッジョの蝋燭' },
  golden_hour: { en: 'Golden hour', ja: 'ゴールデンアワー' },
  rainy_dusk: { en: 'Rainy dusk', ja: '雨の夕暮れ' },
  moonlit_night: { en: 'Moonlit night', ja: '月明かりの夜' },
};
