import { linearBlendSkin } from '../gnm/lbs';
import type { GnmAsset } from '../gnm/load';
import type { GarmentLayer } from './build';
import { SHELL_LAYER_CLEARANCE } from './collide';
import { DistanceQueue } from './sportCollar';

// Same rest material transition and existing source gap as Python.
export const SPORT_WAIST_FADE_M = 3 * SHELL_LAYER_CLEARANCE;
type Entry = [number, number];

interface WaistProfile {
  positions: Float32Array;
  sources: Int32Array;
  bottomSources: Int32Array;
  indices: Uint32Array;
  seeds: Int32Array;
  bottomRows: Int32Array;
  blend: Float64Array;
}
const profiles = new WeakMap<GnmAsset, WaistProfile>();

function sameArray(a: ArrayLike<number>, b: ArrayLike<number>): boolean {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}

function waistProfile(asset: GnmAsset, src: Int32Array, bs: Int32Array, indices: Uint32Array) {
  const previous = profiles.get(asset);
  if (previous && previous.positions === asset.positions
      && sameArray(previous.sources, src) && sameArray(previous.bottomSources, bs)
      && sameArray(previous.indices, indices)) return previous;
  const lookup = new Map<number, number>();
  bs.forEach((s, i) => lookup.set(s, i));
  const seedRows: number[] = [], bottomRows: number[] = [];
  src.forEach((s, i) => { const b = lookup.get(s); if (b !== undefined) { seedRows.push(i); bottomRows.push(b); } });
  const adj: Entry[][] = Array.from({ length: src.length }, () => []);
  const seen = new Set<number>(), distance = new Float64Array(src.length);
  distance.fill(Infinity);
  const queue = new DistanceQueue();
  for (const i of seedRows) { distance[i] = 0; queue.push([0, i]); }
  for (let i = 0; i < indices.length; i += 3) {
    const a = indices[i], b = indices[i + 1], c = indices[i + 2];
    for (const [u, v] of [[a, b], [b, c], [c, a]]) {
      const key = Math.min(u, v) * src.length + Math.max(u, v);
      if (seen.has(key)) continue;
      seen.add(key);
      const p = src[u] * 3, q = src[v] * 3;
      const d = Math.hypot(asset.positions[p] - asset.positions[q],
        asset.positions[p + 1] - asset.positions[q + 1],
        asset.positions[p + 2] - asset.positions[q + 2]);
      adj[u].push([d, v]); adj[v].push([d, u]);
    }
  }
  while (queue.size > 0) {
    const [d, a] = queue.pop();
    if (d !== distance[a]) continue;
    for (const [step, b] of adj[a]) {
      const nd = d + step;
      if (nd < SPORT_WAIST_FADE_M && nd < distance[b]) {
        distance[b] = nd; queue.push([nd, b]);
      }
    }
  }
  const blend = new Float64Array(src.length);
  for (let i = 0; i < blend.length; i++) {
    const u = Math.min(distance[i] / SPORT_WAIST_FADE_M, 1);
    blend[i] = 1 - u*u*(3 - 2*u);
  }
  const profile: WaistProfile = {
    positions: asset.positions, sources: src.slice(), bottomSources: bs.slice(),
    indices: indices.slice(), seeds: Int32Array.from(seedRows),
    bottomRows: Int32Array.from(bottomRows), blend,
  };
  // Keep only the last immutable neutral topology per loaded official asset.
  if (asset.manifest.schema === 'morphstage.gnm.v1') profiles.set(asset, profile);
  return profile;
}

/** Allocate the existing source separation in the rest material, rather than
 * stretching the shared top rows only when the collision solver runs. */
export function fitSportWaistEase(asset: GnmAsset, rest: Float32Array, top: GarmentLayer,
                                  bottom: GarmentLayer): Float32Array {
  const src = top.sources, bs = bottom.sources;
  if (!src || !bs) return top.positions;
  const profile = waistProfile(asset, src, bs, top.indices);
  const { seeds, bottomRows, blend } = profile;
  if (!seeds.length) return top.positions;
  const required = new Float64Array(seeds.length);
  let max = 0;
  for (let i = 0; i < seeds.length; i++) {
    const p = 3 * seeds[i], b = 3 * bottomRows[i], s = 3 * src[seeds[i]];
    let outerGap = 0, innerGap = 0;
    for (let c = 0; c < 3; c++) {
      outerGap += (top.positions[p + c] - rest[s + c]) * asset.normals[s + c];
      innerGap += (bottom.positions[b + c] - rest[s + c]) * asset.normals[s + c];
    }
    required[i] = Math.max(0, innerGap + SHELL_LAYER_CLEARANCE - outerGap);
    max = Math.max(max, required[i]);
  }
  const amount = Float64Array.from(blend, w => w * max);
  for (let i = 0; i < seeds.length; i++) amount[seeds[i]] = required[i];
  const out = top.positions.slice();
  for (let i = 0; i < src.length; i++) if (amount[i] > 1e-7) {
    const p = i * 3, s = src[i] * 3;
    for (let c = 0; c < 3; c++) out[p + c] = top.positions[p + c] + asset.normals[s + c] * amount[i];
  }
  return out;
}

export interface FitWindReference {
  rows: Uint32Array;
  positions: Float32Array;
  index: Uint16Array;
  weight: Float32Array;
}

/** Save only changed rest rows, not a second skinned garment. */
export function materialReference(original: Float32Array, fitted: Float32Array,
                                  index: Uint16Array, weight: Float32Array): FitWindReference | undefined {
  const rows: number[] = [];
  for (let i = 0; i < original.length; i += 3) {
    if (original[i] !== fitted[i] || original[i+1] !== fitted[i+1] || original[i+2] !== fitted[i+2]) rows.push(i/3);
  }
  if (!rows.length) return undefined;
  const positions = new Float32Array(3*rows.length), si = new Uint16Array(4*rows.length);
  const sw = new Float32Array(4*rows.length);
  rows.forEach((row, k) => {
    positions.set(original.subarray(3*row, 3*row+3), 3*k);
    si.set(index.subarray(4*row, 4*row+4), 4*k);
    sw.set(weight.subarray(4*row, 4*row+4), 4*k);
  });
  return { rows: Uint32Array.from(rows), positions, index: si, weight: sw };
}

export function windOnMaterial(ref: FitWindReference, skinned: Float32Array, bind: Float32Array,
                               joints: Float32Array, rotations: Float32Array[],
                               wind: (points: Float32Array) => Float32Array) {
  const source = skinned.slice();
  const originals = linearBlendSkin(ref.positions, bind, ref.index, ref.weight, joints, rotations);
  ref.rows.forEach((row, k) => source.set(originals.subarray(3*k, 3*k+3), 3*row));
  const blown = wind(source), posed = blown.slice();
  // Studio's shell coupling historically subtracts two float32 values as JS
  // numbers. Preserve that subtraction exactly; don't round it to float32 first.
  const delta = Float64Array.from(blown, (v, i) => v - source[i]);
  for (const row of ref.rows) for (let c = 0; c < 3; c++) {
    const i = 3*row+c; posed[i] = skinned[i] + delta[i];
  }
  return { posed, delta };
}
