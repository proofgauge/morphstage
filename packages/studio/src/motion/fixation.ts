/** Author two eye overrides in the FK space of forwardKinematics.
 * Pass the head rotation (row major) and posed eye pivots before placement.
 * Optional axes point from each bind pivot to the neutral pupil centroid.
 * Limits are staging choices. A rejected target needs a head turn or a new mark.
 */
type Vector = ArrayLike<number>;
type Eye = 'left_eye' | 'right_eye';
type Angles = { flex: number; yaw: number; roll: number };

function check(v: Vector, n: number) {
  if (v.length !== n || !Array.from(v).every(Number.isFinite)) throw new Error('Invalid fixation input');
}

export function fixation(
  target: Vector, head: Vector, left: Vector, right: Vector, axes?: Record<Eye, Vector>,
): Record<Eye, Angles> {
  check(head, 9);
  for (const v of [target, left, right]) check(v, 3);
  const dot = (i: number, j: number) =>
    head[i] * head[j] + head[i + 3] * head[j + 3] + head[i + 6] * head[j + 6];
  const det = head[0] * (head[4] * head[8] - head[5] * head[7])
    - head[1] * (head[3] * head[8] - head[5] * head[6])
    + head[2] * (head[3] * head[7] - head[4] * head[6]);
  if (Math.abs(det - 1) > 2e-5) throw new Error('Invalid head rotation');
  for (let i = 0; i < 3; i++) {
    for (let j = i; j < 3; j++) {
      if (Math.abs(dot(i, j) - Number(i === j)) > 2e-5) throw new Error('Invalid head rotation');
    }
  }
  const local = (a: Vector, b: Vector, i: number) =>
    head[i] * (a[0] - b[0]) + head[i + 3] * (a[1] - b[1]) + head[i + 6] * (a[2] - b[2]);
  if (local(left, right, 0) <= 1e-5) throw new Error('Invalid pivot order');
  function aim(eye: Eye, pivot: Vector): Angles {
    const x = local(target, pivot, 0), y = local(target, pivot, 1), z = local(target, pivot, 2);
    if (z <= 1e-5) throw new Error('Target must be in front of both eyes');
    const axis = axes ? axes[eye] : [0, 0, 1];
    check(axis, 3);
    if (axis[2] <= 1e-8) throw new Error('Invalid pupil axis');
    const length = Math.hypot(axis[0], axis[1], axis[2]);
    const a = axis[0] / length, b = axis[1] / length, c = axis[2] / length;
    const dy = y / Math.hypot(x, y, z), radius = Math.hypot(b, c);
    if (Math.abs(dy) >= radius) throw new Error('Unreachable fixation');
    const flex = (Math.atan2(b, c) - Math.asin(dy / radius)) * 180 / Math.PI;
    const yaw = (Math.atan2(x, z) - Math.atan2(a, Math.sqrt(radius * radius - dy * dy))) * 180 / Math.PI;
    if (!Number.isFinite(flex + yaw) || Math.abs(flex) > 28 || Math.abs(yaw) > 32) {
      throw new Error('Turn the head or re-stage the target');
    }
    return { flex, yaw, roll: 0 };
  }
  return { left_eye: aim('left_eye', left), right_eye: aim('right_eye', right) };
}
