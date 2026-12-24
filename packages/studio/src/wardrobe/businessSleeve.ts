import type { GnmAsset } from '../gnm/load';

// Same bind-pattern classification as blender/lib/business_sleeve.py.
// This weight threshold is a pattern definition, not an anatomical claim.
const DOMINANCE = 0.5;
type Vec = [number, number, number];

export function progressFor(chain: Vec[]): (x: number, y: number, z: number) => number {
  const spans = [0, 1].map((index) =>
    chain[index + 1].map((value, axis) => value - chain[index][axis]) as Vec);
  const lengths = spans.map(span => Math.hypot(...span));
  if (lengths.some(length => length < 1e-8)) throw new Error('Business sleeve requires nondegenerate arm and forearm bind joints');
  const axes = spans.map((span, index) => span.map(value => value / lengths[index]));
  const total = lengths[0] + lengths[1];
  return (x, y, z) => {
    const dx0 = x - chain[0][0], dy0 = y - chain[0][1], dz0 = z - chain[0][2];
    const dx1 = x - chain[1][0], dy1 = y - chain[1][1], dz1 = z - chain[1][2];
    const [u, v] = axes;
    const along0 = dx0 * u[0] + dy0 * u[1] + dz0 * u[2];
    const along1 = dx1 * v[0] + dy1 * v[1] + dz1 * v[2];
    const t0 = Math.max(0, Math.min(lengths[0], along0));
    const t1 = Math.max(0, Math.min(lengths[1], along1));
    const d0 = (dx0 - t0 * u[0]) ** 2 + (dy0 - t0 * u[1]) ** 2 + (dz0 - t0 * u[2]) ** 2;
    const d1 = (dx1 - t1 * v[0]) ** 2 + (dy1 - t1 * v[1]) ** 2 + (dz1 - t1 * v[2]) ** 2;
    return d0 <= d1 ? along0 / total : (lengths[0] + along1) / total;
  };
}

export function businessTopFaces(asset: GnmAsset, sleeveLength: number): Uint8Array {
  const names = asset.manifest.jointNames;
  const coords = asset.positions; // neutral official topology, never pose-corrective geometry
  const count = coords.length / 3;
  const allowed = new Uint8Array(asset.masks.skin);
  const sleeveFaces = new Uint8Array(asset.indices.length / 3);
  const sleeve = Math.max(0, Math.min(1, sleeveLength));
  const jointIndex = (name: string) => {
    const index = names.indexOf(name);
    if (index < 0) throw new Error(`Missing business sleeve joint: ${name}`);
    return index;
  };
  const weights = (group: Set<number>) => {
    const output = new Float64Array(count);
    for (let vertex = 0; vertex < count; vertex += 1) {
      for (let slot = 0; slot < 4; slot += 1) {
        const index = vertex * 4 + slot;
        if (group.has(asset.skinIndex[index])) output[vertex] += asset.skinWeight[index];
      }
    }
    return output;
  };
  for (const side of ['left', 'right'] as const) {
    const hand = new Set(names.flatMap((name, index) =>
      name === `${side}_hand` || name.startsWith(`${side}_hand_`) ? [index] : []));
    const distal = new Set([...hand, jointIndex(`${side}_arm`), jointIndex(`${side}_elbow`)]);
    const sleeveGroup = new Set([...distal, jointIndex(`${side}_shoulder`)]);
    const handW = weights(hand), distalW = weights(distal), sleeveW = weights(sleeveGroup);
    const chain = ['arm', 'elbow', 'hand'].map(part => {
      const index = jointIndex(`${side}_${part}`) * 3;
      return [asset.jointBind[index], asset.jointBind[index + 1], asset.jointBind[index + 2]] as Vec;
    });
    const progress = progressFor(chain);
    for (let vertex = 0; vertex < count; vertex += 1) {
      if (handW[vertex] >= DOMINANCE
          || (distalW[vertex] >= DOMINANCE
              && progress(coords[vertex * 3], coords[vertex * 3 + 1], coords[vertex * 3 + 2]) > sleeve + 1e-8)) {
        allowed[vertex] = 0;
      }
    }
    for (let index = 0; index < asset.indices.length; index += 3) {
      const [a, b, c] = [asset.indices[index], asset.indices[index + 1], asset.indices[index + 2]];
      if ((sleeveW[a] + sleeveW[b] + sleeveW[c]) / 3 >= DOMINANCE) sleeveFaces[index / 3] = 1;
    }
  }
  const selected = new Uint8Array(sleeveFaces.length);
  for (let index = 0; index < asset.indices.length; index += 3) {
    const a = asset.indices[index], b = asset.indices[index + 1], c = asset.indices[index + 2];
    if (!allowed[a] || !allowed[b] || !allowed[c]) continue;
    const x = (coords[a * 3] + coords[b * 3] + coords[c * 3]) / 3;
    const y = (coords[a * 3 + 1] + coords[b * 3 + 1] + coords[c * 3 + 1]) / 3;
    const z = (coords[a * 3 + 2] + coords[b * 3 + 2] + coords[c * 3 + 2]) / 3;
    const torso = y > 1.02 && y < 1.488 && Math.abs(x) < 0.27
      && !(y > 1.455 && Math.abs(x) < 0.072 && z > -0.01);
    if (torso || sleeveFaces[index / 3]) selected[index / 3] = 1;
  }
  return selected;
}
