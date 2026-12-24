import { afterEach, expect, it, vi } from 'vitest';
import { actorEyeAsset, neutralJointBind, type ChunkSpec, type GnmAsset } from '../src/gnm/load';

it('preserves legacy bind and computes nonaccumulating left/right deltas only', () => {
  const neutral = Float32Array.from({ length: 12 }, (_, i) => i);
  const base = { jointBind: neutral, manifest: { morphs: ['height', 'face_depth'] } } as GnmAsset;
  expect(actorEyeAsset(base, { height: 1 })).toBe(base);
  expect(neutralJointBind(base)).toBe(neutral);
  const asset: GnmAsset = { ...base, eyeBind: {
    ids: [3, 1], neutral, deltas: Float32Array.from({ length: 12 }, (_, i) => i + 1),
  } };
  const state = { height: 0.5, face_depth: 0.25 };
  const actor = actorEyeAsset(asset, state);
  expect(Array.from(actor.jointBind)).toEqual([0, 1, 2, 0, 1, 2, 6, 7, 8, 6, 7, 8]);
  expect(neutralJointBind(actor)).toBe(neutral);
  expect(actorEyeAsset(actor, {}).jointBind).toEqual(neutral);
  expect(actorEyeAsset(actor, state).jointBind).toEqual(actor.jointBind);
  expect(Array.from(asset.jointBind)).toEqual([...Array(12).keys()]);
});

it('rejects f32 accumulation overflow and nonfinite weights without modifying the cache', () => {
  const neutral = new Float32Array(9);
  const base = { jointBind: neutral, manifest: { morphs: ['height', 'face_depth'] } } as GnmAsset;
  const asset: GnmAsset = { ...base, eyeBind: {
    ids: [1, 2], neutral, deltas: new Float32Array(12).fill(3.4028234663852886e38),
  } };
  expect(actorEyeAsset(asset, { height: 1 }).jointBind.every(Number.isFinite)).toBe(true);
  expect(() => actorEyeAsset(asset, { height: 1, face_depth: 1 })).toThrow(/Non-finite GNM actor eye bind/);
  for (const height of [NaN, Infinity, 1e40]) {
    expect(() => actorEyeAsset(asset, { height })).toThrow(/Non-finite GNM eye bind weight/);
  }
  expect(asset.jointBind).toEqual(new Float32Array(9));
});

// Tiny format-only inputs for the binary parser in the Studio CI job, not a
// body, replacement asset, or visual test. Python exercises real source data.
type MalformedEyeCase = 'valid' | 'nonfinite' | 'nonocular' | 'mixed' | 'mask' | 'nonleaf';

function parserInput(kind: MalformedEyeCase): Record<string, Response> {
  const body: number[] = [], parts: number[] = [];
  const chunks: Record<string, ChunkSpec> = {}, partChunks: Record<string, ChunkSpec> = {};
  type ArrayType = Float32Array | Uint32Array | Uint16Array | Int16Array | Uint8Array;
  const put = (table: Record<string, ChunkSpec>, bytes: number[], name: string,
    dtype: string, values: ArrayType, shape: number[]) => {
    while (bytes.length % 4) bytes.push(0);
    table[name] = { dtype, shape, offset: bytes.length, bytes: values.byteLength };
    bytes.push(...new Uint8Array(values.buffer, values.byteOffset, values.byteLength));
  };
  const f32 = (name: string, shape: number[], values = new Float32Array(shape.reduce((a, n) => a * n, 1))) =>
    put(chunks, body, name, 'float32', values, shape);
  const u8 = (name: string, values: number[]) => put(chunks, body, name, 'uint8', Uint8Array.from(values), [3]);
  const parents = kind === 'nonleaf' ? [-1, 0, 1] : [-1, 0, 0];
  f32('positions', [3, 3]); f32('normals', [3, 3]); f32('uvs', [3, 2]);
  put(chunks, body, 'indices', 'uint32', Uint32Array.of(0, 0, 0, 1, 1, 1, 2, 2, 2), [9]);
  put(chunks, body, 'skinIndex', 'uint16',
    Uint16Array.of(kind === 'nonocular' ? 1 : 0, 0, 0, 0, 1, 0, 0, 0, 2, 0, 0, 0), [3, 4]);
  f32('skinWeight', [3, 4], Float32Array.of(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0));
  f32('jointBind', [3, 3]);
  put(chunks, body, 'jointParent', 'int16', Int16Array.from(parents), [3]);
  f32('morph_height', [3, 3]); f32('corr_fixture', [3, 3]); f32('anat_fixture', [3]);
  u8('mask_skin', [1, 0, 0]); u8('mask_eye', [0, 1, 0]);
  u8('mask_cornea', [0, 0, kind === 'mask' ? 0 : 1]); u8('mask_iris', [0, 1, 0]);
  u8('mask_teeth', [0, 0, 0]); u8('mask_tongue', [0, 0, 0]); u8('mask_head', [0, 0, 0]);
  const deltas = new Float32Array(6);
  if (kind === 'nonfinite') deltas[0] = NaN;
  f32('eyeBindDeltas', [1, 2, 3], deltas);
  for (const [name, indices] of Object.entries({
    skin: [0, 0, 0], eye: [1, 1, 1], cornea: [2, 2, 2], teeth: [], tongue: [],
  })) put(partChunks, parts, 'idx_' + name, 'uint32', Uint32Array.from(indices), [indices.length]);
  const jointNames = ['root', 'left_eye', 'right_eye'];
  const manifest = {
    schema: 'morphstage.gnm.v1', vertexCount: 3, triangleCount: 3, jointCount: 3, jointNames,
    morphs: ['height'], correctives: ['fixture'], anatomy: ['fixture'], chunks, parts: partChunks,
    ...(kind === 'mixed' ? { jointMorphs: [] } : {}),
  };
  return {
    '/gnm/body.json': new Response(JSON.stringify(manifest)),
    '/gnm/rig.json': new Response(JSON.stringify({ jointNames, parents, rom: {}, scapulohumeral: {} })),
    '/gnm/body.bin': new Response(Uint8Array.from(body)),
    '/gnm/parts.bin': new Response(Uint8Array.from(parts)),
  };
}

afterEach(() => vi.unstubAllGlobals());

it.each(['valid', 'nonfinite', 'nonocular', 'mixed', 'mask', 'nonleaf'] as const)(
  'validates optional ocular parser contract: %s', async (kind) => {
    vi.resetModules(); // A successful parser load is cached in its module.
    const replies = parserInput(kind);
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      if (!Object.hasOwn(replies, url)) throw new Error('Unexpected format-fixture request');
      return replies[url];
    }));
    const { loadGnmAsset } = await import('../src/gnm/load');
    if (kind === 'valid') {
      expect((await loadGnmAsset()).eyeBind?.ids).toEqual([1, 2]);
    } else {
      await expect(loadGnmAsset()).rejects.toThrow(/Invalid or incomplete GNM runtime pack/);
    }
  },
);
