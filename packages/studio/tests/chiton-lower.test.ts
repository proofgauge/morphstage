import { describe, expect, it } from 'vitest';
import { buildChitonLower, CHITON_LOWER_SPEC as spec, type ChitonProfileInput } from '../src/wardrobe/chitonLower';

// Independent numeric section samples, not a GNM asset or human mesh.
function profile(): ChitonProfileInput {
  const points: number[] = [];
  for (const y of [0.12, 0.20, 0.32, 0.45, 0.56, 0.68, 0.80, 0.90, 0.94, 1.0]) {
    const xs = y < .7 ? [-.20, -.06, .06, .20] : [-.18, .18];
    const depth = y < .7 ? .08 : .10;
    for (const x of xs) for (const z of [-depth, depth]) points.push(x, y, z);
  }
  const positions = Float32Array.from(points);
  const count = positions.length / 3, skinWeight = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) skinWeight[i * 4] = 1;
  return {
    bindPositions: positions, morphedPositions: positions.slice(), skinMask: new Uint8Array(count).fill(1),
    skinIndex: new Uint16Array(count * 4), skinWeight,
    jointNames: ['hips', 'spine_1', 'left_knee', 'right_knee', 'left_arm'],
    jointBind: new Float32Array([0, .9, 0, 0, .98, 0, .13, .45, 0, -.13, .45, 0, .4, .94, 0]),
  };
}

function assertAnnulus(layer: ReturnType<typeof buildChitonLower>) {
  const n = spec.segments, stacks = spec.stacks;
  const count = (stacks + 1) * n;
  expect(layer.positions.length).toBe(count * 3);
  expect(layer.positions.every(Number.isFinite)).toBe(true);
  expect(layer.indices.length).toBe(2 * n * stacks * 3);
  const edges = new Map<string, number>();
  const neighbors = Array.from({ length: count }, () => new Set<number>());
  for (let i = 0; i < layer.indices.length; i += 3) {
    const tri = [layer.indices[i], layer.indices[i + 1], layer.indices[i + 2]];
    expect(tri.every(vi => vi >= 0 && vi < count)).toBe(true);
    const [a, b, c] = tri.map(vi => layer.positions.slice(vi * 3, vi * 3 + 3));
    const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const ac = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    expect(Math.hypot(ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])).toBeGreaterThan(1e-8);
    for (let j = 0; j < 3; j++) {
      const p = tri[j], q = tri[(j + 1) % 3], key = [p, q].sort((x, y) => x - y).join(':');
      edges.set(key, (edges.get(key) ?? 0) + 1);
      neighbors[p].add(q);
      neighbors[q].add(p);
    }
  }
  expect(new Set(edges.values())).toEqual(new Set([1, 2]));
  const boundary = new Set([...edges].filter(([, count]) => count === 1).map(([key]) => key));
  expect(boundary.size).toBe(2 * n);
  for (const row of [0, stacks]) {
    for (let j = 0; j < n; j++) {
      expect(boundary.has([row * n + j, row * n + (j + 1) % n].sort((a, b) => a - b).join(':'))).toBe(true);
    }
  }
  const visited = new Set([0]), pending = [0];
  while (pending.length) {
    for (const j of neighbors[pending.pop()!]) {
      if (!visited.has(j)) { visited.add(j); pending.push(j); }
    }
  }
  expect(visited.size).toBe(count);
  for (let i = 0; i < count; i++) {
    let sum = 0;
    for (let k = 0; k < 4; k++) {
      const weight = layer.skinWeight[i * 4 + k];
      expect(weight).toBeGreaterThanOrEqual(0);
      sum += weight;
      if (weight > 0) expect([0, 1]).toContain(layer.skinIndex[i * 4 + k]);
    }
    expect(sum).toBeCloseTo(1, 6);
  }
  for (let i = count - n; i < count; i++) expect(layer.skinWeight[i * 4]).toBe(1);
}

describe('continuous lower chiton independent section oracle', () => {
  it('retains periodic topology, matches rectangle support and uses actual morphed width', () => {
    const asset = profile(), old = buildChitonLower(asset, .12, 0, .02);
    assertAnnulus(old);
    expect(old.positions[0]).toBeCloseTo(.18 + .02 + spec.overlap_ease_m, 6);
    const hemStart = (old.positions.length / 3 - spec.segments) * 3;
    expect(old.positions[hemStart]).toBeCloseTo(.20 + .02 + spec.overlap_ease_m + spec.hem_extra_ease_m, 6);
    expect([...old.indices.slice(0, 6)]).toEqual([0, 1, spec.segments, 1, spec.segments + 1, spec.segments]);
    // The convex unpleated numeric fixture has outward-facing winding.
    for (let i = 0; i < old.indices.length; i += 3) {
      const [a, b, c] = [old.indices[i], old.indices[i + 1], old.indices[i + 2]].map(vi => old.positions.slice(3 * vi, 3 * vi + 3));
      const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], ac = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
      const nx = ab[1] * ac[2] - ab[2] * ac[1], nz = ab[0] * ac[1] - ab[1] * ac[0];
      expect(nx * (a[0] + b[0] + c[0]) + nz * (a[2] + b[2] + c[2])).toBeGreaterThan(0);
    }

    const wide = asset.morphedPositions.slice();
    for (let i = 0; i < wide.length; i += 3) wide[i] *= 1.2;
    const widened = buildChitonLower({ ...asset, morphedPositions: wide }, .12, 0, .02);
    expect(widened.positions[0] - old.positions[0]).toBeCloseTo(.18 * .2, 6);
    const folded = buildChitonLower(asset, .12, .8, .02);
    expect(folded.positions).not.toEqual(old.positions);

    const outlierPoints = Float32Array.from([...asset.bindPositions, 8, .94, 1]);
    const outlier = buildChitonLower({
      ...asset, bindPositions: outlierPoints, morphedPositions: outlierPoints,
      skinMask: Uint8Array.from([...asset.skinMask, 1]),
      skinIndex: Uint16Array.from([...asset.skinIndex, 4, 0, 0, 0]),
      skinWeight: Float32Array.from([...asset.skinWeight, 1, 0, 0, 0]),
    }, .12, 0, .02);
    for (const key of ['positions', 'indices', 'skinIndex', 'skinWeight'] as const) expect(outlier[key]).toEqual(old[key]);
    const selected = [0, 1, 40, 260, 480, 519].map(i => ({
      index: i, position: Array.from(folded.positions.slice(3 * i, 3 * i + 3)),
      weight: Array.from(folded.skinWeight.slice(4 * i, 4 * i + 4)),
    }));
    console.log('MORPHSTAGE_CHITON_LOWER_PATTERN_TS ' + JSON.stringify(selected));
  });
});
