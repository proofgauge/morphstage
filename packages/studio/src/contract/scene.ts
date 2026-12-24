import {
  CLIPS,
  LIGHTING_PRESETS,
  LOOKS,
  MORPH_DEFAULTS,
  OUTFITS,
  canonicalLook,
  normalizeMorphs,
  resolveSkinHex,
  type ClipId,
  type LightingPreset,
  type LookId,
  type MorphState,
  type OutfitId,
} from '../humanoid/morphs';
import { lightingForPreset, resolveLighting, type LightingState, type SunState } from '../lighting/rig';
import { DEFAULT_GAIT, DEFAULT_POSTURE, type GaitState, type JointOverrides, type PostureState } from '../motion/engine';
import { DEFAULT_LIFE, type LifeState } from '../motion/life';
import type { GuideId } from '../scene/CompositionGuide';
import type { WardrobeState } from '../wardrobe/build';
import { checkWardrobeColors } from '../wardrobe/colorContract';
import type { WeatherState, WindState } from '../weather/fx';
import { inheritHairFields, resolveHairControls, validateHairRender, type HairDetail } from './hairControls';
import { inheritFacialFields, resolveFacialControls, validateFacialRender, type FacialControlFields } from './facialControls';

export interface CameraKey {
  t: number;
  orbit_deg: number;
  elevation_deg: number;
  distance: number;
}

export interface MorphKey {
  t: number;
  morphs: MorphState;
}

export interface PoseKey {
  t: number;
  root?: [number, number, number];
  support?: string;
  joints?: JointOverrides;
}

export interface SceneDocument {
  schema: 'morphstage.scene.v1';
  name?: string;
  look?: LookId;
  character: FacialControlFields & {
    morphs: MorphState;
    outfit: OutfitId;
    outfit_color: string;
    skin: string;
    skin_hex?: string;
    look?: LookId;
    hair?: string;
    hair_color?: string;
    hair_density?: number;
    hair_present?: boolean;
    hair_detail?: HairDetail;
    hair_length_m?: number;
    beard?: string;
    beard_color?: string;
    beard_density?: number;
    eye_color?: string;
    wardrobe?: Partial<WardrobeState>;
    posture?: Partial<PostureState>;
    gait?: Partial<GaitState>;
    pose?: JointOverrides;
    id?: string;
    placement?: { x?: number; z?: number; yaw_deg?: number };
  };
  characters?: SceneDocument['character'][];
  camera: {
    focal_mm: number;
    fstop: number;
    dof: boolean;
    focus: number;
    move: CameraKey[];
  };
  lighting: LightingState;
  animation: {
    clip: ClipId;
    fps: number;
    duration: number;
    morph_keys?: MorphKey[];
    pose_keys?: PoseKey[];
    sequence?: { clip: string; duration: number; blend?: number }[];
    motion_source?: string | null;
    audio?: string | null;
    lip_sync?: boolean;
    life?: Partial<LifeState>;
  };
  render: {
    engine: 'cycles' | 'eevee';
    device: 'CPU' | 'GPU';
    samples: number;
    width: number;
    height: number;
    format: 'mp4' | 'png_seq' | 'glb' | 'fbx';
    look?: LookId;
    export_passes?: boolean;
  };
  stage?: {
    preset?: string;
    presentation?: 'normal' | 'shadow_only' | 'silhouette';
    background?: string | null;
    match_background?: boolean;
    light_wrap?: number;
  };
  composition?: { guide?: GuideId; visible?: boolean };
  wind?: Partial<WindState>;
  weather?: Partial<WeatherState>;
}

export const DEFAULT_SCENE: SceneDocument = {
  schema: 'morphstage.scene.v1',
  name: 'Studio turntable',
  look: 'photoreal',
  character: {
    morphs: { ...MORPH_DEFAULTS },
    outfit: 'casual_tee_jeans',
    outfit_color: '#3d5a80',
    skin: 'medium',
    hair: 'short_textured',
    hair_color: '#1b1410',
    beard: 'none',
    beard_color: '#1b1410',
    eye_color: '#3d5c4a',
    posture: { ...DEFAULT_POSTURE },
    gait: { ...DEFAULT_GAIT },
  },
  camera: {
    focal_mm: 50,
    fstop: 2.8,
    dof: false,
    focus: 3.2,
    move: [
      { t: 0, orbit_deg: 18, elevation_deg: 6, distance: 4.5 },
      { t: 4, orbit_deg: 378, elevation_deg: 6, distance: 4.5 },
    ],
  },
  lighting: lightingForPreset('three_point', 0.6),
  animation: {
    clip: 'turntable',
    fps: 24,
    duration: 4,
  },
  render: {
    engine: 'cycles',
    device: 'CPU',
    samples: 64,
    width: 1280,
    height: 720,
    format: 'mp4',
  },
  wind: { direction_deg: 40, strength: 0, gust: 0.25, turbulence: 0.2 },
  weather: { rain_intensity: 0, wetness: 0, wetness_rate: 0.18 },
};

function isOutfit(value: unknown): value is OutfitId {
  return typeof value === 'string' && (OUTFITS as readonly string[]).includes(value);
}
function isLighting(value: unknown): value is LightingPreset {
  return typeof value === 'string' && (LIGHTING_PRESETS as readonly string[]).includes(value);
}
function isClip(value: unknown): value is ClipId {
  return typeof value === 'string' && (CLIPS as readonly string[]).includes(value);
}

// Keep the UI's core numeric inputs inside the shared v1 schema's bounds.
function finiteWithin(
  value: unknown, fallback: number, path: string, min: number, max: number, integer = false,
): number {
  if (value === undefined || value === null) return fallback;
  if (typeof value !== 'number' || !Number.isFinite(value) ||
      value < min || value > max || (integer && !Number.isInteger(value))) {
    throw new Error(`Invalid scene number: ${path}`);
  }
  return value;
}

function checkedKeyNumber(value: unknown, path: string, min: number, max: number): number {
  if (value === null || value === undefined) throw new Error(`Missing scene number: ${path}`);
  return finiteWithin(value, 0, path, min, max);
}

function checkedCameraKeys(keys: CameraKey[] | undefined): CameraKey[] {
  if (!Array.isArray(keys) || keys.length === 0) return DEFAULT_SCENE.camera.move;
  return keys.map((key, index) => {
    if (!key || typeof key !== 'object') throw new Error(`Invalid camera.move[${index}]`);
    const path = `camera.move[${index}]`;
    return {
      t: checkedKeyNumber(key.t, `${path}.t`, 0, Number.POSITIVE_INFINITY),
      orbit_deg: checkedKeyNumber(key.orbit_deg, `${path}.orbit_deg`, Number.NEGATIVE_INFINITY, Number.POSITIVE_INFINITY),
      elevation_deg: checkedKeyNumber(key.elevation_deg, `${path}.elevation_deg`, -80, 80),
      distance: checkedKeyNumber(key.distance, `${path}.distance`, 0.4, 30),
    };
  });
}

export function parseScene(raw: unknown): SceneDocument {
  if (!raw || typeof raw !== 'object') throw new Error('Scene JSON must be an object');
  const data = raw as Partial<SceneDocument>;
  if (data.schema !== 'morphstage.scene.v1') throw new Error('Unsupported schema; expected morphstage.scene.v1');
  const character = data.character ?? DEFAULT_SCENE.character;
  checkWardrobeColors(character, 'character');
  const camera = data.camera ?? DEFAULT_SCENE.camera;
  const lighting = data.lighting ?? DEFAULT_SCENE.lighting;
  const animation = data.animation ?? DEFAULT_SCENE.animation;
  const render = data.render ?? DEFAULT_SCENE.render;
  const outfit = isOutfit(character.outfit) ? character.outfit : DEFAULT_SCENE.character.outfit;
  const preset = isLighting(lighting.preset) ? lighting.preset : DEFAULT_SCENE.lighting.preset;
  const clip = isClip(animation.clip) ? animation.clip : DEFAULT_SCENE.animation.clip;
  const look = canonicalLook(data.look ?? character.look ?? render.look);
  const groomRender={engine:render.engine==='eevee'?'eevee':'cycles',format:render.format??'mp4'};
  validateHairRender(resolveHairControls(character),groomRender);
  validateFacialRender(resolveFacialControls(character),groomRender);
  if(data.characters!==undefined&&(!Array.isArray(data.characters)||data.characters.length<1||data.characters.length>8
      ||data.characters.some(member=>member===null||typeof member!=='object'||Array.isArray(member))))
    throw new Error('characters must be an array of 1–8 objects');
  data.characters?.forEach((member, i) => checkWardrobeColors(member, `characters[${i}]`));
  const parsedCast=data.characters?.map(member=>{
    // New optional hair controls inherit the primary actor just as offline.
    // Explicit legacy mode removes an inherited native-only length.
    const merged={...DEFAULT_SCENE.character,...member,
      ...inheritFacialFields(character,member),
      ...inheritHairFields(character,member),
      morphs:normalizeMorphs(member.morphs)};
    // Do not hide malformed explicit values by using nullish inheritance.
    for(const key of ['hair_density','hair_present','hair_detail','hair_length_m'] as const)
      if(Object.prototype.hasOwnProperty.call(member,key)&&member[key]===null) throw new Error(key+' cannot be null');
    validateHairRender(resolveHairControls(merged),groomRender);
    validateFacialRender(resolveFacialControls(merged),groomRender);
    // Keep optional cast fields authored rather than baking inherited facial
    // values into the saved member; primary edits can still be inherited.
    return {...merged,...inheritFacialFields({},member),...inheritHairFields({},member)};
  });
  return {
    schema: 'morphstage.scene.v1',
    name: typeof data.name === 'string' ? data.name : undefined,
    look,
    character: {
      morphs: normalizeMorphs(character.morphs),
      outfit,
      outfit_color: character.outfit_color || DEFAULT_SCENE.character.outfit_color,
      skin: character.skin || DEFAULT_SCENE.character.skin,
      skin_hex: character.skin_hex,
      look,
      hair: character.hair ?? 'short_textured',
      hair_color: character.hair_color ?? '#1b1410',
      hair_density: character.hair_density ?? 1,
      hair_present: character.hair_present,
      hair_detail: character.hair_detail,
      hair_length_m: character.hair_length_m,
      ...inheritFacialFields({},character),
      beard: character.beard ?? 'none',
      beard_color: character.beard_color ?? character.hair_color ?? '#1b1410',
      beard_density: character.beard_density ?? 0.7,
      eye_color: character.eye_color ?? '#3d5c4a',
      wardrobe: character.wardrobe,
      posture: { ...DEFAULT_POSTURE, ...(character.posture ?? {}) },
      gait: { ...DEFAULT_GAIT, ...(character.gait ?? {}) },
      pose: character.pose,
      id: character.id,
      placement: character.placement,
    },
    camera: {
      focal_mm: finiteWithin(camera.focal_mm, DEFAULT_SCENE.camera.focal_mm, 'camera.focal_mm', 12, 200),
      fstop: finiteWithin(camera.fstop, DEFAULT_SCENE.camera.fstop, 'camera.fstop', 0.7, 32),
      dof: Boolean(camera.dof),
      focus: finiteWithin(camera.focus, DEFAULT_SCENE.camera.focus, 'camera.focus', 0.2, 40),
      move: checkedCameraKeys(camera.move),
    },
    lighting: resolveLighting(lighting as Partial<LightingState>, preset),
    animation: {
      clip,
      fps: finiteWithin(animation.fps, 24, 'animation.fps', 1, 120, true),
      duration: finiteWithin(animation.duration, 4, 'animation.duration', 0.1, 120),
      morph_keys: animation.morph_keys?.map((key, index) => ({
        t: checkedKeyNumber(key.t, `animation.morph_keys[${index}].t`, 0, Number.POSITIVE_INFINITY),
        morphs: normalizeMorphs(key.morphs),
      })),
      pose_keys: animation.pose_keys,
      sequence: animation.sequence,
      motion_source: animation.motion_source,
      audio: animation.audio ?? null,
      lip_sync: animation.lip_sync ?? Boolean(animation.audio),
      life: { ...DEFAULT_LIFE, ...(animation.life ?? {}) },
    },
    render: {
      engine: render.engine === 'eevee' ? 'eevee' : 'cycles',
      device: render.device === 'GPU' ? 'GPU' : 'CPU',
      samples: finiteWithin(render.samples, 64, 'render.samples', 1, 4096, true),
      width: finiteWithin(render.width, 1280, 'render.width', 16, 7680, true),
      height: finiteWithin(render.height, 720, 'render.height', 16, 4320, true),
      format: render.format ?? 'mp4',
      look,
      export_passes: Boolean(render.export_passes),
    },
    wind: data.wind ?? DEFAULT_SCENE.wind,
    weather: data.weather ?? DEFAULT_SCENE.weather,
    stage: {
      preset: data.stage?.preset,
      presentation: data.stage?.presentation === 'shadow_only' || data.stage?.presentation === 'silhouette' ? data.stage.presentation : 'normal',
      background: data.stage?.background ?? null,
      match_background: data.stage?.match_background ?? Boolean(data.stage?.background),
      light_wrap: data.stage?.light_wrap ?? 0.35,
    },
    composition: data.composition ?? { guide: 'none', visible: false },
    characters: parsedCast,
  };
}

export function castOf(scene: SceneDocument): SceneDocument['character'][] {
  if (scene.characters && scene.characters.length > 0) return scene.characters;
  return [scene.character];
}

export function sceneSkinHex(scene: SceneDocument): string {
  return resolveSkinHex(scene.character.skin, scene.character.skin_hex);
}

export function sampleCamera(keys: CameraKey[], time: number): CameraKey {
  if (keys.length === 1) return keys[0];
  const sorted = [...keys].sort((a, b) => a.t - b.t);
  if (time <= sorted[0].t) return sorted[0];
  if (time >= sorted[sorted.length - 1].t) return sorted[sorted.length - 1];
  for (let i = 0; i < sorted.length - 1; i += 1) {
    const a = sorted[i];
    const b = sorted[i + 1];
    if (time >= a.t && time <= b.t) {
      const u = (time - a.t) / Math.max(1e-6, b.t - a.t);
      return {
        t: time,
        orbit_deg: a.orbit_deg + (b.orbit_deg - a.orbit_deg) * u,
        elevation_deg: a.elevation_deg + (b.elevation_deg - a.elevation_deg) * u,
        distance: a.distance + (b.distance - a.distance) * u,
      };
    }
  }
  return sorted[sorted.length - 1];
}

export function sampleMorphs(base: MorphState, keys: MorphKey[] | undefined, time: number): MorphState {
  if (!keys || keys.length === 0) return base;
  const sorted = [...keys].sort((a, b) => a.t - b.t);
  if (time <= sorted[0].t) return sorted[0].morphs;
  if (time >= sorted[sorted.length - 1].t) return sorted[sorted.length - 1].morphs;
  for (let i = 0; i < sorted.length - 1; i += 1) {
    const a = sorted[i];
    const b = sorted[i + 1];
    if (time >= a.t && time <= b.t) {
      const u = (time - a.t) / Math.max(1e-6, b.t - a.t);
      const next = { ...a.morphs };
      (Object.keys(next) as (keyof MorphState)[]).forEach((name) => {
        next[name] = a.morphs[name] + (b.morphs[name] - a.morphs[name]) * u;
      });
      return next;
    }
  }
  return base;
}

export function focalToFov(focalMm: number, sensorHeight = 24): number {
  return (2 * Math.atan(sensorHeight / 2 / focalMm) * 180) / Math.PI;
}

export { LOOKS };
export type { LightingState, SunState };
