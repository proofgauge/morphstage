export type Orient = [number, number, number];

function eulerMatrix(rx: number, ry: number, rz: number): number[] {
  const cx = Math.cos(rx);
  const sx = Math.sin(rx);
  const cy = Math.cos(ry);
  const sy = Math.sin(ry);
  const cz = Math.cos(rz);
  const sz = Math.sin(rz);
  return [
    cz * cy,
    cz * sy * sx - sz * cx,
    cz * sy * cx + sz * sx,
    sz * cy,
    sz * sy * sx + cz * cx,
    sz * sy * cx - cz * sx,
    -sy,
    cy * sx,
    cy * cx,
  ];
}

export function orientPoints(points: Float32Array, pivot: [number, number, number], orient: Orient): Float32Array {
  if (orient[0] === 0 && orient[1] === 0 && orient[2] === 0) return points;
  const m = eulerMatrix((orient[0] * Math.PI) / 180, (orient[1] * Math.PI) / 180, (orient[2] * Math.PI) / 180);
  const out = new Float32Array(points.length);
  for (let i = 0; i < points.length; i += 3) {
    const x = points[i] - pivot[0];
    const y = points[i + 1] - pivot[1];
    const z = points[i + 2] - pivot[2];
    out[i] = m[0] * x + m[1] * y + m[2] * z + pivot[0];
    out[i + 1] = m[3] * x + m[4] * y + m[5] * z + pivot[1];
    out[i + 2] = m[6] * x + m[7] * y + m[8] * z + pivot[2];
  }
  return out;
}

export function plantOffset(points: Float32Array, clearance = 0.012): number {
  let minY = Infinity;
  for (let i = 1; i < points.length; i += 3) minY = Math.min(minY, points[i]);
  if (!Number.isFinite(minY)) return 0;
  return clearance - minY;
}

export function shiftY(points: Float32Array, dy: number): Float32Array {
  if (!dy) return points;
  const out = points === points.slice() ? points : points.slice();
  for (let i = 1; i < out.length; i += 3) out[i] += dy;
  return out;
}

export function shouldPlant(support: string, minY: number): boolean {
  return support === 'lie' || support === 'sleep' || support === 'wake' || support === 'prostrate' || minY < -0.002;
}

export function lookHeight(clip: string, time: number): number {
  if (['sleep', 'lie_down', 'sleep_supine', 'sleep_side', 'sleep_curl'].includes(clip)) return 0.34;
  if (['prostrate', 'pray_prostrate'].includes(clip)) return 0.42;
  if (['get_up', 'wake_up'].includes(clip)) {
    const u = Math.min(1, Math.max(0, time / 8));
    return 0.34 + (0.95 - 0.34) * u;
  }
  if (['sit', 'kneel', 'pray', 'pray_gassho_sit', 'crouch'].includes(clip)) return 0.72;
  if (['orans', 'pray_orans'].includes(clip)) return 1.12;
  return 0.95;
}
