import {
  HEIGHT_M,
  MORPH_NAMES,
  type MorphName,
  type MorphState,
  type OutfitId,
  zeroMorphs,
} from './morphs';

export type Vec3 = [number, number, number];

export type MaterialKind = 'skin' | 'hair' | 'cloth' | 'accent' | 'shoe' | 'shirt';

export interface BuiltMesh {
  name: string;
  sourcePositions: Float32Array;
  positions: Float32Array;
  normals: Float32Array;
  uvs: Float32Array;
  indices: Uint32Array;
  morphs: Record<MorphName, Float32Array>;
  material: MaterialKind;
  outfitLayer: boolean;
  pivot: Vec3;
}

interface Ring {
  cx: number;
  cy: number;
  cz: number;
  rx: number;
  rz: number;
}

interface MeshAccum {
  positions: number[];
  uvs: number[];
  indices: number[];
}

const SEGS = 18;
const REF_HEIGHT = 1.7;

function accum(): MeshAccum {
  return { positions: [], uvs: [], indices: [] };
}

function pushVertex(mesh: MeshAccum, x: number, y: number, z: number, u: number, v: number): number {
  const index = mesh.positions.length / 3;
  mesh.positions.push(x, y, z);
  mesh.uvs.push(u, v);
  return index;
}

function addLoft(mesh: MeshAccum, rings: Ring[], segs: number, capStart: boolean, capEnd: boolean): void {
  const start = mesh.positions.length / 3;
  for (let r = 0; r < rings.length; r += 1) {
    const ring = rings[r];
    const v = rings.length === 1 ? 0 : r / (rings.length - 1);
    for (let s = 0; s <= segs; s += 1) {
      const u = s / segs;
      const a = u * Math.PI * 2;
      const x = ring.cx + Math.cos(a) * ring.rx;
      const z = ring.cz + Math.sin(a) * ring.rz;
      pushVertex(mesh, x, ring.cy, z, u, v);
    }
  }
  const stride = segs + 1;
  for (let r = 0; r < rings.length - 1; r += 1) {
    for (let s = 0; s < segs; s += 1) {
      const a = start + r * stride + s;
      const b = a + 1;
      const c = a + stride;
      const d = c + 1;
      mesh.indices.push(a, c, b, b, c, d);
    }
  }
  if (capStart) {
    const ring = rings[0];
    const center = pushVertex(mesh, ring.cx, ring.cy, ring.cz, 0.5, 0);
    for (let s = 0; s < segs; s += 1) {
      mesh.indices.push(center, start + s + 1, start + s);
    }
  }
  if (capEnd) {
    const last = rings[rings.length - 1];
    const ringStart = start + (rings.length - 1) * stride;
    const center = pushVertex(mesh, last.cx, last.cy, last.cz, 0.5, 1);
    for (let s = 0; s < segs; s += 1) {
      mesh.indices.push(center, ringStart + s, ringStart + s + 1);
    }
  }
}

function addSphere(
  mesh: MeshAccum,
  cx: number,
  cy: number,
  cz: number,
  rx: number,
  ry: number,
  rz: number,
  segs: number,
  rings: number,
): void {
  const start = mesh.positions.length / 3;
  for (let r = 0; r <= rings; r += 1) {
    const v = r / rings;
    const phi = v * Math.PI;
    const sy = Math.cos(phi);
    const sr = Math.sin(phi);
    for (let s = 0; s <= segs; s += 1) {
      const u = s / segs;
      const theta = u * Math.PI * 2;
      const x = cx + Math.cos(theta) * sr * rx;
      const y = cy + sy * ry;
      const z = cz + Math.sin(theta) * sr * rz;
      pushVertex(mesh, x, y, z, u, v);
    }
  }
  const stride = segs + 1;
  for (let r = 0; r < rings; r += 1) {
    for (let s = 0; s < segs; s += 1) {
      const a = start + r * stride + s;
      const b = a + 1;
      const c = a + stride;
      const d = c + 1;
      mesh.indices.push(a, c, b, b, c, d);
    }
  }
}

function computeNormals(positions: Float32Array, indices: Uint32Array): Float32Array {
  const normals = new Float32Array(positions.length);
  for (let i = 0; i < indices.length; i += 3) {
    const ia = indices[i] * 3;
    const ib = indices[i + 1] * 3;
    const ic = indices[i + 2] * 3;
    const ax = positions[ia];
    const ay = positions[ia + 1];
    const az = positions[ia + 2];
    const bx = positions[ib];
    const by = positions[ib + 1];
    const bz = positions[ib + 2];
    const cx = positions[ic];
    const cy = positions[ic + 1];
    const cz = positions[ic + 2];
    const e1x = bx - ax;
    const e1y = by - ay;
    const e1z = bz - az;
    const e2x = cx - ax;
    const e2y = cy - ay;
    const e2z = cz - az;
    const nx = e1y * e2z - e1z * e2y;
    const ny = e1z * e2x - e1x * e2z;
    const nz = e1x * e2y - e1y * e2x;
    normals[ia] += nx;
    normals[ia + 1] += ny;
    normals[ia + 2] += nz;
    normals[ib] += nx;
    normals[ib + 1] += ny;
    normals[ib + 2] += nz;
    normals[ic] += nx;
    normals[ic + 1] += ny;
    normals[ic + 2] += nz;
  }
  for (let i = 0; i < normals.length; i += 3) {
    const nx = normals[i];
    const ny = normals[i + 1];
    const nz = normals[i + 2];
    const len = Math.hypot(nx, ny, nz) || 1;
    normals[i] = nx / len;
    normals[i + 1] = ny / len;
    normals[i + 2] = nz / len;
  }
  return normals;
}

function regionOf(name: string, x: number, y: number): string {
  if (name.includes('hair') || name.includes('head') || name.includes('hood') || name.includes('eye')) return 'head';
  if (name.includes('neck')) return 'neck';
  if (name.includes('hand')) return x < 0 ? 'handL' : 'handR';
  if (name.includes('fore')) return x < 0 ? 'foreL' : 'foreR';
  if (name.includes('upper_arm') || name.includes('sleeve')) return x < 0 ? 'armL' : 'armR';
  if (name.includes('foot') || name.includes('shoe')) return x < 0 ? 'footL' : 'footR';
  if (name.includes('calf') || name.includes('shin')) return x < 0 ? 'calfL' : 'calfR';
  if (name.includes('thigh') || name.includes('pant')) return y > 0.42 ? (x < 0 ? 'thighL' : 'thighR') : x < 0 ? 'calfL' : 'calfR';
  if (y > 1.28) return 'chest';
  if (y > 1.05) return 'belly';
  if (y > 0.82) return 'pelvis';
  return 'torso';
}

function applyMorphs(name: string, positions: Float32Array, morphs: MorphState): Float32Array {
  const out = new Float32Array(positions.length);
  const heightT = morphs.height;
  const targetH = HEIGHT_M.at_0 + (HEIGHT_M.at_1 - HEIGHT_M.at_0) * heightT;
  const heightScale = targetH / REF_HEIGHT;
  const limb = (morphs.limb_length - 0.0) * 0.16;
  const gender = morphs.gender;
  const age = morphs.age;

  for (let i = 0; i < positions.length; i += 3) {
    let x = positions[i];
    let y = positions[i + 1];
    let z = positions[i + 2];
    const region = regionOf(name, x, y);
    const side = x < 0 ? -1 : 1;
    const ax = Math.abs(x);

    const fat = morphs.weight;
    const muscle = morphs.muscle;
    const belly = morphs.belly;
    const shoulder = morphs.shoulder;
    const hip = morphs.hip;
    const slouch = morphs.posture_slouch;
    const chest = (morphs.chest_volume - 0.5) * 2;
    const bust = (morphs.bust_size - 0.5) * 2;
    const pec = (morphs.pectoral_definition - 0.5) * 2;
    const rib = (morphs.ribcage_width - 0.5) * 2;
    const whr = (morphs.waist_hip_ratio - 0.5) * 2;

    if (region === 'chest' || region === 'torso' || name.includes('torso') || name.includes('shirt') || name.includes('jacket') || name.includes('coat') || name.includes('hoodie')) {
      x *= 1 + fat * 0.38 + muscle * 0.12 - gender * 0.06;
      z *= 1 + fat * 0.42 + muscle * 0.14;
      if (y > 1.22) {
        x *= 1 + shoulder * 0.28 + muscle * 0.14 + (1 - gender) * 0.16;
      }
      if (y < 1.12) {
        x *= 1 + gender * 0.12;
      }
      if (y > 1.28 && y < 1.46 && z > 0) {
        z += gender * 0.055 + muscle * 0.03;
      }
      if (y > 1.12 && y < 1.42) {
        const band = Math.max(0, 1 - Math.abs(y - 1.28) / 0.16);
        x *= 1 + chest * 0.08 * band + (ax < 0.2 ? rib * 0.1 * band : 0);
        z *= 1 + chest * 0.1 * band;
        if (z > 0.02 && y > 1.22 && y < 1.34 && ax > 0.03 && ax < 0.12) {
          z += bust * 0.045 * band + pec * 0.018 * band;
        }
        if (z > 0.02 && ax < 0.025 && y > 1.22 && y < 1.34) {
          z -= pec * 0.012 * band;
        }
      }
      if (y > 0.98 && y < 1.16 && ax < 0.18) {
        const waistBand = Math.max(0, 1 - Math.abs(y - 1.07) / 0.09);
        x *= 1 + whr * 0.1 * waistBand;
      }
    }

    const torsoMesh =
      name.includes('torso') ||
      name.includes('tee') ||
      name.includes('shirt') ||
      name.includes('jacket') ||
      name.includes('hoodie') ||
      name.includes('tank') ||
      name.includes('trench') ||
      name.includes('briefs') ||
      name.includes('coat');
    if (torsoMesh && y > 1.02 && y < 1.24 && ax < 0.18) {
      const falloff = Math.max(0, 1 - Math.abs(y - 1.12) / 0.12);
      if (z > -0.01) {
        z += (belly * 0.11 + fat * 0.03) * falloff;
      }
      x *= 1 + (belly * 0.1 + fat * 0.04) * falloff;
    }

    if (region === 'pelvis' || name.includes('pelvis') || name.includes('short')) {
      x *= 1 + hip * 0.32 + gender * 0.14 + fat * 0.16;
      z *= 1 + hip * 0.16 + fat * 0.18;
    }

    if (region.startsWith('arm') || region.startsWith('fore') || region.startsWith('hand')) {
      const radial = 1 + fat * 0.32 + muscle * 0.26;
      const cx = side * (0.2 + shoulder * 0.04);
      x = cx + (x - cx) * radial;
      z *= radial;
      const shoulderY = 1.38;
      y = shoulderY + (y - shoulderY) * (1 + limb);
      x += side * shoulder * 0.035;
    }

    if (region.startsWith('thigh') || region.startsWith('calf') || region.startsWith('foot')) {
      const radial = 1 + fat * 0.34 + muscle * 0.2 + (region.startsWith('thigh') ? hip * 0.12 + gender * 0.08 : 0);
      const cx = side * 0.09;
      x = cx + (x - cx) * radial;
      z *= radial;
      const hipY = 0.9;
      y = hipY + (y - hipY) * (1 + limb * 1.15);
    }

    if (region === 'head' || region === 'neck') {
      x *= 1 + fat * 0.08 + age * 0.02;
      z *= 1 + fat * 0.06;
      y += age * -0.01;
      if (region === 'head' && z > 0.04 && y < 1.62) {
        z += 0.012;
      }
      if (age > 0) {
        y -= age * 0.015 * Math.max(0, 1.7 - y);
      }
    }

    y *= heightScale;
    x *= 0.98 + heightScale * 0.02;

    if (slouch > 0 && y > 0.9 * heightScale) {
      const t = Math.min(1, (y - 0.9 * heightScale) / (0.8 * heightScale));
      z += slouch * 0.2 * t * t;
      y -= slouch * 0.08 * t;
      if (region === 'head') {
        z += slouch * 0.07;
      }
    }

    if (age > 0.55 && (region.startsWith('arm') || region.startsWith('thigh') || region.startsWith('calf'))) {
      const thin = 1 - (age - 0.55) * 0.12;
      x *= thin;
    }

    out[i] = x;
    out[i + 1] = y;
    out[i + 2] = z;
  }
  return out;
}

function inflate(positions: Float32Array, normals: Float32Array, amount: number): Float32Array {
  const out = new Float32Array(positions.length);
  for (let i = 0; i < positions.length; i += 3) {
    out[i] = positions[i] + normals[i] * amount;
    out[i + 1] = positions[i + 1] + normals[i + 1] * amount;
    out[i + 2] = positions[i + 2] + normals[i + 2] * amount;
  }
  return out;
}

function toFloat32(values: number[]): Float32Array {
  return new Float32Array(values);
}

function toUint32(values: number[]): Uint32Array {
  return new Uint32Array(values);
}

function buildMorphTargets(name: string, baseZero: Float32Array): Record<MorphName, Float32Array> {
  const morphs = {} as Record<MorphName, Float32Array>;
  const zero = zeroMorphs();
  for (const morphName of MORPH_NAMES) {
    const posed = { ...zero, [morphName]: 1 };
    const deformed = applyMorphs(name, baseZero, posed);
    const delta = new Float32Array(baseZero.length);
    for (let i = 0; i < baseZero.length; i += 1) {
      delta[i] = deformed[i] - applyMorphs(name, baseZero, zero)[i];
    }
    morphs[morphName] = delta;
  }
  return morphs;
}

function pivotFor(name: string): Vec3 {
  if (name.includes('head') || name.includes('hair') || name.includes('hood')) return [0, 1.56, 0];
  if (name.includes('neck')) return [0, 1.5, 0];
  if (name.includes('upper_arm_L') || name.includes('sleeve_L') || (name.includes('_L') && name.includes('arm'))) {
    return [-0.168, 1.4, 0];
  }
  if (name.includes('upper_arm_R') || name.includes('sleeve_R') || (name.includes('_R') && name.includes('arm'))) {
    return [0.168, 1.4, 0];
  }
  if (name.includes('fore_L') || name.includes('hoodie_body_fore_L') || name.includes('jacket_body_fore_L') || name.includes('trench_body_fore_L')) {
    return [-0.172, 1.12, 0];
  }
  if (name.includes('fore_R') || name.includes('hoodie_body_fore_R') || name.includes('jacket_body_fore_R') || name.includes('trench_body_fore_R')) {
    return [0.172, 1.12, 0];
  }
  if (name.includes('hand_L')) return [-0.174, 0.86, 0];
  if (name.includes('hand_R')) return [0.174, 0.86, 0];
  if (name.includes('thigh_L') || name.includes('short_body_thigh_L') || name.includes('briefs_body_thigh_L')) {
    return [-0.09, 0.9, 0];
  }
  if (name.includes('thigh_R') || name.includes('short_body_thigh_R') || name.includes('briefs_body_thigh_R')) {
    return [0.09, 0.9, 0];
  }
  if (name.includes('calf_L') || (name.includes('_L') && (name.includes('jogger') || name.includes('jeans') || name.includes('trousers') || name.includes('pant')))) {
    if (name.includes('calf')) return [-0.09, 0.5, 0];
    return [-0.09, 0.9, 0];
  }
  if (name.includes('calf_R') || (name.includes('_R') && (name.includes('jogger') || name.includes('jeans') || name.includes('trousers') || name.includes('pant')))) {
    if (name.includes('calf')) return [0.09, 0.5, 0];
    return [0.09, 0.9, 0];
  }
  if (name.includes('foot_L') || name.includes('shoe_body_foot_L')) return [-0.09, 0.1, 0];
  if (name.includes('foot_R') || name.includes('shoe_body_foot_R')) return [0.09, 0.1, 0];
  return [0, 0.9, 0];
}

function finishMesh(
  name: string,
  raw: MeshAccum,
  material: MaterialKind,
  outfitLayer: boolean,
  inflateAmount = 0,
): BuiltMesh {
  let positions = toFloat32(raw.positions);
  const indices = toUint32(raw.indices);
  let normals = computeNormals(positions, indices);
  if (inflateAmount > 0) {
    positions = inflate(positions, normals, inflateAmount);
    normals = computeNormals(positions, indices);
  }
  const zero = zeroMorphs();
  const base = applyMorphs(name, positions, zero);
  const baseNormals = computeNormals(base, indices);
  return {
    name,
    sourcePositions: positions,
    positions: base,
    normals: baseNormals,
    uvs: toFloat32(raw.uvs),
    indices,
    morphs: buildMorphTargets(name, positions),
    material,
    outfitLayer,
    pivot: pivotFor(name),
  };
}

function torsoRings(extra = 0): Ring[] {
  return [
    { cx: 0, cy: 0.9, cz: 0, rx: 0.13 + extra, rz: 0.1 + extra },
    { cx: 0, cy: 0.98, cz: 0.005, rx: 0.145 + extra, rz: 0.108 + extra },
    { cx: 0, cy: 1.08, cz: 0.01, rx: 0.132 + extra, rz: 0.1 + extra },
    { cx: 0, cy: 1.18, cz: 0.012, rx: 0.128 + extra, rz: 0.098 + extra },
    { cx: 0, cy: 1.28, cz: 0.01, rx: 0.15 + extra, rz: 0.108 + extra },
    { cx: 0, cy: 1.38, cz: 0.004, rx: 0.188 + extra, rz: 0.112 + extra },
    { cx: 0, cy: 1.46, cz: 0, rx: 0.17 + extra, rz: 0.1 + extra },
    { cx: 0, cy: 1.5, cz: 0, rx: 0.07 + extra * 0.4, rz: 0.06 + extra * 0.4 },
  ];
}

function limbRings(
  x: number,
  y0: number,
  y1: number,
  r0: number,
  r1: number,
  z = 0,
  count = 6,
): Ring[] {
  const rings: Ring[] = [];
  for (let i = 0; i < count; i += 1) {
    const t = i / (count - 1);
    const y = y0 + (y1 - y0) * t;
    const r = r0 + (r1 - r0) * t;
    rings.push({ cx: x, cy: y, cz: z, rx: r, rz: r * 0.92 });
  }
  return rings;
}

function buildBody(): BuiltMesh[] {
  const meshes: BuiltMesh[] = [];

  const torso = accum();
  addLoft(torso, torsoRings(), SEGS, true, false);
  meshes.push(finishMesh('body_torso', torso, 'skin', false));

  const neck = accum();
  addLoft(
    neck,
    [
      { cx: 0, cy: 1.49, cz: 0, rx: 0.048, rz: 0.046 },
      { cx: 0, cy: 1.56, cz: 0.004, rx: 0.044, rz: 0.042 },
    ],
    SEGS,
    false,
    false,
  );
  meshes.push(finishMesh('body_neck', neck, 'skin', false));

  const head = accum();
  addSphere(head, 0, 1.64, 0.01, 0.092, 0.112, 0.1, 20, 14);
  meshes.push(finishMesh('body_head', head, 'skin', false));

  const hair = accum();
  addLoft(
    hair,
    [
      { cx: 0, cy: 1.67, cz: -0.06, rx: 0.086, rz: 0.05 },
      { cx: 0, cy: 1.72, cz: -0.045, rx: 0.092, rz: 0.062 },
      { cx: 0, cy: 1.76, cz: -0.025, rx: 0.055, rz: 0.042 },
      { cx: 0, cy: 1.782, cz: -0.012, rx: 0.016, rz: 0.014 },
    ],
    16,
    false,
    true,
  );
  meshes.push(finishMesh('body_hair', hair, 'hair', false));

  for (const side of [-1, 1] as const) {
    const eye = accum();
    addSphere(eye, side * 0.034, 1.658, 0.098, 0.016, 0.012, 0.01, 10, 8);
    meshes.push(finishMesh(`body_eye_${side < 0 ? 'L' : 'R'}`, eye, 'hair', false));
  }

  for (const side of [-1, 1] as const) {
    const tag = side < 0 ? 'L' : 'R';
    const upper = accum();
    addLoft(upper, limbRings(side * 0.168, 1.43, 1.12, 0.052, 0.044), 14, true, false);
    meshes.push(finishMesh(`body_upper_arm_${tag}`, upper, 'skin', false));

    const fore = accum();
    addLoft(fore, limbRings(side * 0.172, 1.12, 0.86, 0.04, 0.032), 14, false, false);
    meshes.push(finishMesh(`body_fore_${tag}`, fore, 'skin', false));

    const hand = accum();
    addSphere(hand, side * 0.174, 0.81, 0.01, 0.03, 0.044, 0.02, 12, 8);
    meshes.push(finishMesh(`body_hand_${tag}`, hand, 'skin', false));

    const thigh = accum();
    addLoft(thigh, limbRings(side * 0.09, 0.9, 0.5, 0.07, 0.052), 14, true, false);
    meshes.push(finishMesh(`body_thigh_${tag}`, thigh, 'skin', false));

    const calf = accum();
    addLoft(calf, limbRings(side * 0.09, 0.5, 0.1, 0.05, 0.034), 14, false, false);
    meshes.push(finishMesh(`body_calf_${tag}`, calf, 'skin', false));

    const foot = accum();
    addLoft(
      foot,
      [
        { cx: side * 0.09, cy: 0.08, cz: 0.01, rx: 0.038, rz: 0.05 },
        { cx: side * 0.09, cy: 0.035, cz: 0.05, rx: 0.04, rz: 0.09 },
        { cx: side * 0.09, cy: 0.02, cz: 0.07, rx: 0.036, rz: 0.1 },
      ],
      12,
      true,
      true,
    );
    meshes.push(finishMesh(`body_foot_${tag}`, foot, 'skin', false));
  }

  return meshes;
}

function clothFromBody(body: BuiltMesh, name: string, material: MaterialKind, amount: number): BuiltMesh {
  const sourceNormals = computeNormals(body.sourcePositions, body.indices);
  const inflated = inflate(body.sourcePositions, sourceNormals, amount);
  const raw: MeshAccum = {
    positions: Array.from(inflated),
    uvs: Array.from(body.uvs),
    indices: Array.from(body.indices),
  };
  const cloth = finishMesh(name, raw, material, true, 0);
  cloth.pivot = body.pivot;
  return cloth;
}

function extractRegion(body: BuiltMesh[], names: string[]): BuiltMesh[] {
  return body.filter((mesh) => names.includes(mesh.name));
}

export function buildCharacterMeshes(outfit: OutfitId): BuiltMesh[] {
  const body = buildBody();
  const clothes: BuiltMesh[] = [];
  const torso = body.find((m) => m.name === 'body_torso')!;
  const arms = extractRegion(body, [
    'body_upper_arm_L',
    'body_upper_arm_R',
    'body_fore_L',
    'body_fore_R',
  ]);
  const legs = extractRegion(body, [
    'body_thigh_L',
    'body_thigh_R',
    'body_calf_L',
    'body_calf_R',
  ]);
  const feet = extractRegion(body, ['body_foot_L', 'body_foot_R']);

  const addCloth = (src: BuiltMesh, name: string, material: MaterialKind, amount: number) => {
    clothes.push(clothFromBody(src, name, material, amount));
  };

  if (outfit === 'minimal_base') {
    const briefs = accum();
    addLoft(
      briefs,
      [
        { cx: 0, cy: 0.9, cz: 0, rx: 0.142, rz: 0.112 },
        { cx: 0, cy: 0.98, cz: 0.004, rx: 0.15, rz: 0.116 },
        { cx: 0, cy: 1.05, cz: 0.006, rx: 0.138, rz: 0.108 },
      ],
      SEGS,
      true,
      false,
    );
    clothes.push(finishMesh('cloth_briefs', briefs, 'cloth', true, 0.008));
  }

  if (outfit === 'casual_tee_jeans') {
    addCloth(torso, 'cloth_tee', 'shirt', 0.016);
    addCloth(arms[0], 'cloth_tee_sleeve_L', 'shirt', 0.014);
    addCloth(arms[1], 'cloth_tee_sleeve_R', 'shirt', 0.014);
    for (const leg of legs) addCloth(leg, `cloth_jeans_${leg.name}`, 'cloth', 0.014);
    for (const foot of feet) addCloth(foot, `cloth_shoe_${foot.name}`, 'shoe', 0.012);
  }

  if (outfit === 'business_suit') {
    addCloth(torso, 'cloth_shirt', 'shirt', 0.012);
    addCloth(torso, 'cloth_jacket', 'cloth', 0.024);
    for (const arm of arms) addCloth(arm, `cloth_jacket_${arm.name}`, 'cloth', 0.02);
    for (const leg of legs) addCloth(leg, `cloth_trousers_${leg.name}`, 'cloth', 0.014);
    for (const foot of feet) addCloth(foot, `cloth_shoe_${foot.name}`, 'shoe', 0.012);
  }

  if (outfit === 'hoodie_joggers') {
    addCloth(torso, 'cloth_hoodie', 'cloth', 0.026);
    for (const arm of arms) addCloth(arm, `cloth_hoodie_${arm.name}`, 'cloth', 0.022);
    const hood = body.find((m) => m.name === 'body_head')!;
    addCloth(hood, 'cloth_hood', 'cloth', 0.028);
    for (const leg of legs) addCloth(leg, `cloth_jogger_${leg.name}`, 'cloth', 0.016);
    for (const foot of feet) addCloth(foot, `cloth_shoe_${foot.name}`, 'shoe', 0.012);
  }

  if (outfit === 'sport_set') {
    addCloth(torso, 'cloth_tank', 'shirt', 0.014);
    for (const leg of extractRegion(body, ['body_thigh_L', 'body_thigh_R'])) {
      addCloth(leg, `cloth_short_${leg.name}`, 'cloth', 0.013);
    }
    for (const foot of feet) addCloth(foot, `cloth_shoe_${foot.name}`, 'shoe', 0.012);
  }

  if (outfit === 'trench_coat') {
    addCloth(torso, 'cloth_trench_shirt', 'shirt', 0.012);
    addCloth(torso, 'cloth_trench', 'cloth', 0.03);
    for (const arm of arms) addCloth(arm, `cloth_trench_${arm.name}`, 'cloth', 0.024);
    const coatSkirt = accum();
    addLoft(
      coatSkirt,
      [
        { cx: 0, cy: 0.92, cz: 0, rx: 0.17, rz: 0.13 },
        { cx: 0, cy: 0.7, cz: 0.01, rx: 0.2, rz: 0.15 },
        { cx: 0, cy: 0.48, cz: 0.015, rx: 0.22, rz: 0.16 },
      ],
      SEGS,
      false,
      false,
    );
    clothes.push(finishMesh('cloth_trench_skirt', coatSkirt, 'cloth', true, 0.01));
    for (const leg of legs) addCloth(leg, `cloth_trench_pant_${leg.name}`, 'cloth', 0.014);
    for (const foot of feet) addCloth(foot, `cloth_shoe_${foot.name}`, 'shoe', 0.012);
  }

  return [...body, ...clothes];
}

export function applyMorphState(mesh: BuiltMesh, morphs: MorphState): Float32Array {
  const out = new Float32Array(mesh.positions.length);
  out.set(mesh.positions);
  for (const name of MORPH_NAMES) {
    const delta = mesh.morphs[name];
    const bipolar = name === 'face_depth' || name === 'brow_depth' || name === 'nose_projection' || name === 'cheek_prominence' || name === 'jaw_sharpness' || name === 'chest_volume' || name === 'bust_size' || name === 'pectoral_definition' || name === 'ribcage_width' || name === 'waist_hip_ratio';
    const w = bipolar ? (morphs[name] - 0.5) * 2 : morphs[name];
    if (!w) continue;
    for (let i = 0; i < out.length; i += 1) {
      out[i] += delta[i] * w;
    }
  }
  return out;
}

export function morphDeltaMagnitude(mesh: BuiltMesh, morph: MorphName): number {
  const delta = mesh.morphs[morph];
  let sum = 0;
  for (let i = 0; i < delta.length; i += 1) sum += Math.abs(delta[i]);
  return sum;
}

export function isBodyPartVisible(outfit: OutfitId, name: string): boolean {
  if (!name.startsWith('body_')) return true;
  if (name.includes('head') || name.includes('hair') || name.includes('eye') || name.includes('neck') || name.includes('hand')) {
    return true;
  }
  if (outfit === 'minimal_base') return true;
  if (name.includes('torso')) return false;
  if (name.includes('foot')) return false;
  if (outfit === 'sport_set') {
    if (name.includes('upper_arm') || name.includes('fore') || name.includes('calf')) return true;
    return false;
  }
  if (outfit === 'casual_tee_jeans') {
    if (name.includes('fore')) return true;
    return false;
  }
  return false;
}
