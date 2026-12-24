import spec from '../../../../schema/chiton-lower-experiment.json';
import type { GarmentLayer } from './build';

export const CHITON_LOWER_SPEC = spec;
const LOWER_JOINTS = [
  'hips', 'spine_1', 'spine_2', 'left_leg', 'left_knee', 'left_foot', 'left_toe_base',
  'right_leg', 'right_knee', 'right_foot', 'right_toe_base',
];

export interface ChitonProfileInput {
  bindPositions: Float32Array;
  morphedPositions: Float32Array;
  skinMask: Uint8Array;
  skinIndex: Uint16Array;
  skinWeight: Float32Array;
  jointBind: Float32Array;
  fittedJointBind?: Float32Array;
  jointNames: string[];
}

function smooth01(value: number): number {
  const u = Math.min(1, Math.max(0, value));
  return u * u * (3 - 2 * u);
}

/** Single lower cloth perimeter, no copied body topology or leg skin weights. */
export function buildChitonLower(input: ChitonProfileInput, hemY: number, drape: number, offset: number): GarmentLayer {
  const { bindPositions, morphedPositions, skinMask, skinIndex, skinWeight, jointBind, jointNames } = input;
  const hips = jointNames.indexOf('hips'), spine = jointNames.indexOf('spine_1');
  const lk = jointNames.indexOf('left_knee'), rk = jointNames.indexOf('right_knee');
  if (Math.min(hips, spine, lk, rk) < 0) throw new Error('Chiton profile needs hip, spine and knee joints');
  if (morphedPositions.length !== bindPositions.length) throw new Error('Chiton profile needs corresponding vertices');
  const lower = new Set(LOWER_JOINTS.map(name => jointNames.indexOf(name)).filter(id => id >= 0));
  const fitted = input.fittedJointBind ?? jointBind;
  const centerX = fitted[hips * 3], centerZ = fitted[hips * 3 + 2], hipY = fitted[hips * 3 + 1];
  const neutralHipY = jointBind[hips * 3 + 1];
  const samples: { x: number; z: number; y: number; bindY: number }[] = [];
  for (let i = 0; i < skinMask.length; i++) {
    if (!skinMask[i]) continue;
    let lowerWeight = 0;
    for (let k = 0; k < 4; k++) if (lower.has(skinIndex[i * 4 + k])) lowerWeight += skinWeight[i * 4 + k];
    if (lowerWeight < spec.lower_weight_min) continue;
    samples.push({
      x: morphedPositions[i * 3] - centerX, z: morphedPositions[i * 3 + 2] - centerZ,
      y: morphedPositions[i * 3 + 1], bindY: bindPositions[i * 3 + 1],
    });
  }
  if (!samples.length) throw new Error('Chiton profile has no lower-body skin samples');

  const segments = spec.segments, stacks = spec.stacks;
  const topY = hipY + spec.top_overlap_m;
  if (!(topY > hemY)) throw new Error('Chiton hem must be below its waist attachment');
  const spacing = (topY - hemY) / stacks, band = Math.max(spec.minimum_band_m, spacing * spec.spacing_band_factor);
  const step = 2 * Math.PI / segments;
  const normals = Array.from({ length: segments }, (_, j) => [Math.cos(j * step), Math.sin(j * step)]);
  const projections = samples.map(point => normals.map(([x, z]) => point.x * x + point.z * z));
  function support(indices: number[]): number[] {
    const out = new Array<number>(segments).fill(-Infinity);
    for (const i of indices) for (let j = 0; j < segments; j++) out[j] = Math.max(out[j], projections[i][j]);
    return out;
  }
  function supportAt(y: number): number[] {
    const delta = samples.map(point => Math.abs(point.y - y));
    const selected: number[] = [];
    let nearest = Infinity;
    for (let i = 0; i < delta.length; i++) {
      nearest = Math.min(nearest, delta[i]);
      if (delta[i] <= band) selected.push(i);
    }
    if (!selected.length) {
      for (let i = 0; i < delta.length; i++) if (delta[i] <= nearest + band) selected.push(i);
    }
    return support(selected);
  }

  const hipSamples: number[] = [], kneeSamples: number[] = [];
  const leftKneeY = jointBind[lk * 3 + 1], rightKneeY = jointBind[rk * 3 + 1];
  for (let i = 0; i < samples.length; i++) {
    const y = samples[i].bindY;
    if (Math.abs(y - neutralHipY) <= spec.hip_bind_halfspan_m) hipSamples.push(i);
    if (Math.min(Math.abs(y - leftKneeY), Math.abs(y - rightKneeY)) <= spec.knee_bind_halfspan_m) kneeSamples.push(i);
  }
  if (!hipSamples.length || !kneeSamples.length) throw new Error('Chiton profile needs genuine hip and knee section samples');
  const waist = supportAt(topY);
  const hipProfile = support(hipSamples), kneeProfile = support(kneeSamples);
  const fullness = hipProfile.map((value, j) => Math.max(value, kneeProfile[j]));
  const count = segments * (stacks + 1);
  const positions = new Float32Array(count * 3);
  const skinI = new Uint16Array(count * 4);
  const skinW = new Float32Array(count * 4);
  const determinant = Math.sin(step);
  for (let row = 0; row <= stacks; row++) {
    const v = row / stacks, y = topY + (hemY - topY) * v;
    const gather = smooth01(v / spec.gather_end);
    const section = supportAt(y);
    const envelope = section.map((value, j) => Math.max(value, (1 - gather) * waist[j] + gather * fullness[j])
      + offset + spec.overlap_ease_m + spec.hem_extra_ease_m * v);
    const spineShare = spec.top_spine_share * (1 - gather);
    const amplitude = drape * (spec.waist_fold_m + (spec.hem_fold_m - spec.waist_fold_m) * v);
    for (let j = 0; j < segments; j++) {
      const next = (j + 1) % segments, i = row * segments + j;
      const [nx, nz] = normals[j], [mx, mz] = normals[next];
      const h = envelope[j], hn = envelope[next];
      const x = (h * mz - hn * nz) / determinant;
      const z = (nx * hn - mx * h) / determinant;
      const theta = (j + 0.5) * step;
      const fold = amplitude * (0.5 + 0.5 * Math.cos(spec.pleat_count * theta + 0.4 * Math.sin(3 * theta) + 0.35 * v)) ** 2;
      const drop = drape * spec.hem_drop_m * v ** 4 * (0.5 + 0.5 * Math.sin(5 * theta + 0.3));
      positions[i * 3] = centerX + x + fold * Math.cos(theta);
      positions[i * 3 + 1] = Math.max(0.02, y - drop);
      positions[i * 3 + 2] = centerZ + z + fold * Math.sin(theta);
      skinI[i * 4] = hips;
      skinI[i * 4 + 1] = spine;
      skinW[i * 4] = 1 - spineShare;
      skinW[i * 4 + 1] = spineShare;
    }
  }
  const faces: number[] = [];
  for (let row = 0; row < stacks; row++) {
    for (let j = 0; j < segments; j++) {
      const a = row * segments + j, b = row * segments + (j + 1) % segments;
      const c = (row + 1) * segments + j, d = (row + 1) * segments + (j + 1) % segments;
      faces.push(a, b, c, b, d, c);
    }
  }
  return { name: 'chiton_lower', positions, indices: Uint32Array.from(faces), skinIndex: skinI, skinWeight: skinW, colorKey: 'primary', material: 'fabric' };
}
