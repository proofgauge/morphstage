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
  jointMorphs?: string[];
  jointMorphSlouch?: string;
  correctives: string[];
  anatomy: string[];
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
  jointMorphs?: Record<string, Float32Array>;
  jointParent: Int16Array;
  morphs: Record<string, Float32Array>;
  correctives: Record<string, Float32Array>;
  anatomy: Record<string, Float32Array>;
  masks: Record<string, Uint8Array>;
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
  const jointMorphs = readJointMorphs(manifest, body, j);
  validateJointSlouch(manifest, jointBind, jointMorphs);
  const correctives: Record<string, Float32Array> = {};
  for (const name of manifest.correctives) correctives[name] = f32(body, manifest.chunks[`corr_${name}`], [v, 3]);
  const anatomy: Record<string, Float32Array> = {};
  for (const name of manifest.anatomy) anatomy[name] = f32(body, manifest.chunks[`anat_${name}`], [v]);
  const partMeshes: Record<string, Uint32Array> = {};
  for (const name of ['skin', 'eye', 'cornea', 'teeth', 'tongue']) {
    const spec = manifest.parts[`idx_${name}`];
    const array = u32(parts, spec);
    if (spec.shape.length !== 1 || array.length % 3 || array.some((index) => index >= v)) {
      throw new Error('Invalid GNM part indices.');
    }
    partMeshes[name] = array;
  }
  return {
    manifest,
    positions,
    normals,
    uvs,
    indices,
    skinIndex,
    skinWeight,
    jointBind,
    jointMorphs,
    jointParent,
    morphs,
    correctives,
    anatomy,
    masks: {
      skin: u8(body, manifest.chunks.mask_skin, [v]),
      eye: u8(body, manifest.chunks.mask_eye, [v]),
      cornea: u8(body, manifest.chunks.mask_cornea, [v]),
      teeth: u8(body, manifest.chunks.mask_teeth, [v]),
      tongue: u8(body, manifest.chunks.mask_tongue, [v]),
      head: u8(body, manifest.chunks.mask_head, [v]),
    },
    parts: partMeshes,
    rig,
  };
}

// Optional extension is all-or-none, not a silent partial rig.
export function readJointMorphs(manifest: Pick<GnmManifest, 'morphs' | 'chunks' | 'jointMorphs'>, body: ArrayBuffer, joints: number): Record<string, Float32Array> {
  const present = Object.keys(manifest.chunks).filter(name => name.startsWith('joint_morph_'));
  if (!Object.prototype.hasOwnProperty.call(manifest, 'jointMorphs')) {
    if (present.length) throw new Error('Undeclared joint morph chunks.');
    return {};
  }
  const names = manifest.jointMorphs;
  if (!Array.isArray(names) || names.length !== manifest.morphs.length
    || names.some((name, i) => name !== manifest.morphs[i])
    || present.length !== names.length
    || names.some(name => !Object.prototype.hasOwnProperty.call(manifest.chunks, `joint_morph_${name}`))) {
    throw new Error('Incomplete or incompatible joint morph endpoint table.');
  }
  const result: Record<string, Float32Array> = {};
  for (const name of names) result[name] = f32(body, manifest.chunks[`joint_morph_${name}`], [joints, 3]);
  return result;
}

/** Marked packs must contain the authored full endpoint, never a second
 * runtime rotation. Unmarked legacy packs keep their exact joint data. */
export function validateJointSlouch(
  manifest: Pick<GnmManifest, 'jointMorphSlouch'>,
  jointBind: Float32Array,
  jointMorphs: Record<string, Float32Array>,
): void {
  if (!Object.prototype.hasOwnProperty.call(manifest, 'jointMorphSlouch')) return;
  const delta = jointMorphs.posture_slouch;
  if (manifest.jointMorphSlouch !== 'mesh-full-endpoint-v1'
      || !delta || delta.length !== jointBind.length || jointBind.length % 3) {
    throw new Error('Invalid or unsupported joint slouch endpoint convention.');
  }
  const pivot = 1.05, pivot32 = Math.fround(pivot);
  const cy = Math.cos(.28), sy = Math.sin(.28);
  for (let i = 0; i < jointBind.length; i += 3) {
    const y0 = jointBind[i + 1], z0 = jointBind[i + 2];
    let ey = 0, ez = 0;
    if (y0 > pivot32) {
      // Mirror the source float32 subtraction and float64 endpoint math.
      const y = Math.fround(y0 - pivot32);
      ey = Math.fround(Math.fround(pivot + y*cy - z0*sy) - y0);
      ez = Math.fround(Math.fround(y*sy + z0*cy) - z0);
    }
    if (!(Math.abs(delta[i]) <= 2e-7)
        || !(Math.abs(delta[i + 1] - ey) <= 2e-7)
        || !(Math.abs(delta[i + 2] - ez) <= 2e-7)) {
      throw new Error('Joint slouch endpoint does not match the authored mesh endpoint.');
    }
  }
}

const BIPOLAR_MORPHS = new Set([
  'face_depth', 'brow_depth', 'nose_projection', 'cheek_prominence', 'jaw_sharpness',
  'chest_volume', 'bust_size', 'pectoral_definition', 'ribcage_width', 'waist_hip_ratio',
]);

function morphWeight(name: string, morphs: Record<string, number>): number {
  const bipolar = BIPOLAR_MORPHS.has(name);
  const raw = morphs[name] ?? (bipolar ? 0.5 : 0);
  return bipolar ? (raw - 0.5) * 2 : raw;
}

/** Same identity-weight convention as skin morphs, never pose correctives. */
export function applyJointMorphs(asset: Pick<GnmAsset, 'jointBind' | 'jointMorphs'>, morphs: Record<string, number>): Float32Array {
  const bind = asset.jointBind.slice();
  for (const [name, delta] of Object.entries(asset.jointMorphs ?? {})) {
    const weight = morphWeight(name, morphs);
    if (!weight) continue;
    // Match NumPy float32 multiply then add, rather than double/fused arithmetic.
    const w = Math.fround(weight);
    for (let i = 0; i < bind.length; i += 1) bind[i] += Math.fround(delta[i] * w);
  }
  return bind;
}

export function applyMorphs(
  asset: Pick<GnmAsset, 'positions' | 'morphs' | 'correctives'>,
  morphs: Record<string, number>,
  extras: Record<string, number>,
): Float32Array {
  const out = asset.positions.slice();
  for (const [name, delta] of Object.entries(asset.morphs)) {
    const w = morphWeight(name, morphs);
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
