import { PRESET_DEFAULTS, WARDROBE_DEFAULTS, METALS, HEM_TRIM_EXCLUDED_PRESETS } from '../humanoid/morphs';
import type { GnmAsset } from '../gnm/load';
import { linearBlendSkin } from '../gnm/lbs';
import { businessTopFaces } from './businessSleeve';
import { sportPatternFaces } from './sportPattern';
import { fitSportCollar } from './sportCollar';
import { fitSportWaistEase } from './sportWaistEase';
import { buildChitonLower, CHITON_LOWER_SPEC } from './chitonLower';

export type ModestyMode = 'classical' | 'youtube_safe';

export const UNCLAD_PRESETS = ['none', 'anatomical_figure'] as const;
export const CLASSICAL_DRAPES = [
  'egyptian_shendyt',
  'roman_tunica',
  'roman_toga',
  'greek_chiton',
  'greek_himation',
  'deity_drape',
  'venus_drape',
  'classical_cloak',
  'renaissance_drape',
] as const;

export interface WardrobeState {
  preset: string;
  hem_length: number;
  sleeve_length: number;
  drape: number;
  fold_depth: number;
  fabric: string;
  primary: string;
  secondary: string;
  trim: string;
  accessories: string[];
  metal: string;
  accessory_color: string;
  gem_color: string;
  leather_color: string;
  modesty_mode: ModestyMode;
  safe_mode: ModestyMode;
}

export interface GarmentLayer {
  name: string;
  positions: Float32Array;
  indices: Uint32Array;
  skinIndex: Uint16Array;
  skinWeight: Float32Array;
  sources?: Int32Array;
  windReference?: { rows: Int32Array; positions: Float32Array };
  colorKey: 'primary' | 'secondary' | 'trim' | 'accessory' | 'leather';
  material: 'fabric' | 'metal' | 'leather';
}

export function resolveWardrobe(
  outfit: string,
  outfitColor: string,
  incoming?: Partial<WardrobeState>,
  caneHand: 'left' | 'right' = 'right',
): WardrobeState & { cane_hand: 'left' | 'right' } {
  const preset = outfit || 'casual_tee_jeans';
  const presetDefaults = (PRESET_DEFAULTS[preset] ?? {}) as Partial<WardrobeState>;
  const base = { ...WARDROBE_DEFAULTS, ...presetDefaults } as WardrobeState;
  const next = { ...base, ...(incoming ?? {}), preset, cane_hand: caneHand };
  if (incoming?.fold_depth != null && incoming.drape == null) next.drape = incoming.fold_depth;
  next.drape = Math.min(1, Math.max(0, Number(next.drape ?? 0.45)));
  next.fold_depth = next.drape;
  const flagged = [incoming?.modesty_mode, incoming?.safe_mode, next.modesty_mode, next.safe_mode];
  const mode = flagged.includes('youtube_safe') ? 'youtube_safe' : 'classical';
  next.modesty_mode = mode;
  next.safe_mode = next.modesty_mode;
  if (incoming?.primary) next.primary = incoming.primary;
  else if (presetDefaults.primary) next.primary = presetDefaults.primary;
  else if (outfitColor) next.primary = outfitColor;
  if (!incoming?.accessory_color) next.accessory_color = METALS[next.metal] ?? next.accessory_color;
  next.accessories = next.accessories ?? [];
  if ((UNCLAD_PRESETS as readonly string[]).includes(preset)) next.accessories = [];
  return next;
}

function applyFolds(positions: Float32Array, drape: number): Float32Array {
  if (drape <= 0.01) return positions;
  const out = positions.slice();
  for (let i = 0; i < out.length; i += 3) {
    const angle = Math.atan2(out[i + 2], out[i]);
    const fold = drape * 0.016 * Math.sin(angle * 8 + out[i + 1] * 6.5);
    const radial = Math.hypot(out[i], out[i + 2]) || 1;
    out[i] += (out[i] / radial) * fold;
    out[i + 2] += (out[i + 2] / radial) * fold;
    out[i + 1] -= Math.abs(fold) * 0.15;
    if (out[i + 1] < 0.02) out[i + 1] = 0.02;
  }
  return out;
}

function cloakWrap(top: number, hem: number, drape: number, spine: number, hips: number, silk: boolean): GarmentLayer {
  const rows = 16;
  const cols = 20;
  const span = 2.25;
  const hemY = Math.max(hem, 0.04);
  const rx = 0.23 + drape * 0.035;
  const rz = 0.2 + drape * 0.03;
  const verts: number[] = [];
  for (let r = 0; r <= rows; r += 1) {
    const v = r / rows;
    const y = top + (hemY - top) * v;
    const flare = 1 + v * (0.12 + drape * 0.18);
    for (let c = 0; c <= cols; c += 1) {
      const u = c / cols;
      const theta = -span + u * (2 * span);
      const fold = drape * 0.018 * Math.sin(theta * 6 + v * 4);
      const x = Math.sin(theta) * rx * flare + fold * Math.cos(theta);
      const z = -Math.cos(theta) * rz * flare;
      const drop = silk ? drape * 0.03 * (0.5 + 0.5 * Math.sin(theta)) : 0;
      verts.push(x, Math.max(y - drop, 0.03), z);
    }
  }
  const faces: number[] = [];
  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const a = r * (cols + 1) + c;
      const b = a + 1;
      const d = a + (cols + 1);
      const e = d + 1;
      faces.push(a, d, b, b, d, e);
    }
  }
  const count = verts.length / 3;
  const si = new Uint16Array(count * 4);
  const sw = new Float32Array(count * 4);
  for (let i = 0; i < count; i += 1) {
    const joint = verts[i * 3 + 1] > 1.15 ? spine : hips;
    si[i * 4] = joint;
    sw[i * 4] = 1;
  }
  return {
    name: 'panel',
    positions: Float32Array.from(verts),
    indices: Uint32Array.from(faces),
    skinIndex: si,
    skinWeight: sw,
    colorKey: 'primary',
    material: 'fabric',
  };
}

function skinToNearestJoints(layer: GarmentLayer, bind: Float32Array, names: string[], prefer: string[]): GarmentLayer {
  const ids = prefer.map((name) => names.indexOf(name)).filter((id) => id >= 0);
  if (!ids.length) return layer;
  const count = layer.positions.length / 3;
  const skinIndex = new Uint16Array(count * 4);
  const skinWeight = new Float32Array(count * 4);
  for (let i = 0; i < count; i += 1) {
    const px = layer.positions[i * 3];
    const py = layer.positions[i * 3 + 1];
    const pz = layer.positions[i * 3 + 2];
    const ranked = ids
      .map((joint) => {
        const dx = px - bind[joint * 3];
        const dy = py - bind[joint * 3 + 1];
        const dz = pz - bind[joint * 3 + 2];
        return { joint, dist: Math.hypot(dx, dy, dz) };
      })
      .sort((a, b) => a.dist - b.dist)
      .slice(0, 2);
    if (ranked.length === 1) {
      skinIndex[i * 4] = ranked[0].joint;
      skinWeight[i * 4] = 1;
      continue;
    }
    const w0 = 1 / Math.max(ranked[0].dist, 1e-4);
    const w1 = 1 / Math.max(ranked[1].dist, 1e-4);
    const sum = w0 + w1;
    skinIndex[i * 4] = ranked[0].joint;
    skinIndex[i * 4 + 1] = ranked[1].joint;
    skinWeight[i * 4] = w0 / sum;
    skinWeight[i * 4 + 1] = w1 / sum;
  }
  return { ...layer, skinIndex, skinWeight };
}

function panel(
  x0: number,
  x1: number,
  yTop: number,
  yBot: number,
  cols: number,
  rows: number,
  drape: number,
  zBias: number,
  joint: number,
  originX = 0,
): GarmentLayer {
  const verts: number[] = [];
  for (let r = 0; r <= rows; r += 1) {
    const v = r / rows;
    const y = yTop + (yBot - yTop) * v;
    const width = (x1 - x0) * (0.72 + 0.28 * v);
    const mid = 0.5 * (x0 + x1);
    for (let c = 0; c <= cols; c += 1) {
      const u = c / cols;
      const x = originX + mid + (u - 0.5) * width;
      const z = zBias + drape * 0.045 * Math.sin(u * Math.PI) + drape * 0.018 * Math.sin(v * Math.PI * 4 + u * 7);
      verts.push(x, y, z);
    }
  }
  const faces: number[] = [];
  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const a = r * (cols + 1) + c;
      const b = a + 1;
      const d = a + (cols + 1);
      const e = d + 1;
      faces.push(a, d, b, b, d, e);
    }
  }
  const count = verts.length / 3;
  const si = new Uint16Array(count * 4);
  const sw = new Float32Array(count * 4);
  for (let i = 0; i < count; i += 1) {
    si[i * 4] = joint;
    sw[i * 4] = 1;
  }
  return {
    name: 'panel',
    positions: Float32Array.from(verts),
    indices: Uint32Array.from(faces),
    skinIndex: si,
    skinWeight: sw,
    colorKey: 'primary',
    material: 'fabric',
  };
}

function extractShell(
  positions: Float32Array,
  indices: Uint32Array,
  skin: Uint8Array,
  pred: (x: number, y: number, z: number) => boolean,
  offset: number,
  skinIndex: Uint16Array,
  skinWeight: Float32Array,
  normals?: Float32Array,
  minNormalY?: number,
  selectedFaces?: Uint8Array,
): GarmentLayer | null {
  const used = new Map<number, number>();
  const faces: number[] = [];
  for (let i = 0; i < indices.length; i += 3) {
    const a = indices[i];
    const b = indices[i + 1];
    const c = indices[i + 2];
    if (!skin[a] || !skin[b] || !skin[c]) continue;
    const cx = (positions[a * 3] + positions[b * 3] + positions[c * 3]) / 3;
    const cy = (positions[a * 3 + 1] + positions[b * 3 + 1] + positions[c * 3 + 1]) / 3;
    const cz = (positions[a * 3 + 2] + positions[b * 3 + 2] + positions[c * 3 + 2]) / 3;
    if (selectedFaces ? !selectedFaces[i / 3] : !pred(cx, cy, cz)) continue;
    if (minNormalY != null && normals) {
      const nx = (normals[a * 3] + normals[b * 3] + normals[c * 3]) / 3;
      const ny = (normals[a * 3 + 1] + normals[b * 3 + 1] + normals[c * 3 + 1]) / 3;
      const nz = (normals[a * 3 + 2] + normals[b * 3 + 2] + normals[c * 3 + 2]) / 3;
      const len = Math.hypot(nx, ny, nz) || 1;
      if (ny / len <= minNormalY) continue;
    }
    for (const vi of [a, b, c]) {
      if (!used.has(vi)) used.set(vi, used.size);
      faces.push(used.get(vi)!);
    }
  }
  if (!faces.length) return null;
  const src = [...used.keys()];
  const cloth = new Float32Array(src.length * 3);
  const si = new Uint16Array(src.length * 4);
  const sw = new Float32Array(src.length * 4);
  src.forEach((vi, i) => {
    const nx = normals ? normals[vi * 3] : positions[vi * 3];
    const ny = normals ? normals[vi * 3 + 1] : positions[vi * 3 + 1] - 0.9;
    const nz = normals ? normals[vi * 3 + 2] : positions[vi * 3 + 2];
    const len = Math.hypot(nx, ny, nz) || 1;
    cloth[i * 3] = positions[vi * 3] + (nx / len) * offset;
    cloth[i * 3 + 1] = positions[vi * 3 + 1] + (ny / len) * offset;
    cloth[i * 3 + 2] = positions[vi * 3 + 2] + (nz / len) * offset;
    for (let k = 0; k < 4; k += 1) {
      si[i * 4 + k] = skinIndex[vi * 4 + k];
      sw[i * 4 + k] = skinWeight[vi * 4 + k];
    }
  });
  return {
    name: 'shell',
    positions: cloth,
    indices: Uint32Array.from(faces),
    skinIndex: si,
    skinWeight: sw,
    sources: Int32Array.from(src),
    colorKey: 'primary',
    material: 'fabric',
  };
}

function bandExtents(
  rest: Float32Array,
  accept: (x: number, y: number, z: number) => boolean,
  margin: number,
): { cx: number; cz: number; rx: number; rz: number } {
  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;
  let count = 0;
  for (let i = 0; i < rest.length; i += 3) {
    const x = rest[i];
    const y = rest[i + 1];
    const z = rest[i + 2];
    if (!accept(x, y, z)) continue;
    minX = Math.min(minX, x);
    maxX = Math.max(maxX, x);
    minZ = Math.min(minZ, z);
    maxZ = Math.max(maxZ, z);
    count += 1;
  }
  if (!count) return { cx: 0, cz: 0, rx: 0.08 + margin, rz: 0.08 + margin };
  return {
    cx: (minX + maxX) * 0.5,
    cz: (minZ + maxZ) * 0.5,
    rx: Math.max((maxX - minX) * 0.5 + margin, 0.02),
    rz: Math.max((maxZ - minZ) * 0.5 + margin, 0.02),
  };
}

function ring(
  cx: number,
  _cy: number,
  cz: number,
  rx: number,
  rz: number,
  y0: number,
  y1: number,
  segs: number,
  stacks: number,
  joint: number,
  pleat: number,
): GarmentLayer {
  const verts: number[] = [];
  for (let i = 0; i <= stacks; i += 1) {
    const y = y0 + (y1 - y0) * (i / stacks);
    for (let j = 0; j < segs; j += 1) {
      const a = (j / segs) * Math.PI * 2;
      const fold = 1 + pleat * 0.08 * Math.sin(a * 10);
      verts.push(cx + Math.cos(a) * rx * fold, y, cz + Math.sin(a) * rz * fold);
    }
  }
  const faces: number[] = [];
  for (let i = 0; i < stacks; i += 1) {
    for (let j = 0; j < segs; j += 1) {
      const a = i * segs + j;
      const b = i * segs + ((j + 1) % segs);
      const c = (i + 1) * segs + j;
      const d = (i + 1) * segs + ((j + 1) % segs);
      faces.push(a, c, b, b, c, d);
    }
  }
  const count = verts.length / 3;
  const si = new Uint16Array(count * 4);
  const sw = new Float32Array(count * 4);
  for (let i = 0; i < count; i += 1) {
    si[i * 4] = joint;
    sw[i * 4] = 1;
  }
  return {
    name: 'ring',
    positions: Float32Array.from(verts),
    indices: Uint32Array.from(faces),
    skinIndex: si,
    skinWeight: sw,
    colorKey: 'primary',
    material: 'fabric',
  };
}

function skirt(
  hipY: number,
  hemY: number,
  rxTop: number,
  rzTop: number,
  rxBot: number,
  rzBot: number,
  segs: number,
  stacks: number,
  joint: number,
  pleat: number,
): GarmentLayer {
  const verts: number[] = [];
  for (let i = 0; i <= stacks; i += 1) {
    const v = i / stacks;
    const y = hipY + (hemY - hipY) * v;
    const rx = rxTop + (rxBot - rxTop) * v;
    const rz = rzTop + (rzBot - rzTop) * v;
    for (let j = 0; j < segs; j += 1) {
      const a = (j / segs) * Math.PI * 2;
      const fold = 1 + pleat * 0.10 * Math.sin(a * 9 + v * 4);
      const drop = pleat * 0.012 * Math.sin(a * 5 + v * 3);
      verts.push(Math.cos(a) * rx * fold, y - drop, 0.01 + Math.sin(a) * rz * fold);
    }
  }
  const faces: number[] = [];
  for (let i = 0; i < stacks; i += 1) {
    for (let j = 0; j < segs; j += 1) {
      const a = i * segs + j;
      const b = i * segs + ((j + 1) % segs);
      const c = (i + 1) * segs + j;
      const d = (i + 1) * segs + ((j + 1) % segs);
      faces.push(a, c, b, b, c, d);
    }
  }
  const count = verts.length / 3;
  const si = new Uint16Array(count * 4);
  const sw = new Float32Array(count * 4);
  for (let i = 0; i < count; i += 1) {
    si[i * 4] = joint;
    sw[i * 4] = 1;
  }
  return {
    name: 'skirt',
    positions: Float32Array.from(verts),
    indices: Uint32Array.from(faces),
    skinIndex: si,
    skinWeight: sw,
    colorKey: 'primary',
    material: 'fabric',
  };
}

// Keep exactly the same provisional dominant/tied upper-limb criterion as
// Python. A fixed Y cut cannot distinguish lowered hands from the thighs.
function businessBottomSkinMask(asset: GnmAsset): Uint8Array {
  const upperJoint = asset.manifest.jointNames.map(name =>
    ['left', 'right'].some(side =>
      [`${side}_shoulder`, `${side}_arm`, `${side}_elbow`, `${side}_hand`].includes(name) ||
      name.startsWith(`${side}_hand_`),
    ),
  );
  const mask = asset.masks.skin.slice();
  for (let vertex = 0; vertex < mask.length; vertex += 1) {
    let upperWeight = 0;
    for (let influence = 0; influence < 4; influence += 1) {
      const index = vertex * 4 + influence;
      if (upperJoint[asset.skinIndex[index]]) upperWeight += asset.skinWeight[index];
    }
    if (upperWeight >= 0.5) mask[vertex] = 0;
  }
  return mask;
}

export function buildWardrobe(asset: GnmAsset, rest: Float32Array, wardrobe: WardrobeState & { cane_hand?: 'left' | 'right' }, bind = asset.jointBind): GarmentLayer[] {
  const layers: GarmentLayer[] = [];
  const names = asset.manifest.jointNames;
  const hips = names.indexOf('hips');
  const spine = names.indexOf('spine_3');
  const hipY = bind[hips * 3 + 1];
  const hemY = hipY - 0.08 - wardrobe.hem_length * (hipY - 0.12);
  const offset = 0.018 + wardrobe.drape * 0.016;
  const add = (layer: GarmentLayer | null, name: string, colorKey: GarmentLayer['colorKey'] = 'primary', material: GarmentLayer['material'] = 'fabric') => {
    if (!layer) return;
    layers.push({ ...layer, name, colorKey, material, positions: applyFolds(layer.positions, wardrobe.drape) });
  };
  const shell = (pred: (x: number, y: number, z: number) => boolean, sourceMask = asset.masks.skin, selectedFaces?: Uint8Array) =>
    extractShell(rest, asset.indices, sourceMask, pred, offset, asset.skinIndex, asset.skinWeight, asset.normals, undefined, selectedFaces);

  if ((UNCLAD_PRESETS as readonly string[]).includes(wardrobe.preset)) {
    return layers;
  }
  if (wardrobe.preset === 'minimal_base') {
    add(shell((_x, y) => y > 0.86 && y < 1.02), 'briefs', 'secondary');
  } else if ((CLASSICAL_DRAPES as readonly string[]).includes(wardrobe.preset)) {
    const preset = wardrobe.preset;
    if (preset === 'egyptian_shendyt') {
      add(ring(0, hipY, 0.01, 0.16 + wardrobe.drape * 0.03, 0.12 + wardrobe.drape * 0.02, hemY, hipY + 0.04, 28, 6, hips, wardrobe.drape), 'shendyt');
      add(panel(-0.1, 0.1, hipY + 0.02, hemY, 8, 6, wardrobe.drape, 0.12, hips), 'shendyt_apron', 'secondary');
    }
    if (preset === 'venus_drape') {
      add(
        skirt(hipY + 0.07, hemY, 0.248 + wardrobe.drape * 0.012, 0.252, 0.255 + wardrobe.drape * 0.016, 0.205, 36, 12, hips, wardrobe.drape),
        'venus_drape',
      );
      add(ring(0, hipY, 0.012, 0.252 + wardrobe.drape * 0.01, 0.256, hipY - 0.01, hipY + 0.07, 32, 3, hips, wardrobe.drape), 'venus_wrap');
    }
    if (preset === 'greek_chiton' || preset === 'roman_tunica') {
      const top = preset === 'greek_chiton' ? 1.47 : 1.455;
      const independent = preset === 'greek_chiton';
      const bottom = independent ? hipY - CHITON_LOWER_SPEC.upper_overlap_m : hemY;
      add(shell((x, y, z) => y > bottom && y < top && Math.abs(x) < 0.24 && !(y > 1.455 && Math.abs(x) < 0.07 && z > -0.01)), preset === 'greek_chiton' ? 'chiton' : 'tunica');
      if (independent) {
        // The independent lower mesh has its own coherent folds already.
        // Bypass add() so the old free-form fold pass is not applied twice.
        layers.push(buildChitonLower({
          bindPositions: asset.positions, morphedPositions: rest, skinMask: asset.masks.skin,
          skinIndex: asset.skinIndex, skinWeight: asset.skinWeight, jointBind: asset.jointBind, fittedJointBind: bind,
          jointNames: names,
        }, hemY, wardrobe.drape, offset));
      }
    }
    if (preset === 'deity_drape') {
      add(
        shell((x, y) => y > hemY && y < 1.49 && Math.abs(x) < 0.25 && !(x < -0.055 && y > 1.34) && !(y > 1.45 && Math.abs(x) < 0.07)),
        'deity_drape',
      );
      add(
        skinToNearestJoints(panel(-0.05, 0.2, 1.46, hemY, 10, 14, wardrobe.drape, 0.1, spine, 0.04), bind, names, ['left_shoulder', 'spine_3', 'spine_2', 'hips']),
        'deity_fall',
        'secondary',
      );
    }
    if (preset === 'classical_cloak' || preset === 'renaissance_drape') {
      add(cloakWrap(preset === 'renaissance_drape' ? 1.5 : 1.48, hemY, wardrobe.drape, spine, hips, preset === 'renaissance_drape'), preset === 'renaissance_drape' ? 'renaissance_cloak' : 'cloak');
    } else if (preset === 'roman_toga' || preset === 'greek_himation') {
      add(
        skinToNearestJoints(panel(-0.2, 0.18, 1.48, hemY, 14, 16, wardrobe.drape, 0.1, spine), bind, names, ['left_shoulder', 'left_arm', 'spine_3', 'spine_2', 'hips']),
        preset === 'roman_toga' ? 'toga' : 'himation',
      );
      if (preset === 'roman_toga') {
        add(shell((x, y) => y > hemY + 0.04 && y < 1.42 && Math.abs(x) < 0.2), 'tunica', 'secondary');
      }
    }
    if (wardrobe.modesty_mode === 'youtube_safe') {
      if (['venus_drape', 'egyptian_shendyt', 'deity_drape', 'greek_himation', 'classical_cloak', 'renaissance_drape'].includes(preset)) {
        add(ring(0, 1.28, 0.02, 0.208, 0.258, 1.195, 1.368, 32, 6, spine, wardrobe.drape * 0.35), 'chest_wrap', 'secondary');
        add(ring(0, 1.20, 0.02, 0.214, 0.262, 1.172, 1.228, 32, 2, spine, 0.15), 'safe_sash', 'trim');
      }
      if (['greek_chiton', 'roman_tunica', 'roman_toga', 'deity_drape'].includes(preset)) {
        add(shell((x, y) => y > 1.1 && y < 1.43 && Math.abs(x) < 0.22), 'chiton_fold', 'secondary');
      }
    }
    // A body shell without a joined skirt hem cannot support a separate ring.
    // Use the same preset policy as the Python generator.
    if (!HEM_TRIM_EXCLUDED_PRESETS.includes(preset)) {
      add(ring(0, hipY, 0.01, 0.165 + wardrobe.drape * 0.03, 0.125, Math.max(hemY, 0.08), Math.max(hemY, 0.08) + 0.018, 28, 1, hips, wardrobe.drape * 0.4), 'hem_trim', 'trim', 'metal');
    }
  } else {
    const sport = wardrobe.preset === 'sport_set' ? sportPatternFaces(asset, wardrobe.sleeve_length) : undefined;
    if (sport) {
      add(shell(() => false, asset.masks.skin, sport.top), 'top');
      const top = layers[layers.length-1];
      // Fitting requires an identity-matched bind; old packs keep their prior shell.
      if(top?.name==='top'&&asset.jointMorphs&&Object.keys(asset.jointMorphs).length>0) {
        top.positions=fitSportCollar(asset,rest,top,sport.top,offset);
      }
    } else if (wardrobe.preset === 'business_suit') {
      add(shell(() => false, asset.masks.skin, businessTopFaces(asset, wardrobe.sleeve_length)), 'top');
    } else {
      const sleeveY = 1.05 + (1 - wardrobe.sleeve_length) * 0.28;
      add(
        shell(
          (x, y, z) => y > (wardrobe.preset === 'overcoat' || wardrobe.preset === 'trench_coat' ? hemY : 1.02) && y < 1.50 && !(y > 1.455 && Math.abs(x) < 0.072 && z > -0.01) && (Math.abs(x) < 0.27 || y > sleeveY),
        ),
        'top',
      );
    }
    if (sport) {
      add(shell(() => false, asset.masks.skin, sport.bottom), 'bottom', 'secondary');
      // Keep old fixed-bind packs on their exact original shell.
      if (asset.jointMorphs && Object.keys(asset.jointMorphs).length > 0) {
        const top = layers.find(layer => layer.name === 'top');
        const bottom = layers.find(layer => layer.name === 'bottom');
        if (top && bottom) {
          const original = top.positions;
          top.positions = fitSportWaistEase(asset, rest, top, bottom);
          const rows: number[] = [], reference: number[] = [];
          for (let i = 0; i < original.length / 3; i++) {
            const k = i * 3;
            if (original[k] === top.positions[k] && original[k+1] === top.positions[k+1] && original[k+2] === top.positions[k+2]) continue;
            rows.push(i);
            reference.push(original[k], original[k+1], original[k+2]);
          }
          if (rows.length) top.windReference = { rows: Int32Array.from(rows), positions: Float32Array.from(reference) };
        }
      }
    } else if (wardrobe.preset === 'skirt_blouse') {
      add(shell((_x, y) => y > hemY && y < 1.02), 'skirt', 'secondary');
    } else {
      const pantHem = wardrobe.hem_length > 0.7 ? 0.1 : 0.48;
      const bottomSkin = wardrobe.preset === 'business_suit' ? businessBottomSkinMask(asset) : asset.masks.skin;
      add(shell((_x, y) => y > pantHem && y < 1.04, bottomSkin), 'bottom', 'secondary');
    }
    if (wardrobe.preset === 'business_suit' || wardrobe.preset === 'trench_coat' || wardrobe.preset === 'overcoat') {
      add(shell((x, y, z) => y > 1.18 && y < 1.42 && Math.abs(x) < 0.08 && z > 0.04), 'lapel', 'trim');
    }
    if (wardrobe.preset === 'trench_coat' || wardrobe.preset === 'overcoat') {
      add(shell((x, y) => y > hemY && y < 1.50 && Math.abs(x) < 0.29), 'coat_body');
    }
  }

  const neck = names.indexOf('neck');
  const head = names.indexOf('head');
  for (const item of wardrobe.accessories) {
    if (item === 'belt' || item === 'sash') {
      add(ring(0, hipY, 0.01, 0.155, 0.115, hipY - 0.02, hipY + 0.03, 24, 1, hips, item === 'sash' ? 0.4 : 0), item, 'trim');
    } else if (item === 'usekh' || item === 'necklace') {
      const neckY = bind[neck * 3 + 1];
      const layer = item === 'usekh'
        ? extractShell(
            rest,
            asset.indices,
            asset.masks.skin,
            (x, y) =>
              (y > neckY - 0.02 && y < neckY + 0.125 && Math.abs(x) < 0.122) ||
              (y > neckY - 0.07 && y < neckY + 0.025 && Math.abs(x) < 0.16),
            0.014,
            asset.skinIndex,
            asset.skinWeight,
            asset.normals,
          )
        : extractShell(rest, asset.indices, asset.masks.skin, (x, y) => y > neckY - 0.03 && y < neckY + 0.04 && Math.abs(x) < 0.12, 0.012, asset.skinIndex, asset.skinWeight, asset.normals);
      if (layer) layers.push({ ...layer, name: item, colorKey: 'accessory', material: 'metal' });
    } else if (item === 'circlet' || item === 'headband') {
      let crown = 0;
      for (let i = 1; i < rest.length; i += 3) crown = Math.max(crown, rest[i]);
      const headY = bind[head * 3 + 1];
      const y = item === 'circlet' ? crown - 0.036 : headY + 0.08;
      const fit = bandExtents(rest, (x, py) => Math.abs(py - y) <= 0.016 && Math.abs(x) <= 0.14, 0.014);
      const layer = item === 'circlet'
        ? ring(fit.cx, y, fit.cz, fit.rx, fit.rz, crown - 0.05, crown - 0.022, 24, 1, head, 0)
        : ring(fit.cx, y, fit.cz, fit.rx, fit.rz, headY + 0.068, headY + 0.094, 24, 1, head, 0);
      layers.push({ ...layer, name: item, colorKey: item === 'circlet' ? 'accessory' : 'trim', material: item === 'circlet' ? 'metal' : 'fabric' });
    } else if (item === 'armband') {
      for (const side of ['left_arm', 'right_arm'] as const) {
        const ji = names.indexOf(side);
        const jx = bind[ji * 3];
        const y = bind[ji * 3 + 1];
        const jz = bind[ji * 3 + 2];
        const layer = extractShell(rest, asset.indices, asset.masks.skin, (x, py, z) => Math.hypot(x - jx, py - y, z - jz) < 0.09 && Math.abs(py - y) < 0.03, 0.012, asset.skinIndex, asset.skinWeight, asset.normals);
        if (layer) layers.push({ ...layer, name: side === 'left_arm' ? 'armband_l' : 'armband_r', colorKey: 'accessory', material: 'metal' });
      }
    } else if (item === 'staff' || item === 'cane') {
      const handName = wardrobe.cane_hand === 'left' ? 'left_hand' : 'right_hand';
      const hand = names.indexOf(handName);
      const wrist = [bind[hand * 3], bind[hand * 3 + 1], bind[hand * 3 + 2]];
      const top = wrist[1] + (item === 'staff' ? 0.22 : 0.05);
      const radius = item === 'staff' ? 0.017 : 0.011;
      const layer = ring(wrist[0], 0, wrist[2] + 0.05, radius, radius, 0, top, 12, 10, hand, 0);
      layers.push({
        ...layer,
        name: item,
        colorKey: item === 'staff' ? 'leather' : 'accessory',
        material: item === 'staff' ? 'leather' : 'metal',
      });
      if (item === 'cane') {
        const crook = ring(wrist[0], top - 0.01, wrist[2] + 0.05, 0.028, 0.012, top - 0.018, top + 0.012, 12, 2, hand, 0);
        layers.push({ ...crook, name: 'cane_crook', colorKey: 'accessory', material: 'metal' });
      }
    } else if (item === 'sandals' || item === 'boots') {
      for (const side of ['left_foot', 'right_foot']) {
        const sign = side === 'left_foot' ? 1 : -1;
        const top = item === 'boots' ? 0.22 : 0.048;
        const layer = extractShell(rest, asset.indices, asset.masks.skin, (x, y) => y < top && x * sign > 0.09, 0.012, asset.skinIndex, asset.skinWeight, asset.normals, -0.08);
        if (layer) layers.push({ ...layer, name: `${item}_${side}`, colorKey: 'leather', material: 'leather' });
      }
    }
  }
  return layers;
}

export function skinLayer(layer: GarmentLayer, asset: GnmAsset, joints: Float32Array, rotations: Float32Array[], bind = asset.jointBind): Float32Array {
  return linearBlendSkin(layer.positions, bind, layer.skinIndex, layer.skinWeight, joints, rotations);
}

/** Preserve the free-edge normalization across local waist-ease edits. */
export function materialWindYBounds(layer: GarmentLayer, skinned: Float32Array, joints: Float32Array, rotations: Float32Array[], bind: Float32Array): [number, number] | undefined {
  const ref = layer.windReference;
  if (!ref) return undefined;
  const si = new Uint16Array(ref.rows.length * 4), sw = new Float32Array(ref.rows.length * 4);
  for (let i = 0; i < ref.rows.length; i++) {
    const k = ref.rows[i] * 4;
    si.set(layer.skinIndex.subarray(k,k+4),i*4);
    sw.set(layer.skinWeight.subarray(k,k+4),i*4);
  }
  const original = linearBlendSkin(ref.positions, bind, si, sw, joints, rotations);
  // Rows are sorted by construction. Only changed material is re-skinned.
  let lo = Infinity, hi = -Infinity, refRow = 0;
  for (let i = 0; i < skinned.length / 3; i++) {
    const y = refRow < ref.rows.length && ref.rows[refRow] === i
      ? original[(refRow++)*3+1] : skinned[i*3+1];
    lo = Math.min(lo,y); hi = Math.max(hi,y);
  }
  return [lo,hi];
}

export function plantStaff(bind: Float32Array, posed: Float32Array, hand: [number, number, number]): Float32Array {
  let y0 = Infinity;
  let y1 = -Infinity;
  let ax = 0;
  let az = 0;
  const count = bind.length / 3;
  for (let i = 0; i < count; i += 1) {
    y0 = Math.min(y0, bind[i * 3 + 1]);
    y1 = Math.max(y1, bind[i * 3 + 1]);
    ax += bind[i * 3];
    az += bind[i * 3 + 2];
  }
  ax /= count;
  az /= count;
  const span = Math.max(y1 - y0, 1e-4);
  const ground: [number, number, number] = [hand[0], 0, hand[2] + 0.04];
  const grip: [number, number, number] = [hand[0], Math.max(hand[1], 0.12), hand[2] + 0.02];
  const out = posed.slice();
  for (let i = 0; i < count; i += 1) {
    const u = Math.min(1, Math.max(0, (bind[i * 3 + 1] - y0) / span));
    out[i * 3] = ground[0] * (1 - u) + grip[0] * u + (bind[i * 3] - ax);
    out[i * 3 + 1] = ground[1] * (1 - u) + grip[1] * u;
    out[i * 3 + 2] = ground[2] * (1 - u) + grip[2] * u + (bind[i * 3 + 2] - az);
  }
  return out;
}

export function buildHairCards(rest: Float32Array, normals: Float32Array, head: Uint8Array, style: string): { positions: Float32Array; indices: Uint32Array; sources: Int32Array } {
  const scalp: number[] = [];
  for (let i = 0; i < head.length; i += 1) {
    const y = rest[i * 3 + 1];
    const z = rest[i * 3 + 2];
    const crown = y > 1.605 && z < 0.072;
    const nape = y > 1.515 && z < 0.015;
    const temples = y > 1.555 && Math.abs(rest[i * 3]) > 0.052 && z < 0.048;
    if (head[i] && (crown || nape || temples)) scalp.push(i);
  }
  const step = 2;
  const length = style === 'short_textured' ? 0.028 : style === 'ponytail_bob' ? 0.12 : 0.072;
  const positions: number[] = [];
  const indices: number[] = [];
  const sources: number[] = [];
  let cursor = 0;
  for (let n = 0; n < scalp.length; n += step) {
    const vi = scalp[n];
    const ox = rest[vi * 3] + normals[vi * 3] * 0.004;
    const oy = rest[vi * 3 + 1] + normals[vi * 3 + 1] * 0.004;
    const oz = rest[vi * 3 + 2] + normals[vi * 3 + 2] * 0.004;
    const dx = style === 'ponytail_bob' ? 0 : normals[vi * 3] * 0.18;
    const dy = style === 'short_textured' ? -0.08 : -0.42;
    const dz = style === 'ponytail_bob' ? -1 : -0.72;
    const len = Math.hypot(dx, dy, dz) || 1;
    const tx = (dx / len) * length;
    const ty = (dy / len) * length;
    const tz = (dz / len) * length;
    const side = 0.008;
    positions.push(ox - side, oy, oz, ox + side, oy, oz, ox + tx + side * 0.4, oy + ty, oz + tz, ox + tx - side * 0.4, oy + ty, oz + tz);
    indices.push(cursor, cursor + 1, cursor + 2, cursor, cursor + 2, cursor + 3);
    sources.push(vi, vi, vi, vi);
    cursor += 4;
  }
  return { positions: Float32Array.from(positions), indices: Uint32Array.from(indices), sources: Int32Array.from(sources) };
}
