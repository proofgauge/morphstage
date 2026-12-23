const state = new Map<string, { time: number; support: string; side: 'left' | 'right'; anchor: [number, number, number] }>();

function contact(points: Float32Array, left: boolean): { center: [number, number, number]; minY: number } {
  let minY = Infinity;
  for (let i = 0; i < points.length; i += 3) {
    const x = points[i];
    const y = points[i + 1];
    if (y > 0.16) continue;
    // GNM Body places the left-side joints on +X.
    if (left ? x <= 0.015 : x >= -0.015) continue;
    if (y < minY) minY = y;
  }
  let sx = 0;
  let sy = 0;
  let sz = 0;
  let n = 0;
  for (let i = 0; i < points.length; i += 3) {
    const x = points[i];
    const y = points[i + 1];
    const z = points[i + 2];
    if (y > 0.16 || y > minY + 0.016) continue;
    if (left ? x <= 0.015 : x >= -0.015) continue;
    sx += x;
    sy += y;
    sz += z;
    n += 1;
  }
  const count = Math.max(n, 1);
  return { center: [sx / count, sy / count, sz / count], minY: Number.isFinite(minY) ? minY : 0 };
}

export function plantLocomotion(
  body: Float32Array,
  support: string,
  time: number,
  key = 'hero',
): [number, number, number] {
  if (support !== 'walk' && support !== 'run') return [0, 0, 0];
  const period = support === 'run' ? 0.7 : 1.08;
  const phase = (Math.max(0, time) / period) % 1;
  const side: 'left' | 'right' = phase < 0.5 ? 'left' : 'right';
  const planted = contact(body, side === 'left');
  const prev = state.get(key);
  let anchor = planted.center;
  if (prev && time + 1e-6 >= prev.time && prev.support === support && prev.side === side) {
    anchor = prev.anchor;
  }
  state.set(key, { time, support, side, anchor });
  const dy = 0.012 - planted.minY;
  return [anchor[0] - planted.center[0], dy, anchor[2] - planted.center[2]];
}

export function shiftXYZ(points: Float32Array, delta: [number, number, number]): Float32Array {
  if (delta[0] === 0 && delta[1] === 0 && delta[2] === 0) return points;
  const out = points.slice();
  for (let i = 0; i < out.length; i += 3) {
    out[i] += delta[0];
    out[i + 1] += delta[1];
    out[i + 2] += delta[2];
  }
  return out;
}
