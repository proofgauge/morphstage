export function eulerMatrix(rx: number, ry: number, rz: number): Float32Array {
  const cx = Math.cos(rx);
  const sx = Math.sin(rx);
  const cy = Math.cos(ry);
  const sy = Math.sin(ry);
  const cz = Math.cos(rz);
  const sz = Math.sin(rz);
  // Rz * Ry * Rx
  const m = new Float32Array(9);
  m[0] = cz * cy;
  m[1] = cz * sy * sx - sz * cx;
  m[2] = cz * sy * cx + sz * sx;
  m[3] = sz * cy;
  m[4] = sz * sy * sx + cz * cx;
  m[5] = sz * sy * cx - cz * sx;
  m[6] = -sy;
  m[7] = cy * sx;
  m[8] = cy * cx;
  return m;
}

function mulMatVec(m: Float32Array, x: number, y: number, z: number): [number, number, number] {
  return [m[0] * x + m[1] * y + m[2] * z, m[3] * x + m[4] * y + m[5] * z, m[6] * x + m[7] * y + m[8] * z];
}

function mulMat(a: Float32Array, b: Float32Array): Float32Array {
  const o = new Float32Array(9);
  for (let r = 0; r < 3; r += 1) {
    for (let c = 0; c < 3; c += 1) {
      o[r * 3 + c] = a[r * 3] * b[c] + a[r * 3 + 1] * b[3 + c] + a[r * 3 + 2] * b[6 + c];
    }
  }
  return o;
}

export function forwardKinematics(
  bind: Float32Array,
  parents: Int16Array,
  local: Float32Array,
  root: [number, number, number],
): { joints: Float32Array; rotations: Float32Array[] } {
  const count = parents.length;
  const joints = new Float32Array(count * 3);
  const rotations: Float32Array[] = [];
  for (let i = 0; i < count; i += 1) {
    const localM = eulerMatrix(local[i * 3], local[i * 3 + 1], local[i * 3 + 2]);
    const parent = parents[i];
    if (parent < 0) {
      rotations[i] = localM;
      joints[i * 3] = bind[i * 3] + root[0];
      joints[i * 3 + 1] = bind[i * 3 + 1] + root[1];
      joints[i * 3 + 2] = bind[i * 3 + 2] + root[2];
    } else {
      rotations[i] = mulMat(rotations[parent], localM);
      const ox = bind[i * 3] - bind[parent * 3];
      const oy = bind[i * 3 + 1] - bind[parent * 3 + 1];
      const oz = bind[i * 3 + 2] - bind[parent * 3 + 2];
      const moved = mulMatVec(rotations[parent], ox, oy, oz);
      joints[i * 3] = joints[parent * 3] + moved[0];
      joints[i * 3 + 1] = joints[parent * 3 + 1] + moved[1];
      joints[i * 3 + 2] = joints[parent * 3 + 2] + moved[2];
    }
  }
  return { joints, rotations };
}

export function linearBlendSkin(
  positions: Float32Array,
  bind: Float32Array,
  skinIndex: Uint16Array,
  skinWeight: Float32Array,
  joints: Float32Array,
  rotations: Float32Array[],
): Float32Array {
  const out = new Float32Array(positions.length);
  const vcount = positions.length / 3;
  for (let v = 0; v < vcount; v += 1) {
    let x = 0;
    let y = 0;
    let z = 0;
    for (let k = 0; k < 4; k += 1) {
      const w = skinWeight[v * 4 + k];
      if (w <= 0) continue;
      const j = skinIndex[v * 4 + k];
      const rx = positions[v * 3] - bind[j * 3];
      const ry = positions[v * 3 + 1] - bind[j * 3 + 1];
      const rz = positions[v * 3 + 2] - bind[j * 3 + 2];
      const p = mulMatVec(rotations[j], rx, ry, rz);
      x += w * (p[0] + joints[j * 3]);
      y += w * (p[1] + joints[j * 3 + 1]);
      z += w * (p[2] + joints[j * 3 + 2]);
    }
    out[v * 3] = x;
    out[v * 3 + 1] = y;
    out[v * 3 + 2] = z;
  }
  return out;
}

export function skinNormals(
  normals: Float32Array,
  skinIndex: Uint16Array,
  skinWeight: Float32Array,
  rotations: Float32Array[],
): Float32Array {
  const out = new Float32Array(normals.length);
  const count = normals.length / 3;
  for (let v = 0; v < count; v += 1) {
    let x = 0;
    let y = 0;
    let z = 0;
    for (let k = 0; k < 4; k += 1) {
      const w = skinWeight[v * 4 + k];
      if (w <= 0) continue;
      const rotated = mulMatVec(rotations[skinIndex[v * 4 + k]], normals[v * 3], normals[v * 3 + 1], normals[v * 3 + 2]);
      x += w * rotated[0];
      y += w * rotated[1];
      z += w * rotated[2];
    }
    const len = Math.hypot(x, y, z) || 1;
    out[v * 3] = x / len;
    out[v * 3 + 1] = y / len;
    out[v * 3 + 2] = z / len;
  }
  return out;
}

export function recomputeNormals(positions: Float32Array, indices: Uint32Array): Float32Array {
  const normals = new Float32Array(positions.length);
  for (let i = 0; i < indices.length; i += 3) {
    const ia = indices[i] * 3;
    const ib = indices[i + 1] * 3;
    const ic = indices[i + 2] * 3;
    const ax = positions[ia];
    const ay = positions[ia + 1];
    const az = positions[ia + 2];
    const bx = positions[ib] - ax;
    const by = positions[ib + 1] - ay;
    const bz = positions[ib + 2] - az;
    const cx = positions[ic] - ax;
    const cy = positions[ic + 1] - ay;
    const cz = positions[ic + 2] - az;
    const nx = by * cz - bz * cy;
    const ny = bz * cx - bx * cz;
    const nz = bx * cy - by * cx;
    normals[ia] += nx;
    normals[ia + 1] += ny;
    normals[ia + 2] += nz;
    normals[ib] += nx;
    normals[ib + 1] += ny;
    normals[ib + 2] += nz;
    normals[ic] += nx;
    normals[ic + 1] += ny;
    normals[ic + 2] += nz;
  }
  for (let i = 0; i < normals.length; i += 3) {
    const len = Math.hypot(normals[i], normals[i + 1], normals[i + 2]) || 1;
    normals[i] /= len;
    normals[i + 1] /= len;
    normals[i + 2] /= len;
  }
  return normals;
}
