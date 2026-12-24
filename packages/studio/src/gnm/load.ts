import facialGroupSpec from '../../../../schema/facial-groom-groups.json' with { type: 'json' };

export interface ChunkSpec {
  offset: number;
  bytes: number;
  dtype: string;
  shape: number[];
}

export interface GnmManifest {
  schema: string;
  vertexCount: number;
  triangleCount: number;
  jointCount: number;
  jointNames: string[];
  morphs: string[];
  correctives: string[];
  anatomy: string[];
  sourceWeightsSha256?: string;
  facialGroomGroups?: string[];
  chunks: Record<string, ChunkSpec>;
  parts: Record<string, ChunkSpec>;
}

export interface GnmAsset {
  manifest: GnmManifest;
  positions: Float32Array;
  normals: Float32Array;
  uvs: Float32Array;
  indices: Uint32Array;
  skinIndex: Uint16Array;
  skinWeight: Float32Array;
  jointBind: Float32Array;
  eyeBind?: { ids: [number, number]; deltas: Float32Array; neutral: Float32Array };
  jointParent: Int16Array;
  morphs: Record<string, Float32Array>;
  correctives: Record<string, Float32Array>;
  anatomy: Record<string, Float32Array>;
  masks: Record<string, Uint8Array>;
  facialGroomGroups?: Record<string, Uint8Array>;
  parts: Record<string, Uint32Array>;
  rig: {
    rom: Record<string, { flex: [number, number]; yaw: [number, number]; roll: [number, number] }>;
    scapulohumeral: { onset_deg: number; ratio: number };
  };
}

const REPAIR = 'Run tools/export_gnm.py with verified official Body 4.0 weights, then retry.';
const BYTE_SIZE: Record<string, number> = { float32: 4, uint32: 4, uint16: 2, int16: 2, uint8: 1 };

function readChunk(buffer: ArrayBuffer, spec: ChunkSpec, dtype: string, shape?: number[]): ArrayBuffer {
  const size = BYTE_SIZE[dtype];
  if (
    !spec || spec.dtype !== dtype || !Number.isSafeInteger(spec.offset)
    || !Number.isSafeInteger(spec.bytes) || spec.offset < 0 || spec.bytes < 0
    || spec.offset % size !== 0 || !Array.isArray(spec.shape)
    || spec.shape.length < 1 || spec.shape.length > 3
    || spec.shape.some((dim) => !Number.isSafeInteger(dim) || dim < 0)
    || (shape && (shape.length !== spec.shape.length || shape.some((dim, i) => dim !== spec.shape[i])))
  ) {
    throw new Error('Invalid GNM chunk layout.');
  }
  const expected = spec.shape.reduce((count, dim) => count * dim, size);
  if (!Number.isSafeInteger(expected) || expected !== spec.bytes || spec.offset + spec.bytes > buffer.byteLength) {
    throw new Error('Truncated or inconsistent GNM binary chunk.');
  }
  return buffer.slice(spec.offset, spec.offset + spec.bytes);
}

function f32(buffer: ArrayBuffer, spec: ChunkSpec, shape: number[]): Float32Array {
  const array = new Float32Array(readChunk(buffer, spec, 'float32', shape));
  if (array.some((value) => !Number.isFinite(value))) throw new Error('Non-finite GNM data.');
  return array;
}
function u32(buffer: ArrayBuffer, spec: ChunkSpec, shape?: number[]): Uint32Array {
  return new Uint32Array(readChunk(buffer, spec, 'uint32', shape));
}
function u16(buffer: ArrayBuffer, spec: ChunkSpec, shape: number[]): Uint16Array {
  return new Uint16Array(readChunk(buffer, spec, 'uint16', shape));
}
function i16(buffer: ArrayBuffer, spec: ChunkSpec, shape: number[]): Int16Array {
  return new Int16Array(readChunk(buffer, spec, 'int16', shape));
}
function u8(buffer: ArrayBuffer, spec: ChunkSpec, shape: number[]): Uint8Array {
  return new Uint8Array(readChunk(buffer, spec, 'uint8', shape));
}

/** Explicit opt-in data; legacy packs have no inferred or partial group masks. */
export function readFacialGroomGroups(manifest: GnmManifest, body: ArrayBuffer): Record<string, Uint8Array> | undefined {
  const prefix = facialGroupSpec.prefix;
  const names = facialGroupSpec.groups;
  const supplied = Object.keys(manifest.chunks).filter(name => name.startsWith(prefix));
  if (!Object.prototype.hasOwnProperty.call(manifest,'facialGroomGroups')) {
    if (supplied.length) throw new Error('Undeclared facial groom group chunks.');
    return undefined;
  }
  const declared = manifest.facialGroomGroups;
  if (!Array.isArray(declared) || declared.length !== names.length
      || names.some((name,i)=>declared[i]!==name)
      || manifest.sourceWeightsSha256 !== facialGroupSpec.sourceWeightsSha256
      || supplied.length !== names.length || names.some(name=>!supplied.includes(prefix+name))) {
    throw new Error('Incomplete or incompatible facial groom group declaration.');
  }
  const result: Record<string,Uint8Array> = {};
  for (const name of names) {
    const mask = u8(body,manifest.chunks[prefix+name],[manifest.vertexCount]);
    if (mask.some(v=>v>1) || !mask.some(v=>v===1)) throw new Error('Invalid facial groom selection mask.');
    result[name]=mask;
  }
  return result;
}

function validNames(names: unknown): names is string[] {
  return Array.isArray(names) && names.length > 0 && names.every((name) => (
    typeof name === 'string' && /^[a-zA-Z][a-zA-Z0-9_]*$/.test(name)
    && name !== 'constructor' && name !== 'prototype'
  )) && new Set(names).size === names.length;
}

async function fetchPackFile(path: string): Promise<Response> {
  const response = await fetch(path, { redirect: 'error', cache: 'no-cache' });
  if (!response.ok || response.headers.get('content-type')?.toLowerCase().includes('text/html')) {
    throw new Error(`GNM runtime file unavailable: ${path}. ${REPAIR}`);
  }
  return response;
}

let cached: Promise<GnmAsset> | null = null;

export function loadGnmAsset(): Promise<GnmAsset> {
  if (!cached) {
    cached = loadGnmAssetUncached().catch((error: unknown) => {
      cached = null;
      const message = error instanceof Error ? error.message : '';
      if (message.startsWith('GNM runtime file unavailable:')) throw error;
      throw new Error(`Invalid or incomplete GNM runtime pack. ${REPAIR}`);
    });
  }
  return cached;
}

async function loadGnmAssetUncached(): Promise<GnmAsset> {
  const [manifest, body, parts, rig] = await Promise.all([
    fetchPackFile('/gnm/body.json').then((r) => r.json() as Promise<GnmManifest>),
    fetchPackFile('/gnm/body.bin').then((r) => r.arrayBuffer()),
    fetchPackFile('/gnm/parts.bin').then((r) => r.arrayBuffer()),
    fetchPackFile('/gnm/rig.json').then((r) => r.json()),
  ]);
  const v = manifest.vertexCount;
  const t = manifest.triangleCount;
  const j = manifest.jointCount;
  if (
    manifest.schema !== 'morphstage.gnm.v1' || ![v, t, j].every((n) => Number.isSafeInteger(n) && n > 0)
    || !validNames(manifest.jointNames) || manifest.jointNames.length !== j
    || !validNames(manifest.morphs) || !validNames(manifest.correctives) || !validNames(manifest.anatomy)
    || !manifest.chunks || !manifest.parts || !rig
    || !rig.rom || typeof rig.rom !== 'object' || !rig.scapulohumeral
    || typeof rig.scapulohumeral !== 'object'
    || !Array.isArray(rig.jointNames) || rig.jointNames.length !== j
    || manifest.jointNames.some((name, index) => rig.jointNames[index] !== name)
  ) {
    throw new Error('Invalid GNM manifest or rig.');
  }

  const positions = f32(body, manifest.chunks.positions, [v, 3]);
  const normals = f32(body, manifest.chunks.normals, [v, 3]);
  const uvs = f32(body, manifest.chunks.uvs, [v, 2]);
  const indices = u32(body, manifest.chunks.indices, [t * 3]);
  const skinIndex = u16(body, manifest.chunks.skinIndex, [v, 4]);
  const skinWeight = f32(body, manifest.chunks.skinWeight, [v, 4]);
  const jointBind = f32(body, manifest.chunks.jointBind, [j, 3]);
  const jointParent = i16(body, manifest.chunks.jointParent, [j]);
  if (
    indices.some((index) => index >= v) || skinIndex.some((index) => index >= j)
    || jointParent.some((parent, index) => index === 0 ? parent !== -1 : parent < 0 || parent >= index)
    || !Array.isArray(rig.parents) || rig.parents.length !== j
    || jointParent.some((parent, index) => rig.parents[index] !== parent)
  ) {
    throw new Error('Invalid GNM geometry indices or joint hierarchy.');
  }

  const morphs: Record<string, Float32Array> = {};
  for (const name of manifest.morphs) morphs[name] = f32(body, manifest.chunks[`morph_${name}`], [v, 3]);
  const correctives: Record<string, Float32Array> = {};
  for (const name of manifest.correctives) correctives[name] = f32(body, manifest.chunks[`corr_${name}`], [v, 3]);
  const anatomy: Record<string, Float32Array> = {};
  for (const name of manifest.anatomy) anatomy[name] = f32(body, manifest.chunks[`anat_${name}`], [v]);
  const facialGroomGroups=readFacialGroomGroups(manifest,body);
  const partMeshes: Record<string, Uint32Array> = {};
  for (const name of ['skin', 'eye', 'cornea', 'teeth', 'tongue']) {
    const spec = manifest.parts[`idx_${name}`];
    const array = u32(parts, spec);
    if (spec.shape.length !== 1 || array.length % 3 || array.some((index) => index >= v)) {
      throw new Error('Invalid GNM part indices.');
    }
    partMeshes[name] = array;
  }
  const masks: Record<string, Uint8Array> = {
    skin: u8(body, manifest.chunks.mask_skin, [v]),
    eye: u8(body, manifest.chunks.mask_eye, [v]),
    cornea: u8(body, manifest.chunks.mask_cornea, [v]),
    teeth: u8(body, manifest.chunks.mask_teeth, [v]),
    tongue: u8(body, manifest.chunks.mask_tongue, [v]),
    head: u8(body, manifest.chunks.mask_head, [v]),
    iris: u8(body, manifest.chunks.mask_iris, [v]),
  };
  if (masks.iris.some((value, i) => value > 1 || (value && !masks.eye[i]))) {
    throw new Error('GNM iris is outside the eye interior.');
  }
  if (Object.prototype.hasOwnProperty.call(manifest.chunks, 'mask_pupil')) {
    const pupil = u8(body, manifest.chunks.mask_pupil, [v]);
    if (!pupil.some((value) => value === 1) || pupil.some((value, i) => value > 1 || (value && !masks.iris[i]))) {
      throw new Error('Invalid GNM pupil source mask.');
    }
    masks.pupil = pupil;
  }
  let eyeBind: GnmAsset['eyeBind'];
  if (Object.prototype.hasOwnProperty.call(manifest.chunks, 'eyeBindDeltas')) {
    if ('jointMorphs' in manifest || Object.keys(manifest.chunks).some(k => k.startsWith('joint_morph_'))) {
      throw new Error('Ambiguous full-rig and ocular bind extensions.');
    }
    const ids: [number, number] = [manifest.jointNames.indexOf('left_eye'), manifest.jointNames.indexOf('right_eye')];
    const visible = new Uint8Array(v);
    for (const part of ['eye', 'cornea']) for (const index of partMeshes[part]) visible[index] = 1;
    if (visible.some((value, i) => !!value !== !!(masks.eye[i] || masks.cornea[i]))
        || ['skin', 'teeth', 'tongue'].some(part => partMeshes[part].some(i => visible[i] !== 0))) {
      throw new Error('Ocular masks disagree with rendered part geometry.');
    }
    for (const i of ids) {
      if (i < 0 || jointParent.includes(i)) throw new Error('Eye pivot must belong to a leaf joint.');
      let used = false;
      for (let k = 0; k < skinIndex.length; k++) {
        if (skinIndex[k] !== i || skinWeight[k] === 0) continue;
        used = true;
        if (!masks.eye[k >> 2] && !masks.cornea[k >> 2]) throw new Error('Eye pivot weights affect nonocular geometry.');
      }
      if (!used) throw new Error('Eye pivot has no ocular weights.');
    }
    eyeBind = { ids, neutral: jointBind, deltas: f32(body, manifest.chunks.eyeBindDeltas, [manifest.morphs.length, 2, 3]) };
  }
  return {
    manifest,
    eyeBind,
    positions,
    normals,
    uvs,
    indices,
    skinIndex,
    skinWeight,
    jointBind,
    jointParent,
    morphs,
    correctives,
    anatomy,
    masks,
    ...(facialGroomGroups ? { facialGroomGroups } : {}),
    parts: partMeshes,
    rig,
  };
}

const bipolar = new Set([
  'face_depth',
  'brow_depth',
  'nose_projection',
  'cheek_prominence',
  'jaw_sharpness',
  'chest_volume',
  'bust_size',
  'pectoral_definition',
  'ribcage_width',
  'waist_hip_ratio',
]);

/** Landmarks attached to neutral source positions must not use actor eye pivots. */
export function neutralJointBind(asset: GnmAsset): Float32Array {
  return asset.eyeBind?.neutral ?? asset.jointBind;
}

export function actorEyeAsset(asset: GnmAsset, morphs: Record<string, number>): GnmAsset {
  if (!asset.eyeBind) return asset;
  const { ids, deltas } = asset.eyeBind;
  const bind = asset.eyeBind.neutral.slice();
  asset.manifest.morphs.forEach((name, m) => {
    const x = morphs[name] ?? (bipolar.has(name) ? 0.5 : 0);
    const w = Math.fround(bipolar.has(name) ? (x - 0.5) * 2 : x);
    if (!Number.isFinite(w)) throw new Error('Non-finite GNM eye bind weight.');
    if (!w) return;
    for (let side = 0; side < 2; side++) for (let axis = 0; axis < 3; axis++) {
      bind[ids[side] * 3 + axis] += Math.fround(deltas[m * 6 + side * 3 + axis] * w);
    }
  });
  // Individual finite f32 endpoints can still overflow when combined.
  if (bind.some(value => !Number.isFinite(value))) throw new Error('Non-finite GNM actor eye bind.');
  return { ...asset, jointBind: bind };
}

export function applyMorphs(
  asset: GnmAsset,
  morphs: Record<string, number>,
  extras: Record<string, number>,
): Float32Array {
  const out = asset.positions.slice();
  for (const [name, delta] of Object.entries(asset.morphs)) {
    const raw = morphs[name] ?? (bipolar.has(name) ? 0.5 : 0);
    const w = bipolar.has(name) ? (raw - 0.5) * 2 : raw;
    if (!w) continue;
    for (let i = 0; i < out.length; i += 1) out[i] += delta[i] * w;
  }
  for (const [name, delta] of Object.entries(asset.correctives)) {
    const w = extras[name] ?? 0;
    if (!w) continue;
    for (let i = 0; i < out.length; i += 1) out[i] += delta[i] * w;
  }
  return out;
}
