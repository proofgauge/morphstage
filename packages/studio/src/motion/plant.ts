type FixedAnchor = { time: number; support: string; interval: number; anchor: [number, number, number]; continuous?: false };
type RollingAnchor = { time: number; support: 'walk'; interval: number; continuous: true; bind: Float32Array; reference: Float32Array; offset: [number, number] };
const state = new Map<string, FixedAnchor | RollingAnchor>();

function belongs(bind: Float32Array, i: number, left: boolean): boolean {
  return bind[i + 1] < 0.16 && (left ? bind[i] > 0.015 : bind[i] < -0.015);
}

function contact(points: Float32Array, bind: Float32Array, left: boolean): { center: [number, number, number]; minY: number } | null {
  // Select the same bind-space foot vertices as Blender. Never use the
  // translated, rotated, or lifted pose to decide anatomical membership.
  let minY = Infinity;
  for (let i = 0; i < points.length; i += 3) {
    if (belongs(bind, i, left)) minY = Math.min(minY, points[i + 1]);
  }
  if (!Number.isFinite(minY)) return null;
  let sx = 0;
  let sy = 0;
  let sz = 0;
  let n = 0;
  for (let i = 0; i < points.length; i += 3) {
    if (!belongs(bind, i, left) || points[i + 1] > minY + 0.016) continue;
    sx += points[i];
    sy += points[i + 1];
    sz += points[i + 2];
    n += 1;
  }
  return n ? { center: [sx / n, sy / n, sz / n], minY } : null;
}

function rollingContact(body: Float32Array, bind: Float32Array, interval: number, time: number, key: string): [number, number, number] {
  const foot: number[] = [];
  const left = interval % 2 === 0;
  let minY = Infinity;
  for (let i = 0; i < body.length; i += 3) {
    if (!belongs(bind, i, left)) continue;
    foot.push(i);
    minY = Math.min(minY, body[i + 1]);
  }
  if (!foot.length || !Number.isFinite(minY)) {
    state.delete(key);
    return [0, 0, 0];
  }
  const prev = state.get(key);
  const adjacent = prev?.continuous && prev.bind === bind
    && time - prev.time >= -1e-6 && time - prev.time <= 0.10 + 1e-6;
  let reference: Float32Array;
  if (prev?.continuous && adjacent && prev.interval === interval) {
    reference = prev.reference;
  } else {
    reference = new Float32Array(foot.length * 2);
    const carry = prev?.continuous && adjacent && prev.interval + 1 === interval ? prev.offset : [0, 0];
    for (let index = 0; index < foot.length; index += 1) {
      const i = foot[index];
      reference[2 * index] = body[i] + carry[0];
      reference[2 * index + 1] = body[i + 2] + carry[1];
    }
  }
  let dx = 0;
  let dz = 0;
  let n = 0;
  for (let index = 0; index < foot.length; index += 1) {
    const i = foot[index];
    if (body[i + 1] > minY + 0.016) continue;
    dx += reference[2 * index] - body[i];
    dz += reference[2 * index + 1] - body[i + 2];
    n += 1;
  }
  dx /= n;
  dz /= n;
  state.set(key, { continuous: true, bind, reference, offset: [dx, dz], time, support: 'walk', interval });
  return [dx, 0.012 - minY, dz];
}

export function plantLocomotion(
  body: Float32Array,
  support: string,
  time: number,
  key = 'hero',
  bind: Float32Array = body,
  continuous = false,
): [number, number, number] {
  if (support !== 'walk' && support !== 'run') {
    state.delete(key);
    return [0, 0, 0];
  }
  if (bind.length !== body.length) throw new RangeError('Stance bind and posed vertices must match');
  const period = support === 'run' ? 0.7 : 1.08;
  // A half-cycle is one stance interval. The side alone is not enough
  // to distinguish a normal sample from a seek over an entire stride.
  const interval = Math.floor((Math.max(0, time) / period) * 2);
  if (continuous && support === 'walk') return rollingContact(body, bind, interval, time, key);
  const planted = contact(body, bind, interval % 2 === 0);
  if (!planted) {
    // No candidate: do not invent a contact at the world origin, or reuse
    // a stale anchor if the stance side becomes available again.
    state.delete(key);
    return [0, 0, 0];
  }
  const prev = state.get(key);
  let anchor = planted.center;
  if (prev && !prev.continuous && time + 1e-6 >= prev.time && prev.support === support && prev.interval === interval) {
    anchor = prev.anchor;
  }
  state.set(key, { time, support, interval, anchor });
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
