export interface ChunkSpec {
  offset: number;
  bytes: number;
  dtype: string;
  shape: number[];
}

export interface GnmManifest {
  vertexCount: number;
  jointCount: number;
  jointNames: string[];
  morphs: string[];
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

function readChunk(buffer: ArrayBuffer, spec: ChunkSpec): ArrayBuffer {
  return buffer.slice(spec.offset, spec.offset + spec.bytes);
}

function f32(buffer: ArrayBuffer, spec: ChunkSpec): Float32Array {
  return new Float32Array(readChunk(buffer, spec));
}
function u32(buffer: ArrayBuffer, spec: ChunkSpec): Uint32Array {
  return new Uint32Array(readChunk(buffer, spec));
}
function u16(buffer: ArrayBuffer, spec: ChunkSpec): Uint16Array {
  return new Uint16Array(readChunk(buffer, spec));
}
function i16(buffer: ArrayBuffer, spec: ChunkSpec): Int16Array {
  return new Int16Array(readChunk(buffer, spec));
}
function u8(buffer: ArrayBuffer, spec: ChunkSpec): Uint8Array {
  return new Uint8Array(readChunk(buffer, spec));
}

let cached: Promise<GnmAsset> | null = null;

export function loadGnmAsset(): Promise<GnmAsset> {
  if (!cached) cached = loadGnmAssetUncached();
  return cached;
}

async function loadGnmAssetUncached(): Promise<GnmAsset> {
  const [manifest, body, parts, rig] = await Promise.all([
    fetch('/gnm/body.json').then((r) => r.json() as Promise<GnmManifest>),
    fetch('/gnm/body.bin').then((r) => r.arrayBuffer()),
    fetch('/gnm/parts.bin').then((r) => r.arrayBuffer()),
    fetch('/gnm/rig.json').then((r) => r.json()),
  ]);
  const morphs: Record<string, Float32Array> = {};
  for (const name of manifest.morphs) morphs[name] = f32(body, manifest.chunks[`morph_${name}`]);
  const correctives: Record<string, Float32Array> = {};
  for (const name of manifest.correctives) correctives[name] = f32(body, manifest.chunks[`corr_${name}`]);
  const anatomy: Record<string, Float32Array> = {};
  for (const name of manifest.anatomy) anatomy[name] = f32(body, manifest.chunks[`anat_${name}`]);
  const partMeshes: Record<string, Uint32Array> = {};
  for (const [key, spec] of Object.entries(manifest.parts)) {
    partMeshes[key.replace(/^idx_/, '')] = u32(parts, spec);
  }
  return {
    manifest,
    positions: f32(body, manifest.chunks.positions),
    normals: f32(body, manifest.chunks.normals),
    uvs: f32(body, manifest.chunks.uvs),
    indices: u32(body, manifest.chunks.indices),
    skinIndex: u16(body, manifest.chunks.skinIndex),
    skinWeight: f32(body, manifest.chunks.skinWeight),
    jointBind: f32(body, manifest.chunks.jointBind),
    jointParent: i16(body, manifest.chunks.jointParent),
    morphs,
    correctives,
    anatomy,
    masks: {
      skin: u8(body, manifest.chunks.mask_skin),
      eye: u8(body, manifest.chunks.mask_eye),
      cornea: u8(body, manifest.chunks.mask_cornea),
      teeth: u8(body, manifest.chunks.mask_teeth),
      tongue: u8(body, manifest.chunks.mask_tongue),
      head: u8(body, manifest.chunks.mask_head),
    },
    parts: partMeshes,
    rig,
  };
}

export function applyMorphs(
  asset: GnmAsset,
  morphs: Record<string, number>,
  extras: Record<string, number>,
): Float32Array {
  const out = asset.positions.slice();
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
