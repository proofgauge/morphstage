/** Bounded humerus-elevation proxy, using the existing Rz * Ry * Rx convention. */
export type Vec3 = readonly [number, number, number];

export function finite(value: number, fallback = 0): number {
  return Number.isFinite(value) ? value : fallback;
}
export function bounded(value: number, low: number, high: number, fallback = 0): number {
  return Math.min(high, Math.max(low, finite(value, fallback)));
}

export function elevationRise(angles: Vec3, signs: Vec3, bindDirection?: Vec3): number {
  if (!bindDirection) return 0;
  const [x, y, z] = bindDirection;
  const length = Math.sqrt(x * x + y * y + z * z);
  if (!Number.isFinite(length) || length < 1e-8) return 0;
  const [rx, ry, rz] = angles.map((angle, index) => finite(angle) * signs[index] * Math.PI / 180);
  const cx = Math.cos(rx), sx = Math.sin(rx), cy = Math.cos(ry), sy = Math.sin(ry);
  const cz = Math.cos(rz), sz = Math.sin(rz);
  const xy = cx * y - sx * z, xz = sx * y + cx * z;
  const yx = cy * x + sy * xz;
  const rotatedY = sz * yx + cz * xy;
  const neutral = Math.acos(bounded(-y / length, -1, 1));
  const elevated = Math.acos(bounded(-rotatedY / length, -1, 1));
  return Math.max(0, (elevated - neutral) * 180 / Math.PI);
}

export function shoulderDrive(angles: Vec3, signs: Vec3, bindDirection: Vec3 | undefined, onset: number): number {
  onset = bounded(onset, 0, 180, 30);
  const legacy = Math.max(0, finite(angles[0]) - onset);
  const geometric = Math.max(0, elevationRise(angles, signs, bindDirection) - onset);
  // Compatibility floor; the geometric term is only a rig proxy, not
  // an anatomical scapulohumeral rhythm or an added rotation of the arm.
  return Math.min(180, Math.max(legacy, geometric));
}
