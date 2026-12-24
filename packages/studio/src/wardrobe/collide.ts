import { recomputeNormals } from '../gnm/lbs';
import type { GarmentLayer } from './build';
import { raisedUpperArmMobility, relaxSleeveStrain } from './sleeveStrain';

export const BODY_CLEARANCE = 0.008;
export const LAYER_CLEARANCE = 0.006;
export const SHELL_LAYER_CLEARANCE = 0.014;
const LAYER_REACH = 0.05;
const SPINE = ['hips', 'spine_1', 'spine_2', 'spine_3', 'neck'];
const SEARCH_RADIUS = 0.16;
const CELL = 0.04;
const SLACK = 0.0015;

const RANK: Record<string, number> = {
  briefs: 1,
  bottom: 1,
  skirt: 1,
  top: 2,
  tunica: 2,
  chiton: 2,
  chest_wrap: 2,
  chiton_fold: 2,
  deity_drape: 2,
  venus_drape: 2,
  venus_wrap: 2,
  shendyt: 2,
  hood: 2,
  coat_body: 3,
  lapel: 3,
  cloak: 3,
  classical_cloak: 3,
  toga: 3,
  himation: 3,
  deity_fall: 3,
  renaissance_cloak: 3,
  shendyt_apron: 3,
  belt: 4,
  sash: 4,
  safe_sash: 4,
  hem_trim: 4,
};

export function garmentRank(name: string): number | null {
  if (name === 'staff' || name === 'cane' || name === 'cane_crook' || name.startsWith('glasses')) return null;
  if (name.startsWith('sandal') || name.startsWith('boot') || name.startsWith('armband') || name.startsWith('bracelet')) return 1;
  return RANK[name] ?? 2;
}

const PANEL_LIFT = new Set(['toga', 'himation', 'cloak', 'classical_cloak', 'renaissance_cloak', 'deity_fall', 'shendyt_apron']);
const RING_NAMES = new Set(['belt', 'sash', 'safe_sash', 'hem_trim', 'shendyt', 'venus_drape', 'venus_wrap', 'chest_wrap']);

function isRing(name: string): boolean {
  return RING_NAMES.has(name);
}

function isJewelry(name: string): boolean {
  return name === 'usekh' || name === 'necklace' || name === 'circlet' || name === 'headband' || name.startsWith('armband');
}

function clampToOrigin(out: Float32Array, origin: Float32Array, index: number, limit: number): void {
  const dx = out[index * 3] - origin[index * 3];
  const dy = out[index * 3 + 1] - origin[index * 3 + 1];
  const dz = out[index * 3 + 2] - origin[index * 3 + 2];
  const length = Math.hypot(dx, dy, dz);
  if (length <= limit) return;
  const scale = limit / length;
  out[index * 3] = origin[index * 3] + dx * scale;
  out[index * 3 + 1] = origin[index * 3 + 1] + dy * scale;
  out[index * 3 + 2] = origin[index * 3 + 2] + dz * scale;
}

function fitJewelry(cloth: Float32Array, indices: Uint32Array, surface: SurfaceHash, clearance: number, limit = 0.14): Float32Array {
  const origin = cloth.slice();
  const out = cloth.slice();
  const count = out.length / 3;
  for (let pass = 0; pass < 8; pass += 1) {
    let moved = false;
    for (let i = 0; i < count; i += 1) {
      const hit = surface.nearest(out[i * 3], out[i * 3 + 1], out[i * 3 + 2], SEARCH_RADIUS);
      if (!hit) continue;
      const signed = signedAt(out, i, surface, hit.index);
      if (signed >= clearance) continue;
      const amount = clearance - signed;
      out[i * 3] += surface.normals[hit.index * 3] * amount;
      out[i * 3 + 1] += surface.normals[hit.index * 3 + 1] * amount;
      out[i * 3 + 2] += surface.normals[hit.index * 3 + 2] * amount;
      clampToOrigin(out, origin, i, limit);
      moved = true;
    }
    for (let t = 0; t < indices.length; t += 3) {
      const tri = [indices[t], indices[t + 1], indices[t + 2]];
      const samples = [
        [(out[tri[0] * 3] + out[tri[1] * 3] + out[tri[2] * 3]) / 3, (out[tri[0] * 3 + 1] + out[tri[1] * 3 + 1] + out[tri[2] * 3 + 1]) / 3, (out[tri[0] * 3 + 2] + out[tri[1] * 3 + 2] + out[tri[2] * 3 + 2]) / 3],
        [(out[tri[0] * 3] + out[tri[1] * 3]) / 2, (out[tri[0] * 3 + 1] + out[tri[1] * 3 + 1]) / 2, (out[tri[0] * 3 + 2] + out[tri[1] * 3 + 2]) / 2],
        [(out[tri[1] * 3] + out[tri[2] * 3]) / 2, (out[tri[1] * 3 + 1] + out[tri[2] * 3 + 1]) / 2, (out[tri[1] * 3 + 2] + out[tri[2] * 3 + 2]) / 2],
        [(out[tri[2] * 3] + out[tri[0] * 3]) / 2, (out[tri[2] * 3 + 1] + out[tri[0] * 3 + 1]) / 2, (out[tri[2] * 3 + 2] + out[tri[0] * 3 + 2]) / 2],
      ];
      for (const sample of samples) {
        const hit = surface.nearest(sample[0], sample[1], sample[2], SEARCH_RADIUS);
        if (!hit) continue;
        const signed =
          (sample[0] - surface.points[hit.index * 3]) * surface.normals[hit.index * 3] +
          (sample[1] - surface.points[hit.index * 3 + 1]) * surface.normals[hit.index * 3 + 1] +
          (sample[2] - surface.points[hit.index * 3 + 2]) * surface.normals[hit.index * 3 + 2];
        if (signed >= clearance) continue;
        const amount = clearance - signed;
        for (const vertex of tri) {
          out[vertex * 3] += surface.normals[hit.index * 3] * amount;
          out[vertex * 3 + 1] += surface.normals[hit.index * 3 + 1] * amount;
          out[vertex * 3 + 2] += surface.normals[hit.index * 3 + 2] * amount;
          clampToOrigin(out, origin, vertex, limit);
        }
        moved = true;
      }
    }
    if (!moved) break;
  }
  for (let pass = 0; pass < 10; pass += 1) {
    let moved = false;
    for (let i = 0; i < count; i += 1) {
      const hit = surface.nearest(out[i * 3], out[i * 3 + 1], out[i * 3 + 2], SEARCH_RADIUS);
      if (!hit) continue;
      const signed = signedAt(out, i, surface, hit.index);
      if (signed >= clearance) continue;
      const amount = clearance - signed;
      out[i * 3] += surface.normals[hit.index * 3] * amount;
      out[i * 3 + 1] += surface.normals[hit.index * 3 + 1] * amount;
      out[i * 3 + 2] += surface.normals[hit.index * 3 + 2] * amount;
      clampToOrigin(out, origin, i, limit);
      moved = true;
    }
    if (!moved) break;
  }
  for (let i = 0; i < count; i += 1) {
    const hit = surface.nearest(out[i * 3], out[i * 3 + 1], out[i * 3 + 2], SEARCH_RADIUS);
    if (!hit) continue;
    const signed = signedAt(out, i, surface, hit.index);
    if (signed >= clearance) continue;
    const amount = clearance - signed;
    out[i * 3] += surface.normals[hit.index * 3] * amount;
    out[i * 3 + 1] += surface.normals[hit.index * 3 + 1] * amount;
    out[i * 3 + 2] += surface.normals[hit.index * 3 + 2] * amount;
    clampToOrigin(out, origin, i, limit);
  }
  for (let pass = 0; pass < 8; pass += 1) {
    let moved = false;
    for (let t = 0; t < indices.length; t += 3) {
      const tri = [indices[t], indices[t + 1], indices[t + 2]];
      const samples = [
        [(out[tri[0] * 3] + out[tri[1] * 3] + out[tri[2] * 3]) / 3, (out[tri[0] * 3 + 1] + out[tri[1] * 3 + 1] + out[tri[2] * 3 + 1]) / 3, (out[tri[0] * 3 + 2] + out[tri[1] * 3 + 2] + out[tri[2] * 3 + 2]) / 3],
        [(out[tri[0] * 3] + out[tri[1] * 3]) / 2, (out[tri[0] * 3 + 1] + out[tri[1] * 3 + 1]) / 2, (out[tri[0] * 3 + 2] + out[tri[1] * 3 + 2]) / 2],
        [(out[tri[1] * 3] + out[tri[2] * 3]) / 2, (out[tri[1] * 3 + 1] + out[tri[2] * 3 + 1]) / 2, (out[tri[1] * 3 + 2] + out[tri[2] * 3 + 2]) / 2],
        [(out[tri[2] * 3] + out[tri[0] * 3]) / 2, (out[tri[2] * 3 + 1] + out[tri[0] * 3 + 1]) / 2, (out[tri[2] * 3 + 2] + out[tri[0] * 3 + 2]) / 2],
      ];
      for (const sample of samples) {
        const hit = surface.nearest(sample[0], sample[1], sample[2], SEARCH_RADIUS);
        if (!hit) continue;
        const signed =
          (sample[0] - surface.points[hit.index * 3]) * surface.normals[hit.index * 3] +
          (sample[1] - surface.points[hit.index * 3 + 1]) * surface.normals[hit.index * 3 + 1] +
          (sample[2] - surface.points[hit.index * 3 + 2]) * surface.normals[hit.index * 3 + 2];
        if (signed >= 0) continue;
        const amount = clearance - signed;
        for (const vertex of tri) {
          out[vertex * 3] += surface.normals[hit.index * 3] * amount;
          out[vertex * 3 + 1] += surface.normals[hit.index * 3 + 1] * amount;
          out[vertex * 3 + 2] += surface.normals[hit.index * 3 + 2] * amount;
          clampToOrigin(out, origin, vertex, limit);
        }
        moved = true;
      }
    }
    if (!moved) break;
  }
  return out;
}

function clearFootwearFloor(cloth: Float32Array, indices: Uint32Array, surface: SurfaceHash, clearance: number): Float32Array {
  const out = cloth.slice();
  const count = out.length / 3;
  let centerX = 0;
  let centerZ = 0;
  for (let i = 0; i < count; i += 1) {
    centerX += out[i * 3];
    centerZ += out[i * 3 + 2];
  }
  centerX /= Math.max(count, 1);
  centerZ /= Math.max(count, 1);
  for (let pass = 0; pass < 8; pass += 1) {
    for (let i = 1; i < out.length; i += 3) out[i] = Math.max(out[i], 0.004);
    let moved = false;
    for (let i = 0; i < count; i += 1) {
      const hit = surface.nearest(out[i * 3], out[i * 3 + 1], out[i * 3 + 2], SEARCH_RADIUS);
      if (!hit) continue;
      const signed = signedAt(out, i, surface, hit.index);
      if (signed >= clearance) continue;
      const ny = surface.normals[hit.index * 3 + 1];
      if (ny < -0.55) {
        const dx = out[i * 3] - centerX;
        const dz = out[i * 3 + 2] - centerZ;
        const length = Math.hypot(dx, dz) || 1;
        const step = Math.max(0.003, clearance - signed);
        out[i * 3] += (dx / length) * step;
        out[i * 3 + 2] += (dz / length) * step;
      } else {
        const amount = clearance - signed;
        out[i * 3] += surface.normals[hit.index * 3] * amount;
        out[i * 3 + 1] += Math.max(surface.normals[hit.index * 3 + 1] * amount, 0);
        out[i * 3 + 2] += surface.normals[hit.index * 3 + 2] * amount;
      }
      moved = true;
    }
    for (let t = 0; t < indices.length; t += 3) {
      const tri = [indices[t], indices[t + 1], indices[t + 2]];
      const cx = (out[tri[0] * 3] + out[tri[1] * 3] + out[tri[2] * 3]) / 3;
      const cy = (out[tri[0] * 3 + 1] + out[tri[1] * 3 + 1] + out[tri[2] * 3 + 1]) / 3;
      const cz = (out[tri[0] * 3 + 2] + out[tri[1] * 3 + 2] + out[tri[2] * 3 + 2]) / 3;
      const hit = surface.nearest(cx, cy, cz, SEARCH_RADIUS);
      if (!hit) continue;
      const signed =
        (cx - surface.points[hit.index * 3]) * surface.normals[hit.index * 3] +
        (cy - surface.points[hit.index * 3 + 1]) * surface.normals[hit.index * 3 + 1] +
        (cz - surface.points[hit.index * 3 + 2]) * surface.normals[hit.index * 3 + 2];
      if (signed >= 0) continue;
      const ny = surface.normals[hit.index * 3 + 1];
      for (const vertex of tri) {
        if (ny < -0.55) {
          const dx = out[vertex * 3] - centerX;
          const dz = out[vertex * 3 + 2] - centerZ;
          const length = Math.hypot(dx, dz) || 1;
          out[vertex * 3] += (dx / length) * 0.004;
          out[vertex * 3 + 2] += (dz / length) * 0.004;
        } else {
          const amount = Math.max(0.003, -signed);
          out[vertex * 3] += surface.normals[hit.index * 3] * amount;
          out[vertex * 3 + 1] += Math.max(surface.normals[hit.index * 3 + 1] * amount, 0);
          out[vertex * 3 + 2] += surface.normals[hit.index * 3 + 2] * amount;
        }
      }
      moved = true;
    }
    if (!moved) break;
  }
  return out;
}

function hemCloth(name: string): boolean {
  if (name === 'hem_trim' || name === 'hood' || name === 'headband' || name === 'circlet' || name === 'necklace' || name === 'usekh' || name === 'chest_wrap' || name === 'chiton_fold' || name === 'shendyt_apron') return false;
  if (name.startsWith('sandal') || name.startsWith('boot') || name.startsWith('armband') || name.startsWith('bracelet') || name.startsWith('glasses')) return false;
  const rank = garmentRank(name);
  return rank === 2 || rank === 3;
}

export function staysUnderOuter(name: string): boolean {
  if (name.startsWith('sandal') || name.startsWith('boot') || name.startsWith('armband') || name.startsWith('bracelet') || name.startsWith('glasses')) return false;
  return name !== 'circlet' && name !== 'headband' && name !== 'necklace' && name !== 'usekh' && name !== 'staff' && name !== 'cane' && name !== 'cane_crook';
}

export interface WindShell {
  layer: GarmentLayer;
  skinned: Float32Array;
  posed: Float32Array;
}

/** Inner shells follow the covering shell's wind on every shared body vertex. */
export function coupleShellWind(layers: WindShell[]): WindShell[] {
  const shells = layers.filter((item) => item.layer.sources && item.layer.sources.length === item.posed.length / 3);
  shells.sort((a, b) => {
    const rank = (garmentRank(b.layer.name) ?? 0) - (garmentRank(a.layer.name) ?? 0);
    if (rank !== 0) return rank;
    return (b.layer.sources?.length ?? 0) - (a.layer.sources?.length ?? 0);
  });
  for (const outer of shells) {
    const outerRank = garmentRank(outer.layer.name);
    const sources = outer.layer.sources;
    if (outerRank == null || !sources) continue;
    const outerMap = new Map<number, number>();
    for (let i = 0; i < sources.length; i += 1) outerMap.set(sources[i], i);
    for (const inner of shells) {
      const innerRank = garmentRank(inner.layer.name);
      const innerSources = inner.layer.sources;
      if (innerRank == null || innerRank >= outerRank || !innerSources || !staysUnderOuter(inner.layer.name)) continue;
      const posed = inner.posed.slice();
      for (let i = 0; i < innerSources.length; i += 1) {
        const outerIndex = outerMap.get(innerSources[i]);
        if (outerIndex == null) continue;
        posed[i * 3] = inner.skinned[i * 3] + (outer.posed[outerIndex * 3] - outer.skinned[outerIndex * 3]);
        posed[i * 3 + 1] = inner.skinned[i * 3 + 1] + (outer.posed[outerIndex * 3 + 1] - outer.skinned[outerIndex * 3 + 1]);
        posed[i * 3 + 2] = inner.skinned[i * 3 + 2] + (outer.posed[outerIndex * 3 + 2] - outer.skinned[outerIndex * 3 + 2]);
      }
      inner.posed = posed;
    }
  }
  return layers;
}

export function spinePolyline(joints: Float32Array, jointNames: string[]): Float32Array | null {
  const points: number[] = [];
  for (const name of SPINE) {
    const index = jointNames.indexOf(name);
    if (index < 0) continue;
    points.push(joints[index * 3], joints[index * 3 + 1], joints[index * 3 + 2]);
  }
  return points.length >= 6 ? Float32Array.from(points) : null;
}

export class SurfaceHash {
  points: Float32Array;
  normals: Float32Array;
  cell: number;
  originX: number;
  originY: number;
  originZ: number;
  nx: number;
  ny: number;
  nz: number;
  heads: Int32Array;
  next: Int32Array;
  hit: { index: number; dist: number };

  constructor(points: Float32Array, normals: Float32Array, cell = CELL) {
    this.points = points;
    this.normals = normals;
    this.cell = cell;
    this.hit = { index: -1, dist: 0 };
    const count = points.length / 3;
    this.next = new Int32Array(count);
    this.next.fill(-1);
    let lowX = Infinity;
    let lowY = Infinity;
    let lowZ = Infinity;
    let highX = -Infinity;
    let highY = -Infinity;
    let highZ = -Infinity;
    for (let i = 0; i < points.length; i += 3) {
      lowX = Math.min(lowX, points[i]);
      lowY = Math.min(lowY, points[i + 1]);
      lowZ = Math.min(lowZ, points[i + 2]);
      highX = Math.max(highX, points[i]);
      highY = Math.max(highY, points[i + 1]);
      highZ = Math.max(highZ, points[i + 2]);
    }
    if (count === 0) {
      lowX = lowY = lowZ = 0;
      highX = highY = highZ = 0;
    }
    const pad = cell * 6;
    this.originX = lowX - pad;
    this.originY = lowY - pad;
    this.originZ = lowZ - pad;
    this.nx = Math.max(1, Math.ceil((highX - this.originX + pad) / cell) + 1);
    this.ny = Math.max(1, Math.ceil((highY - this.originY + pad) / cell) + 1);
    this.nz = Math.max(1, Math.ceil((highZ - this.originZ + pad) / cell) + 1);
    this.heads = new Int32Array(this.nx * this.ny * this.nz);
    this.heads.fill(-1);
    for (let i = 0; i < count; i += 1) {
      const ix = Math.min(this.nx - 1, Math.max(0, Math.floor((points[i * 3] - this.originX) / cell)));
      const iy = Math.min(this.ny - 1, Math.max(0, Math.floor((points[i * 3 + 1] - this.originY) / cell)));
      const iz = Math.min(this.nz - 1, Math.max(0, Math.floor((points[i * 3 + 2] - this.originZ) / cell)));
      const key = ix + this.nx * (iy + this.ny * iz);
      this.next[i] = this.heads[key];
      this.heads[key] = i;
    }
  }

  nearest(x: number, y: number, z: number, radius: number): { index: number; dist: number } | null {
    const cell = this.cell;
    const cx = Math.floor((x - this.originX) / cell);
    const cy = Math.floor((y - this.originY) / cell);
    const cz = Math.floor((z - this.originZ) / cell);
    const maxRing = Math.max(1, Math.ceil(radius / cell));
    let best = -1;
    let bestD = radius * radius;
    for (let ring = 0; ring <= maxRing; ring += 1) {
      for (let dx = -ring; dx <= ring; dx += 1) {
        const ix = cx + dx;
        if (ix < 0 || ix >= this.nx) continue;
        for (let dy = -ring; dy <= ring; dy += 1) {
          const iy = cy + dy;
          if (iy < 0 || iy >= this.ny) continue;
          for (let dz = -ring; dz <= ring; dz += 1) {
            if (ring && Math.max(Math.abs(dx), Math.abs(dy), Math.abs(dz)) !== ring) continue;
            const iz = cz + dz;
            if (iz < 0 || iz >= this.nz) continue;
            let index = this.heads[ix + this.nx * (iy + this.ny * iz)];
            while (index >= 0) {
              const ox = this.points[index * 3] - x;
              const oy = this.points[index * 3 + 1] - y;
              const oz = this.points[index * 3 + 2] - z;
              const dist = ox * ox + oy * oy + oz * oz;
              if (dist < bestD) {
                bestD = dist;
                best = index;
              }
              index = this.next[index];
            }
          }
        }
      }
      const margin = Math.min(
        x - (this.originX + (cx - ring) * cell),
        this.originX + (cx + ring + 1) * cell - x,
        y - (this.originY + (cy - ring) * cell),
        this.originY + (cy + ring + 1) * cell - y,
        z - (this.originZ + (cz - ring) * cell),
        this.originZ + (cz + ring + 1) * cell - z,
      );
      if (best >= 0 && bestD <= margin * margin) break;
    }
    if (best < 0) return null;
    this.hit.index = best;
    this.hit.dist = Math.sqrt(bestD);
    return this.hit;
  }
}

export function projectAgainstSources(
  cloth: Float32Array,
  body: Float32Array,
  normals: Float32Array,
  sources: Int32Array,
  clearance: number,
): Float32Array {
  const out = cloth.slice();
  for (let i = 0; i < sources.length; i += 1) {
    const src = sources[i];
    const nx = normals[src * 3];
    const ny = normals[src * 3 + 1];
    const nz = normals[src * 3 + 2];
    const signed =
      (out[i * 3] - body[src * 3]) * nx +
      (out[i * 3 + 1] - body[src * 3 + 1]) * ny +
      (out[i * 3 + 2] - body[src * 3 + 2]) * nz;
    if (signed < clearance) {
      const dx = out[i * 3] - body[src * 3];
      const dy = out[i * 3 + 1] - body[src * 3 + 1];
      const dz = out[i * 3 + 2] - body[src * 3 + 2];
      out[i * 3] = body[src * 3] + nx * clearance + (dx - signed * nx);
      out[i * 3 + 1] = body[src * 3 + 1] + ny * clearance + (dy - signed * ny);
      out[i * 3 + 2] = body[src * 3 + 2] + nz * clearance + (dz - signed * nz);
    }
  }
  return out;
}

export function enforceOuterShell(
  outer: Float32Array,
  outerSources: Int32Array,
  inner: Float32Array,
  innerSources: Int32Array,
  body: Float32Array,
  normals: Float32Array,
  clearance: number,
): Float32Array {
  const gaps = new Map<number, number>();
  for (let i = 0; i < innerSources.length; i += 1) {
    const src = innerSources[i];
    const gap =
      (inner[i * 3] - body[src * 3]) * normals[src * 3] +
      (inner[i * 3 + 1] - body[src * 3 + 1]) * normals[src * 3 + 1] +
      (inner[i * 3 + 2] - body[src * 3 + 2]) * normals[src * 3 + 2];
    gaps.set(src, gap);
  }
  const out = outer.slice();
  for (let i = 0; i < outerSources.length; i += 1) {
    const src = outerSources[i];
    const innerGap = gaps.get(src);
    if (innerGap == null) continue;
    const nx = normals[src * 3];
    const ny = normals[src * 3 + 1];
    const nz = normals[src * 3 + 2];
    const dx = out[i * 3] - body[src * 3];
    const dy = out[i * 3 + 1] - body[src * 3 + 1];
    const dz = out[i * 3 + 2] - body[src * 3 + 2];
    const gap = dx * nx + dy * ny + dz * nz;
    const need = innerGap + clearance;
    if (gap < need) {
      out[i * 3] = body[src * 3] + nx * need + (dx - gap * nx);
      out[i * 3 + 1] = body[src * 3 + 1] + ny * need + (dy - gap * ny);
      out[i * 3 + 2] = body[src * 3 + 2] + nz * need + (dz - gap * nz);
    }
  }
  return out;
}

function signedAt(cloth: Float32Array, i: number, surface: SurfaceHash, index: number): number {
  return (
    (cloth[i * 3] - surface.points[index * 3]) * surface.normals[index * 3] +
    (cloth[i * 3 + 1] - surface.points[index * 3 + 1]) * surface.normals[index * 3 + 1] +
    (cloth[i * 3 + 2] - surface.points[index * 3 + 2]) * surface.normals[index * 3 + 2]
  );
}

export function projectRingOutside(cloth: Float32Array, surface: SurfaceHash, clearance: number, maxRadius?: number): Float32Array {
  const out = cloth.slice();
  if (surface.points.length === 0 || out.length === 0) return out;
  let cx = 0;
  let cz = 0;
  const count = out.length / 3;
  for (let i = 0; i < count; i += 1) {
    cx += out[i * 3];
    cz += out[i * 3 + 2];
  }
  cx /= count;
  cz /= count;
  let startRadius = 0;
  for (let i = 0; i < count; i += 1) startRadius = Math.max(startRadius, Math.hypot(out[i * 3] - cx, out[i * 3 + 2] - cz));
  const limit = maxRadius ?? startRadius + 0.08;
  for (let i = 0; i < count; i += 1) {
    let dx = out[i * 3] - cx;
    let dz = out[i * 3 + 2] - cz;
    const length = Math.hypot(dx, dz);
    if (length < 1e-5) {
      dx = 0;
      dz = 1;
    } else {
      dx /= length;
      dz /= length;
    }
    for (let step = 0; step < 16; step += 1) {
      const hit = surface.nearest(out[i * 3], out[i * 3 + 1], out[i * 3 + 2], SEARCH_RADIUS);
      if (!hit) break;
      const signed = signedAt(out, i, surface, hit.index);
      if (signed >= clearance) break;
      const push = Math.max(0.004, clearance - signed);
      const nextRadius = Math.hypot(out[i * 3] + dx * push - cx, out[i * 3 + 2] + dz * push - cz);
      if (nextRadius > limit) break;
      out[i * 3] += dx * push;
      out[i * 3 + 2] += dz * push;
    }
  }
  return out;
}

function ringIsFlat(cloth: Float32Array): boolean {
  let y0 = Infinity;
  let y1 = -Infinity;
  for (let i = 1; i < cloth.length; i += 3) {
    y0 = Math.min(y0, cloth[i]);
    y1 = Math.max(y1, cloth[i]);
  }
  return y1 - y0 <= 0.12;
}

function ringRadiusLimit(name: string, cloth: Float32Array): number {
  let cx = 0;
  let cz = 0;
  const count = cloth.length / 3;
  for (let i = 0; i < count; i += 1) {
    cx += cloth[i * 3];
    cz += cloth[i * 3 + 2];
  }
  cx /= Math.max(count, 1);
  cz /= Math.max(count, 1);
  let radius = 0;
  for (let i = 0; i < count; i += 1) radius = Math.max(radius, Math.hypot(cloth[i * 3] - cx, cloth[i * 3 + 2] - cz));
  const growth = name === 'hem_trim' ? 0.3 : name === 'belt' || name === 'sash' || name === 'safe_sash' ? 0.24 : name === 'shendyt' || name === 'venus_drape' || name === 'venus_wrap' || name === 'chest_wrap' ? 0.16 : 0.045;
  return radius + growth;
}

function settleRingCenters(cloth: Float32Array, indices: Uint32Array, surface: SurfaceHash, clearance: number, maxRadius: number): Float32Array {
  let out = cloth.slice();
  if (out.length === 0 || indices.length < 3) return out;
  for (let pass = 0; pass < 8; pass += 1) {
    let cx = 0;
    let cz = 0;
    const count = out.length / 3;
    for (let i = 0; i < count; i += 1) {
      cx += out[i * 3];
      cz += out[i * 3 + 2];
    }
    cx /= count;
    cz /= count;
    let worst = 0;
    for (let t = 0; t < indices.length; t += 3) {
      const ia = indices[t];
      const ib = indices[t + 1];
      const ic = indices[t + 2];
      const sx = (out[ia * 3] + out[ib * 3] + out[ic * 3]) / 3;
      const sy = (out[ia * 3 + 1] + out[ib * 3 + 1] + out[ic * 3 + 1]) / 3;
      const sz = (out[ia * 3 + 2] + out[ib * 3 + 2] + out[ic * 3 + 2]) / 3;
      const hit = surface.nearest(sx, sy, sz, SEARCH_RADIUS);
      if (!hit) continue;
      const signed =
        (sx - surface.points[hit.index * 3]) * surface.normals[hit.index * 3] +
        (sy - surface.points[hit.index * 3 + 1]) * surface.normals[hit.index * 3 + 1] +
        (sz - surface.points[hit.index * 3 + 2]) * surface.normals[hit.index * 3 + 2];
      if (signed < clearance) worst = Math.max(worst, clearance - signed);
    }
    if (worst <= 0) break;
    let radius = 0;
    for (let i = 0; i < count; i += 1) radius = Math.max(radius, Math.hypot(out[i * 3] - cx, out[i * 3 + 2] - cz));
    const room = maxRadius - radius;
    if (room <= 1e-4) break;
    const grow = Math.min(worst + 0.001, room);
    for (let i = 0; i < count; i += 1) {
      const dx = out[i * 3] - cx;
      const dz = out[i * 3 + 2] - cz;
      const length = Math.hypot(dx, dz) || 1;
      out[i * 3] += (dx / length) * grow;
      out[i * 3 + 2] += (dz / length) * grow;
    }
  }
  return projectRingOutside(out, surface, clearance, maxRadius);
}

export function projectOutside(cloth: Float32Array, surface: SurfaceHash, clearance: number, iterations = 2): Float32Array {
  const out = cloth.slice();
  if (surface.points.length === 0) return out;
  for (let pass = 0; pass < iterations; pass += 1) {
    let moved = false;
    for (let i = 0; i < out.length / 3; i += 1) {
      const hit = surface.nearest(out[i * 3], out[i * 3 + 1], out[i * 3 + 2], SEARCH_RADIUS);
      if (!hit) continue;
      const signed = signedAt(out, i, surface, hit.index);
      if (signed < clearance) {
        const push = clearance - signed;
        out[i * 3] += surface.normals[hit.index * 3] * push;
        out[i * 3 + 1] += surface.normals[hit.index * 3 + 1] * push;
        out[i * 3 + 2] += surface.normals[hit.index * 3 + 2] * push;
        moved = true;
      }
    }
    if (!moved) break;
  }
  for (let pass = 0; pass < 4; pass += 1) {
    let moved = false;
    for (let i = 0; i < out.length / 3; i += 1) {
      const hit = surface.nearest(out[i * 3], out[i * 3 + 1], out[i * 3 + 2], SEARCH_RADIUS);
      if (!hit) continue;
      const signed = signedAt(out, i, surface, hit.index);
      if (signed < clearance) {
        const push = clearance - signed;
        out[i * 3] += surface.normals[hit.index * 3] * push;
        out[i * 3 + 1] += surface.normals[hit.index * 3 + 1] * push;
        out[i * 3 + 2] += surface.normals[hit.index * 3 + 2] * push;
        moved = true;
      }
    }
    if (!moved) break;
  }
  return out;
}

export function clearTriangleInteriors(cloth: Float32Array, indices: Uint32Array, surface: SurfaceHash, clearance: number, passes = 4): Float32Array {
  const out = cloth.slice();
  if (out.length === 0 || indices.length < 3) return out;
  for (let pass = 0; pass < passes; pass += 1) {
    const push = new Float32Array(out.length);
    const weight = new Float32Array(out.length / 3);
    let moved = false;
    for (let t = 0; t < indices.length; t += 3) {
      const ia = indices[t];
      const ib = indices[t + 1];
      const ic = indices[t + 2];
      const samples = [
        [out[ia * 3], out[ia * 3 + 1], out[ia * 3 + 2]],
        [out[ib * 3], out[ib * 3 + 1], out[ib * 3 + 2]],
        [out[ic * 3], out[ic * 3 + 1], out[ic * 3 + 2]],
        [(out[ia * 3] + out[ib * 3] + out[ic * 3]) / 3, (out[ia * 3 + 1] + out[ib * 3 + 1] + out[ic * 3 + 1]) / 3, (out[ia * 3 + 2] + out[ib * 3 + 2] + out[ic * 3 + 2]) / 3],
        [(out[ia * 3] + out[ib * 3]) / 2, (out[ia * 3 + 1] + out[ib * 3 + 1]) / 2, (out[ia * 3 + 2] + out[ib * 3 + 2]) / 2],
        [(out[ib * 3] + out[ic * 3]) / 2, (out[ib * 3 + 1] + out[ic * 3 + 1]) / 2, (out[ib * 3 + 2] + out[ic * 3 + 2]) / 2],
        [(out[ic * 3] + out[ia * 3]) / 2, (out[ic * 3 + 1] + out[ia * 3 + 1]) / 2, (out[ic * 3 + 2] + out[ia * 3 + 2]) / 2],
      ];
      for (const sample of samples) {
        const hit = surface.nearest(sample[0], sample[1], sample[2], SEARCH_RADIUS);
        if (!hit) continue;
        const signed =
          (sample[0] - surface.points[hit.index * 3]) * surface.normals[hit.index * 3] +
          (sample[1] - surface.points[hit.index * 3 + 1]) * surface.normals[hit.index * 3 + 1] +
          (sample[2] - surface.points[hit.index * 3 + 2]) * surface.normals[hit.index * 3 + 2];
        if (signed >= clearance) continue;
        const amount = clearance - signed;
        for (const vertex of [ia, ib, ic]) {
          push[vertex * 3] += surface.normals[hit.index * 3] * amount;
          push[vertex * 3 + 1] += surface.normals[hit.index * 3 + 1] * amount;
          push[vertex * 3 + 2] += surface.normals[hit.index * 3 + 2] * amount;
          weight[vertex] += 1;
        }
        moved = true;
      }
    }
    if (!moved) break;
    for (let i = 0; i < weight.length; i += 1) {
      if (weight[i] <= 0) continue;
      out[i * 3] += push[i * 3] / weight[i];
      out[i * 3 + 1] += push[i * 3 + 1] / weight[i];
      out[i * 3 + 2] += push[i * 3 + 2] / weight[i];
    }
  }
  for (let pass = 0; pass < 6; pass += 1) {
    let moved = false;
    for (let t = 0; t < indices.length; t += 3) {
      const tri = [indices[t], indices[t + 1], indices[t + 2]];
      const samples = [
        [out[tri[0] * 3], out[tri[0] * 3 + 1], out[tri[0] * 3 + 2]],
        [out[tri[1] * 3], out[tri[1] * 3 + 1], out[tri[1] * 3 + 2]],
        [out[tri[2] * 3], out[tri[2] * 3 + 1], out[tri[2] * 3 + 2]],
        [(out[tri[0] * 3] + out[tri[1] * 3] + out[tri[2] * 3]) / 3, (out[tri[0] * 3 + 1] + out[tri[1] * 3 + 1] + out[tri[2] * 3 + 1]) / 3, (out[tri[0] * 3 + 2] + out[tri[1] * 3 + 2] + out[tri[2] * 3 + 2]) / 3],
        [(out[tri[0] * 3] + out[tri[1] * 3]) / 2, (out[tri[0] * 3 + 1] + out[tri[1] * 3 + 1]) / 2, (out[tri[0] * 3 + 2] + out[tri[1] * 3 + 2]) / 2],
        [(out[tri[1] * 3] + out[tri[2] * 3]) / 2, (out[tri[1] * 3 + 1] + out[tri[2] * 3 + 1]) / 2, (out[tri[1] * 3 + 2] + out[tri[2] * 3 + 2]) / 2],
        [(out[tri[2] * 3] + out[tri[0] * 3]) / 2, (out[tri[2] * 3 + 1] + out[tri[0] * 3 + 1]) / 2, (out[tri[2] * 3 + 2] + out[tri[0] * 3 + 2]) / 2],
      ];
      for (const sample of samples) {
        const hit = surface.nearest(sample[0], sample[1], sample[2], SEARCH_RADIUS);
        if (!hit) continue;
        const signed =
          (sample[0] - surface.points[hit.index * 3]) * surface.normals[hit.index * 3] +
          (sample[1] - surface.points[hit.index * 3 + 1]) * surface.normals[hit.index * 3 + 1] +
          (sample[2] - surface.points[hit.index * 3 + 2]) * surface.normals[hit.index * 3 + 2];
        if (signed >= clearance) continue;
        const amount = clearance - signed;
        for (const vertex of tri) {
          out[vertex * 3] += surface.normals[hit.index * 3] * amount;
          out[vertex * 3 + 1] += surface.normals[hit.index * 3 + 1] * amount;
          out[vertex * 3 + 2] += surface.normals[hit.index * 3 + 2] * amount;
        }
        moved = true;
      }
    }
    if (!moved) break;
  }
  return out;
}

export function penetrationCount(cloth: Float32Array, surface: SurfaceHash, clearance: number): number {
  let bad = 0;
  for (let i = 0; i < cloth.length / 3; i += 1) {
    const hit = surface.nearest(cloth[i * 3], cloth[i * 3 + 1], cloth[i * 3 + 2], SEARCH_RADIUS);
    if (!hit) continue;
    const signed =
      (cloth[i * 3] - surface.points[hit.index * 3]) * surface.normals[hit.index * 3] +
      (cloth[i * 3 + 1] - surface.points[hit.index * 3 + 1]) * surface.normals[hit.index * 3 + 1] +
      (cloth[i * 3 + 2] - surface.points[hit.index * 3 + 2]) * surface.normals[hit.index * 3 + 2];
    if (signed < clearance - SLACK) bad += 1;
  }
  return bad;
}

export function bodySurface(body: Float32Array, normals: Float32Array, skin?: Uint8Array): SurfaceHash {
  if (!skin) return new SurfaceHash(body, normals);
  const points: number[] = [];
  const nrm: number[] = [];
  for (let i = 0; i < skin.length; i += 1) {
    if (!skin[i]) continue;
    points.push(body[i * 3], body[i * 3 + 1], body[i * 3 + 2]);
    nrm.push(normals[i * 3], normals[i * 3 + 1], normals[i * 3 + 2]);
  }
  return new SurfaceHash(Float32Array.from(points), Float32Array.from(nrm));
}

export interface PosedLayer {
  layer: GarmentLayer;
  posed: Float32Array;
}

function fitBusinessSleeve(
  layer: GarmentLayer, reference: Float32Array, baseline: Float32Array, body: Float32Array, normals: Float32Array,
  surface: SurfaceHash, joints: Float32Array | undefined, jointNames: string[] | undefined, innerLayers: PosedLayer[],
): Float32Array {
  const mobility = raisedUpperArmMobility(layer.skinIndex, layer.skinWeight, joints, jointNames);
  if (!layer.sources || !mobility.some(v=>v>0)) return baseline;
  const sources = layer.sources;
  const required = new Float64Array(sources.length).fill(BODY_CLEARANCE);
  const ownIndex = new Map<number,number>(Array.from(sources, (source,i)=>[source,i] as [number,number]));
  type Point = [number,number,number];
  const sourceGap = (point: Point, source: number): number =>
    (point[0]-body[3*source])*normals[3*source] +
    (point[1]-body[3*source+1])*normals[3*source+1] +
    (point[2]-body[3*source+2])*normals[3*source+2];
  for (const inner of innerLayers) {
    const innerSources = inner.layer.sources;
    if (!innerSources || 3*innerSources.length!==inner.posed.length) return baseline;
    for (let i=0;i<innerSources.length;i+=1) {
      const source=innerSources[i], own=ownIndex.get(source);
      if (own===undefined) continue;
      const gap=sourceGap([inner.posed[3*i],inner.posed[3*i+1],inner.posed[3*i+2]],source);
      required[own]=Math.max(required[own],gap+SHELL_LAYER_CLEARANCE);
    }
  }
  const signed = (point: Point): number => {
    const hit=surface.nearest(point[0],point[1],point[2],SEARCH_RADIUS);
    if (!hit) return BODY_CLEARANCE;
    const i=hit.index*3;
    return (point[0]-surface.points[i])*surface.normals[i] +
      (point[1]-surface.points[i+1])*surface.normals[i+1] +
      (point[2]-surface.points[i+2])*surface.normals[i+2];
  };
  const sampleOk=(before: Point,after: Point): boolean =>
    signed(after)>=Math.min(BODY_CLEARANCE,signed(before))-1e-5;
  const vertexOk=(i: number,before: Point,after: Point): boolean =>
    after[1]>=0.012-1e-5 && sourceGap(after,sources[i])>=required[i]-1e-5 && sampleOk(before,after);
  return relaxSleeveStrain(reference, baseline, layer.indices, mobility, vertexOk, sampleOk);
}

export function resolveGarmentCollisions(
  body: Float32Array,
  normals: Float32Array,
  skin: Uint8Array,
  layers: PosedLayer[],
  joints?: Float32Array,
  jointNames?: string[],
): PosedLayer[] {
  const surface = bodySurface(body, normals, skin);
  const spine = joints && jointNames ? spinePolyline(joints, jointNames) : null;
  const order = layers.map((item, index) => ({ item, index, rank: garmentRank(item.layer.name) }));
  order.sort((a, b) => (a.rank ?? 0) - (b.rank ?? 0));
  const resolved = layers.map((item) => ({ layer: item.layer, posed: item.posed }));
  const colliders: { rank: number; name: string; posed: Float32Array }[] = [];
  for (const entry of order) {
    if (entry.rank == null || entry.item.posed.length === 0) continue;
    let posed = entry.item.posed;
    const sources = entry.item.layer.sources;
    const shell = Boolean(sources && sources.length === posed.length / 3);
    const jewelry = isJewelry(entry.item.layer.name);
    const ring = isRing(entry.item.layer.name) && ringIsFlat(posed);
    const ringLimit = ring ? ringRadiusLimit(entry.item.layer.name, posed) : 0;
    if (shell && sources) posed = projectAgainstSources(posed, body, normals, sources, BODY_CLEARANCE);
    else if (jewelry || entry.item.layer.name.startsWith('sandal') || entry.item.layer.name.startsWith('boot')) posed = posed;
    else if (ring) posed = projectRingOutside(posed, surface, BODY_CLEARANCE, ringLimit);
    else posed = projectOutside(posed, surface, BODY_CLEARANCE, 2);
    if (!jewelry && !entry.item.layer.name.startsWith('sandal') && !entry.item.layer.name.startsWith('boot')) posed = ring ? projectRingOutside(posed, surface, BODY_CLEARANCE, ringLimit) : projectOutside(posed, surface, BODY_CLEARANCE, 1);
    if (shell && sources) posed = projectAgainstSources(posed, body, normals, sources, BODY_CLEARANCE);
    else if (jewelry || entry.item.layer.name.startsWith('sandal') || entry.item.layer.name.startsWith('boot')) posed = posed;
    else if (!ring) {
      posed = clearTriangleInteriors(posed, entry.item.layer.indices, surface, BODY_CLEARANCE);
      posed = projectOutside(posed, surface, BODY_CLEARANCE, 1);
    } else {
      posed = settleRingCenters(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, ringLimit);
    }
    for (const collider of colliders) {
      if (collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
      const inner = resolved.find((item) => item.layer.name === collider.name);
      if (!inner) continue;
      if (shell && sources && inner.layer.sources && inner.layer.sources.length === inner.posed.length / 3) {
        posed = enforceOuterShell(posed, sources, inner.posed, inner.layer.sources, body, normals, SHELL_LAYER_CLEARANCE);
      } else {
        const garmentNormals = orientNormalsOutward(collider.posed, recomputeNormals(collider.posed, inner.layer.indices), surface, inner.layer.sources, normals);
        const garment = new SurfaceHash(collider.posed, garmentNormals);
        posed = ring ? projectRingOutside(posed, garment, LAYER_CLEARANCE, ringLimit) : projectOutside(posed, garment, LAYER_CLEARANCE, 1);
        if (!shell && PANEL_LIFT.has(entry.item.layer.name)) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 24, surface);
      }
    }
    if (shell && sources) posed = projectAgainstSources(posed, body, normals, sources, BODY_CLEARANCE);
    else if (jewelry || entry.item.layer.name.startsWith('sandal') || entry.item.layer.name.startsWith('boot')) posed = posed;
    else if (ring) {
      posed = settleRingCenters(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, ringLimit);
    } else {
      posed = projectOutside(posed, surface, BODY_CLEARANCE, 1);
      for (const collider of colliders) {
        if (!PANEL_LIFT.has(entry.item.layer.name) || collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
        const inner = resolved.find((item) => item.layer.name === collider.name);
        if (inner) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 12, surface);
      }
      posed = projectOutside(posed, surface, BODY_CLEARANCE, 1);
      for (const collider of colliders) {
        if (!PANEL_LIFT.has(entry.item.layer.name) || collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
        const inner = resolved.find((item) => item.layer.name === collider.name);
        if (inner) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 12, surface);
      }
      posed = projectOutside(posed, surface, BODY_CLEARANCE, 1);
      for (const collider of colliders) {
        if (!PANEL_LIFT.has(entry.item.layer.name) || collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
        const inner = resolved.find((item) => item.layer.name === collider.name);
        if (inner) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 12, surface);
      }
      posed = projectOutside(posed, surface, BODY_CLEARANCE, 1);
      for (const collider of colliders) {
        if (!PANEL_LIFT.has(entry.item.layer.name) || collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
        const inner = resolved.find((item) => item.layer.name === collider.name);
        if (inner) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 12, surface);
      }
      if (entry.item.layer.name.startsWith('sandal') || entry.item.layer.name.startsWith('boot')) {
        for (let i = 0; i < posed.length; i += 3) posed[i + 1] = Math.max(posed[i + 1], 0.004);
      }
      posed = clearTriangleInteriors(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, 6);
      for (const collider of colliders) {
        if (!PANEL_LIFT.has(entry.item.layer.name) || collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
        const inner = resolved.find((item) => item.layer.name === collider.name);
        if (inner) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 8, surface);
      }
    }
    if (!entry.item.layer.name.startsWith('sandal') && !entry.item.layer.name.startsWith('boot')) {
      for (let i = 1; i < posed.length; i += 3) posed[i] = Math.max(posed[i], 0.012);
    }
    if (PANEL_LIFT.has(entry.item.layer.name)) {
      for (const collider of colliders) {
        if (collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
        const inner = resolved.find((item) => item.layer.name === collider.name);
        if (inner) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 12, surface);
      }
      posed = projectOutside(posed, surface, BODY_CLEARANCE, 1);
      for (const collider of colliders) {
        if (collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
        const inner = resolved.find((item) => item.layer.name === collider.name);
        if (inner) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 8, surface);
      }
      if (!entry.item.layer.name.startsWith('sandal') && !entry.item.layer.name.startsWith('boot')) {
        for (let i = 1; i < posed.length; i += 3) posed[i] = Math.max(posed[i], 0.012);
      }
    }
    if (shell) posed = posed;
    else if (jewelry) posed = fitJewelry(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, entry.item.layer.name.startsWith('armband') ? 0.12 : entry.item.layer.name === 'usekh' || entry.item.layer.name === 'necklace' ? 0.08 : 0.05);
    else if (entry.item.layer.name.startsWith('sandal') || entry.item.layer.name.startsWith('boot')) {
      posed = fitJewelry(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, 0.05);
      for (let i = 1; i < posed.length; i += 3) posed[i] = Math.max(posed[i], 0.006);
      posed = fitJewelry(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, 0.05);
    } else if (!shell) {
      posed = ring
        ? settleRingCenters(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, ringLimit || 0.4)
        : clearTriangleInteriors(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, 2);
    }
    if (!shell && !jewelry && !entry.item.layer.name.startsWith('sandal') && !entry.item.layer.name.startsWith('boot')) {
      if (!ring) posed = clearTriangleInteriors(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, 4);
      for (let i = 1; i < posed.length; i += 3) posed[i] = Math.max(posed[i], 0.012);
      if (PANEL_LIFT.has(entry.item.layer.name)) {
        for (const collider of colliders) {
          if (collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
          const inner = resolved.find((item) => item.layer.name === collider.name);
          if (inner) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 8, surface);
        }
        posed = clearTriangleInteriors(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, 4);
        for (const collider of colliders) {
          if (collider.rank >= entry.rank || !staysUnderOuter(collider.name)) continue;
          const inner = resolved.find((item) => item.layer.name === collider.name);
          if (inner) posed = liftOuterOverInner(inner.posed, posed, entry.item.layer.indices, LAYER_CLEARANCE, spine, inner.layer.indices, 6, surface);
        }
        posed = clearTriangleInteriors(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, 2);
        for (let i = 1; i < posed.length; i += 3) posed[i] = Math.max(posed[i], 0.012);
      }
    } else if (!entry.item.layer.name.startsWith('sandal') && !entry.item.layer.name.startsWith('boot')) {
      for (let i = 1; i < posed.length; i += 3) posed[i] = Math.max(posed[i], 0.012);
    }
    if (entry.item.layer.name.startsWith('sandal') || entry.item.layer.name.startsWith('boot')) {
      for (let i = 1; i < posed.length; i += 3) posed[i] = Math.max(posed[i], 0.004);
      if (shell && sources) {
        posed = projectAgainstSources(posed, body, normals, sources, BODY_CLEARANCE);
        for (let i = 1; i < posed.length; i += 3) posed[i] = Math.max(posed[i], 0.004);
      } else {
        posed = fitJewelry(posed, entry.item.layer.indices, surface, BODY_CLEARANCE, 0.05);
        posed = clearFootwearFloor(posed, entry.item.layer.indices, surface, BODY_CLEARANCE);
      }
    }
    if (shell && entry.item.layer.fitBusinessSleeve) {
      const innerLayers = colliders.filter(c=>c.rank<entry.rank! && staysUnderOuter(c.name))
        .map(c=>resolved.find(item=>item.layer.name===c.name)).filter((item): item is PosedLayer=>item!==undefined);
      posed = fitBusinessSleeve(entry.item.layer, entry.item.posed, posed, body, normals, surface, joints, jointNames, innerLayers);
    }
    resolved[entry.index] = { layer: entry.item.layer, posed };
    colliders.push({ rank: entry.rank, name: entry.item.layer.name, posed });
  }
  alignApronHem(resolved);
  seatHemTrim(resolved, surface);
  return resolved;
}

function alignApronHem(layers: PosedLayer[]): void {
  const skirt = layers.find((item) => item.layer.name === 'shendyt');
  const apron = layers.find((item) => item.layer.name === 'shendyt_apron');
  if (!skirt || !apron || skirt.posed.length === 0 || apron.posed.length === 0) return;
  let floor = Infinity;
  for (let i = 1; i < skirt.posed.length; i += 3) floor = Math.min(floor, skirt.posed[i]);
  const posed = apron.posed.slice();
  for (let i = 1; i < posed.length; i += 3) posed[i] = Math.max(posed[i], floor);
  apron.posed = posed;
}

function seatHemTrim(layers: PosedLayer[], surface: SurfaceHash): void {
  const trim = layers.find((item) => item.layer.name === 'hem_trim');
  if (!trim) return;
  const cloth = layers.filter((item) => {
    return hemCloth(item.layer.name) && item.posed.length > 0;
  });
  if (!cloth.length) return;
  const wrapping = cloth.filter((item) => {
    let minZ = Infinity;
    let maxZ = -Infinity;
    for (let i = 2; i < item.posed.length; i += 3) {
      minZ = Math.min(minZ, item.posed[i]);
      maxZ = Math.max(maxZ, item.posed[i]);
    }
    return maxZ - minZ >= 0.14;
  });
  const hems = wrapping.length ? wrapping : cloth;
  let hemY = Infinity;
  for (const item of hems) {
    for (let i = 1; i < item.posed.length; i += 3) hemY = Math.min(hemY, item.posed[i]);
  }
  hemY = Math.max(hemY, 0.012);
  const measure = hems.slice();
  const apron = layers.find((item) => item.layer.name === 'shendyt_apron');
  if (apron && apron.posed.length) measure.push(apron);
  const band: number[] = [];
  for (const item of measure) {
    const before = band.length;
    for (let i = 0; i < item.posed.length; i += 3) {
      if (item.posed[i + 1] < hemY - 0.01 || item.posed[i + 1] > hemY + 0.03) continue;
      band.push(item.posed[i], item.posed[i + 1], item.posed[i + 2]);
    }
    if (band.length === before) {
      let local = Infinity;
      for (let i = 1; i < item.posed.length; i += 3) local = Math.min(local, item.posed[i]);
      for (let i = 0; i < item.posed.length; i += 3) {
        if (item.posed[i + 1] > local + 0.04) continue;
        band.push(item.posed[i], item.posed[i + 1], item.posed[i + 2]);
      }
    }
    const indices = item.layer.indices;
    for (let t = 0; t < indices.length; t += 3) {
      const ia = indices[t] * 3;
      const ib = indices[t + 1] * 3;
      const ic = indices[t + 2] * 3;
      const cy = (item.posed[ia + 1] + item.posed[ib + 1] + item.posed[ic + 1]) / 3;
      if (cy < hemY - 0.01 || cy > hemY + 0.03) continue;
      band.push(
        (item.posed[ia] + item.posed[ib] + item.posed[ic]) / 3,
        cy,
        (item.posed[ia + 2] + item.posed[ib + 2] + item.posed[ic + 2]) / 3,
      );
    }
  }
  const placed = outerHemSamples(band);
  if (placed.length < 3) return;
  const cover: number[] = [];
  for (const item of measure) {
    for (let i = 0; i < item.posed.length; i += 3) {
      if (item.posed[i + 1] < hemY - 0.012 || item.posed[i + 1] > hemY + 0.04) continue;
      cover.push(item.posed[i], item.posed[i + 1], item.posed[i + 2]);
    }
    const indices = item.layer.indices;
    for (let t = 0; t < indices.length; t += 3) {
      const ia = indices[t] * 3;
      const ib = indices[t + 1] * 3;
      const ic = indices[t + 2] * 3;
      const cy = (item.posed[ia + 1] + item.posed[ib + 1] + item.posed[ic + 1]) / 3;
      if (cy < hemY - 0.012 || cy > hemY + 0.04) continue;
      cover.push(
        (item.posed[ia] + item.posed[ib] + item.posed[ic]) / 3,
        cy,
        (item.posed[ia + 2] + item.posed[ib + 2] + item.posed[ic + 2]) / 3,
      );
    }
  }
  const outer = cover.length >= 3 ? outerHemSamples(cover) : placed;
  let posed = placeHemRing(trim.posed, placed, hemY, 0.014);
  posed = clearHemVertices(posed, trim.layer.indices, surface, BODY_CLEARANCE);
  posed = expandHemOverCloth(posed, outer, 0.018);
  posed = clearHemVertices(posed, trim.layer.indices, surface, BODY_CLEARANCE);
  posed = expandHemOverCloth(posed, outer, 0.018);
  posed = levelHemRing(posed, hemY);
  posed = clearHemVertices(posed, trim.layer.indices, surface, BODY_CLEARANCE);
  posed = expandHemOverCloth(posed, outer, 0.018);
  posed = clearHemVertices(posed, trim.layer.indices, surface, BODY_CLEARANCE);
  posed = expandHemOverCloth(posed, outer, 0.018);
  posed = clearHemVertices(posed, trim.layer.indices, surface, BODY_CLEARANCE);
  posed = expandHemOverCloth(posed, outer, 0.018);
  posed = clearHemVertices(posed, trim.layer.indices, surface, BODY_CLEARANCE);
  posed = expandHemOverCloth(posed, outer, 0.018);
  posed = pushHemEdgesOutside(posed, trim.layer.indices, outer, 0.022);
  trim.posed = levelHemRing(posed, hemY);
}

function levelHemRing(source: Float32Array, hemY: number): Float32Array {
  const posed = source.slice();
  const ys: number[] = [];
  for (let i = 1; i < posed.length; i += 3) ys.push(posed[i]);
  ys.sort((a, b) => a - b);
  const mid = ys[Math.floor(ys.length / 2)] ?? 0;
  for (let i = 1; i < posed.length; i += 3) posed[i] = posed[i] >= mid ? hemY + 0.018 : Math.max(hemY, 0.012);
  return posed;
}

function outerHemSamples(band: number[]): number[] {
  const center = hemCenter(band);
  const radii: number[] = [];
  for (let i = 0; i < band.length; i += 3) radii.push(Math.hypot(band[i] - center.x, band[i + 2] - center.z));
  const sorted = radii.slice().sort((a, b) => a - b);
  const median = sorted[Math.floor(sorted.length / 2)] ?? 0;
  const floor = Math.max(0.05, median * 0.45);
  const kept: number[] = [];
  for (let i = 0; i < radii.length; i += 1) {
    if (radii[i] < floor) continue;
    kept.push(band[i * 3], band[i * 3 + 1], band[i * 3 + 2]);
  }
  return kept.length >= 3 ? kept : band;
}

function hemCenter(band: number[]): { x: number; z: number } {
  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;
  for (let i = 0; i < band.length; i += 3) {
    minX = Math.min(minX, band[i]);
    maxX = Math.max(maxX, band[i]);
    minZ = Math.min(minZ, band[i + 2]);
    maxZ = Math.max(maxZ, band[i + 2]);
  }
  return { x: (minX + maxX) * 0.5, z: (minZ + maxZ) * 0.5 };
}

function angleDiff(a: number, b: number): number {
  return Math.abs(((a - b + Math.PI) % (Math.PI * 2)) - Math.PI);
}

function hemRadiusAt(band: number[], center: { x: number; z: number }, angle: number, margin: number): number {
  let best = 0;
  let nearest = Infinity;
  let nearestRadius = 0.04;
  let found = false;
  for (let i = 0; i < band.length; i += 3) {
    const dx = band[i] - center.x;
    const dz = band[i + 2] - center.z;
    const heading = Math.atan2(dz, dx);
    const radius = Math.hypot(dx, dz);
    const diff = angleDiff(heading, angle);
    if (diff < nearest) {
      nearest = diff;
      nearestRadius = radius;
    }
    if (diff <= 0.4) {
      best = Math.max(best, radius);
      found = true;
    }
  }
  return (found ? best : nearestRadius) + margin;
}

function placeHemRing(source: Float32Array, band: number[], hemY: number, margin: number): Float32Array {
  const posed = source.slice();
  const center = hemCenter(band);
  const ys: number[] = [];
  for (let i = 1; i < posed.length; i += 3) ys.push(posed[i]);
  ys.sort((a, b) => a - b);
  const mid = ys[Math.floor(ys.length / 2)] ?? 0;
  for (let i = 0; i < posed.length; i += 3) {
    const angle = Math.atan2(posed[i + 2] - center.z, posed[i] - center.x);
    const radius = hemRadiusAt(band, center, angle, margin);
    posed[i] = center.x + radius * Math.cos(angle);
    posed[i + 2] = center.z + radius * Math.sin(angle);
    posed[i + 1] = posed[i + 1] >= mid ? hemY + 0.018 : hemY;
  }
  return posed;
}

function pushHemEdgesOutside(source: Float32Array, indices: Uint32Array, band: number[], margin: number): Float32Array {
  const posed = source.slice();
  if (band.length < 3 || posed.length === 0) return posed;
  const center = hemCenter(band);
  const edges = new Set<string>();
  for (let t = 0; t < indices.length; t += 3) {
    const tri = [indices[t], indices[t + 1], indices[t + 2]];
    for (let k = 0; k < 3; k += 1) {
      const a = tri[k];
      const b = tri[(k + 1) % 3];
      edges.add(a < b ? `${a},${b}` : `${b},${a}`);
    }
  }
  for (let pass = 0; pass < 4; pass += 1) {
    let moved = false;
    for (let s = 0; s < band.length; s += 3) {
      const sx = band[s];
      const sz = band[s + 2];
      for (const edge of edges) {
        const [ia, ib] = edge.split(',').map(Number);
        const ax = posed[ia * 3];
        const az = posed[ia * 3 + 2];
        const bx = posed[ib * 3];
        const bz = posed[ib * 3 + 2];
        const dx = bx - ax;
        const dz = bz - az;
        const denom = dx * dx + dz * dz;
        const u = denom < 1e-12 ? 0 : Math.min(1, Math.max(0, ((sx - ax) * dx + (sz - az) * dz) / denom));
        const cx = ax + dx * u;
        const cz = az + dz * u;
        if (Math.hypot(sx - cx, sz - cz) > 0.08) continue;
        const sampleR = Math.hypot(sx - center.x, sz - center.z);
        const edgeR = Math.hypot(cx - center.x, cz - center.z);
        if (sampleR + margin <= edgeR) continue;
        const rx = cx - center.x;
        const rz = cz - center.z;
        const length = Math.hypot(rx, rz) || 1;
        const push = sampleR + margin - edgeR;
        posed[ia * 3] += (rx / length) * push;
        posed[ia * 3 + 2] += (rz / length) * push;
        posed[ib * 3] += (rx / length) * push;
        posed[ib * 3 + 2] += (rz / length) * push;
        moved = true;
      }
    }
    if (!moved) break;
  }
  return posed;
}

function expandHemOverCloth(source: Float32Array, band: number[], margin: number): Float32Array {
  const posed = source.slice();
  const center = hemCenter(band);
  const count = posed.length / 3;
  const angles = new Float32Array(count);
  const radii = new Float32Array(count);
  for (let i = 0; i < count; i += 1) {
    const dx = posed[i * 3] - center.x;
    const dz = posed[i * 3 + 2] - center.z;
    angles[i] = Math.atan2(dz, dx);
    radii[i] = Math.hypot(dx, dz);
  }
  for (let s = 0; s < band.length; s += 3) {
    const dx = band[s] - center.x;
    const dz = band[s + 2] - center.z;
    const heading = Math.atan2(dz, dx);
    const need = Math.hypot(dx, dz) + margin;
    for (let i = 0; i < count; i += 1) {
      if (angleDiff(angles[i], heading) > 0.4 || radii[i] >= need) continue;
      posed[i * 3] = center.x + need * Math.cos(angles[i]);
      posed[i * 3 + 2] = center.z + need * Math.sin(angles[i]);
      radii[i] = need;
    }
  }
  return posed;
}

function clearHemVertices(cloth: Float32Array, indices: Uint32Array, surface: SurfaceHash, clearance: number): Float32Array {
  const out = cloth.slice();
  const count = out.length / 3;
  for (let pass = 0; pass < 16; pass += 1) {
    let moved = false;
    let midX = 0;
    let midZ = 0;
    for (let k = 0; k < count; k += 1) {
      midX += out[k * 3];
      midZ += out[k * 3 + 2];
    }
    midX /= count;
    midZ /= count;
    for (let i = 0; i < count; i += 1) {
      const hit = surface.nearest(out[i * 3], out[i * 3 + 1], out[i * 3 + 2], SEARCH_RADIUS);
      if (!hit) continue;
      const signed = signedAt(out, i, surface, hit.index);
      if (signed >= clearance) continue;
      const amount = Math.max(clearance - signed, 0.004);
      let px = surface.normals[hit.index * 3] * amount;
      let pz = surface.normals[hit.index * 3 + 2] * amount;
      const dx = out[i * 3] - midX;
      const dz = out[i * 3 + 2] - midZ;
      const length = Math.hypot(dx, dz) || 1;
      if (Math.hypot(px, pz) < 1e-4 || px * dx + pz * dz <= 0) {
        px = (dx / length) * amount;
        pz = (dz / length) * amount;
      }
      out[i * 3] += px;
      out[i * 3 + 2] += pz;
      moved = true;
    }
    if (!moved) break;
  }
  for (let pass = 0; pass < 12; pass += 1) {
    let moved = false;
    let midX = 0;
    let midZ = 0;
    for (let i = 0; i < count; i += 1) {
      midX += out[i * 3];
      midZ += out[i * 3 + 2];
    }
    midX /= count;
    midZ /= count;
    for (let t = 0; t < indices.length; t += 3) {
      const tri = [indices[t], indices[t + 1], indices[t + 2]];
      const cx = (out[tri[0] * 3] + out[tri[1] * 3] + out[tri[2] * 3]) / 3;
      const cy = (out[tri[0] * 3 + 1] + out[tri[1] * 3 + 1] + out[tri[2] * 3 + 1]) / 3;
      const cz = (out[tri[0] * 3 + 2] + out[tri[1] * 3 + 2] + out[tri[2] * 3 + 2]) / 3;
      const hit = surface.nearest(cx, cy, cz, SEARCH_RADIUS);
      if (!hit) continue;
      const signed =
        (cx - surface.points[hit.index * 3]) * surface.normals[hit.index * 3] +
        (cy - surface.points[hit.index * 3 + 1]) * surface.normals[hit.index * 3 + 1] +
        (cz - surface.points[hit.index * 3 + 2]) * surface.normals[hit.index * 3 + 2];
      if (signed >= 0) continue;
      const amount = clearance - signed;
      let px = surface.normals[hit.index * 3] * amount;
      let pz = surface.normals[hit.index * 3 + 2] * amount;
      const dx = cx - midX;
      const dz = cz - midZ;
      const length = Math.hypot(dx, dz) || 1;
      if (Math.hypot(px, pz) < 1e-5 || px * dx + pz * dz <= 0 || signed < -0.004) {
        px = (dx / length) * amount;
        pz = (dz / length) * amount;
      }
      for (const vertex of tri) {
        out[vertex * 3] += px;
        out[vertex * 3 + 2] += pz;
      }
      moved = true;
    }
    if (!moved) break;
  }
  for (let i = 1; i < out.length; i += 3) out[i] = Math.max(out[i], 0.012);
  return out;
}

function orientNormalsOutward(
  points: Float32Array,
  normals: Float32Array,
  body: SurfaceHash,
  sources?: Int32Array,
  bodyNormals?: Float32Array,
): Float32Array {
  const out = normals.slice();
  if (sources && bodyNormals && sources.length === points.length / 3) {
    for (let i = 0; i < sources.length; i += 1) {
      const src = sources[i];
      const dot =
        out[i * 3] * bodyNormals[src * 3] +
        out[i * 3 + 1] * bodyNormals[src * 3 + 1] +
        out[i * 3 + 2] * bodyNormals[src * 3 + 2];
      if (dot < 0) {
        out[i * 3] *= -1;
        out[i * 3 + 1] *= -1;
        out[i * 3 + 2] *= -1;
      }
    }
    return out;
  }
  for (let i = 0; i < points.length / 3; i += 1) {
    const hit = body.nearest(points[i * 3], points[i * 3 + 1], points[i * 3 + 2], SEARCH_RADIUS);
    if (!hit) continue;
    const dot =
      out[i * 3] * body.normals[hit.index * 3] +
      out[i * 3 + 1] * body.normals[hit.index * 3 + 1] +
      out[i * 3 + 2] * body.normals[hit.index * 3 + 2];
    if (dot < 0) {
      out[i * 3] *= -1;
      out[i * 3 + 1] *= -1;
      out[i * 3 + 2] *= -1;
    }
  }
  return out;
}

function closestOnSpine(px: number, py: number, pz: number, spine: Float32Array): [number, number, number] {
  let bestX = spine[0];
  let bestY = spine[1];
  let bestZ = spine[2];
  let bestD = Infinity;
  for (let i = 0; i < spine.length / 3 - 1; i += 1) {
    const ax = spine[i * 3];
    const ay = spine[i * 3 + 1];
    const az = spine[i * 3 + 2];
    const bx = spine[i * 3 + 3] - ax;
    const by = spine[i * 3 + 4] - ay;
    const bz = spine[i * 3 + 5] - az;
    const denom = bx * bx + by * by + bz * bz;
    const t = denom < 1e-12 ? 0 : Math.min(1, Math.max(0, ((px - ax) * bx + (py - ay) * by + (pz - az) * bz) / denom));
    const qx = ax + bx * t;
    const qy = ay + by * t;
    const qz = az + bz * t;
    const dist = (px - qx) ** 2 + (py - qy) ** 2 + (pz - qz) ** 2;
    if (dist < bestD) {
      bestD = dist;
      bestX = qx;
      bestY = qy;
      bestZ = qz;
    }
  }
  return [bestX, bestY, bestZ];
}

function spineAway(px: number, py: number, pz: number, spine: Float32Array, _surface?: SurfaceHash): [number, number, number] {
  const [cx, , cz] = closestOnSpine(px, py, pz, spine);
  const dx = px - cx;
  const dz = pz - cz;
  const length = Math.hypot(dx, dz);
  if (length < 1e-5) return [0, 0, 1];
  return [dx / length, 0, dz / length];
}

const HIT = { x: 0, y: 0, z: 0, corner: false };

function closestOnTriangle(
  px: number,
  py: number,
  pz: number,
  ax: number,
  ay: number,
  az: number,
  bx: number,
  by: number,
  bz: number,
  cx: number,
  cy: number,
  cz: number,
): void {
  const abx = bx - ax;
  const aby = by - ay;
  const abz = bz - az;
  const acx = cx - ax;
  const acy = cy - ay;
  const acz = cz - az;
  const apx = px - ax;
  const apy = py - ay;
  const apz = pz - az;
  const d1 = abx * apx + aby * apy + abz * apz;
  const d2 = acx * apx + acy * apy + acz * apz;
  if (d1 <= 0 && d2 <= 0) {
    HIT.x = ax;
    HIT.y = ay;
    HIT.z = az;
    HIT.corner = true;
    return;
  }
  const bpx = px - bx;
  const bpy = py - by;
  const bpz = pz - bz;
  const d3 = abx * bpx + aby * bpy + abz * bpz;
  const d4 = acx * bpx + acy * bpy + acz * bpz;
  if (d3 >= 0 && d4 <= d3) {
    HIT.x = bx;
    HIT.y = by;
    HIT.z = bz;
    HIT.corner = true;
    return;
  }
  const vc = d1 * d4 - d3 * d2;
  if (vc <= 0 && d1 >= 0 && d3 <= 0) {
    const span = d1 - d3;
    const t = Math.abs(span) < 1e-12 ? 0 : d1 / span;
    HIT.x = ax + abx * t;
    HIT.y = ay + aby * t;
    HIT.z = az + abz * t;
    HIT.corner = false;
    return;
  }
  const cpx = px - cx;
  const cpy = py - cy;
  const cpz = pz - cz;
  const d5 = abx * cpx + aby * cpy + abz * cpz;
  const d6 = acx * cpx + acy * cpy + acz * cpz;
  if (d6 >= 0 && d5 <= d6) {
    HIT.x = cx;
    HIT.y = cy;
    HIT.z = cz;
    HIT.corner = true;
    return;
  }
  const vb = d5 * d2 - d1 * d6;
  if (vb <= 0 && d2 >= 0 && d6 <= 0) {
    const span = d2 - d6;
    const t = Math.abs(span) < 1e-12 ? 0 : d2 / span;
    HIT.x = ax + acx * t;
    HIT.y = ay + acy * t;
    HIT.z = az + acz * t;
    HIT.corner = false;
    return;
  }
  const va = d3 * d6 - d5 * d4;
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) {
    const span = d4 - d3 + (d5 - d6);
    const t = Math.abs(span) < 1e-12 ? 0 : (d4 - d3) / span;
    HIT.x = bx + (cx - bx) * t;
    HIT.y = by + (cy - by) * t;
    HIT.z = bz + (cz - bz) * t;
    HIT.corner = false;
    return;
  }
  const total = va + vb + vc;
  if (Math.abs(total) < 1e-12) {
    HIT.x = ax;
    HIT.y = ay;
    HIT.z = az;
    HIT.corner = true;
    return;
  }
  const v = vb / total;
  const w = vc / total;
  HIT.x = ax + abx * v + acx * w;
  HIT.y = ay + aby * v + acy * w;
  HIT.z = az + abz * v + acz * w;
  HIT.corner = false;
}

function liftOuterOverInner(
  inner: Float32Array,
  outer: Float32Array,
  indices: Uint32Array,
  clearance: number,
  spine: Float32Array | null,
  _innerIndices: Uint32Array,
  passes: number,
  surface?: SurfaceHash,
): Float32Array {
  if (!spine || inner.length === 0 || outer.length === 0) return outer;
  const out = outer.slice();
  const samples = inner;
  const sampleCount = samples.length / 3;
  if (sampleCount === 0 || indices.length < 3) return out;
  let lowX = Infinity;
  let lowY = Infinity;
  let lowZ = Infinity;
  let highX = -Infinity;
  let highY = -Infinity;
  let highZ = -Infinity;
  for (let s = 0; s < samples.length; s += 3) {
    lowX = Math.min(lowX, samples[s]);
    lowY = Math.min(lowY, samples[s + 1]);
    lowZ = Math.min(lowZ, samples[s + 2]);
    highX = Math.max(highX, samples[s]);
    highY = Math.max(highY, samples[s + 1]);
    highZ = Math.max(highZ, samples[s + 2]);
  }
  const cell = 0.04;
  const originX = lowX - cell;
  const originY = lowY - cell;
  const originZ = lowZ - cell;
  const nx = Math.max(1, Math.ceil((highX - originX) / cell) + 1);
  const ny = Math.max(1, Math.ceil((highY - originY) / cell) + 1);
  const nz = Math.max(1, Math.ceil((highZ - originZ) / cell) + 1);
  const heads = new Int32Array(nx * ny * nz);
  heads.fill(-1);
  const next = new Int32Array(sampleCount);
  next.fill(-1);
  for (let i = 0; i < sampleCount; i += 1) {
    const ix = Math.min(nx - 1, Math.max(0, Math.floor((samples[i * 3] - originX) / cell)));
    const iy = Math.min(ny - 1, Math.max(0, Math.floor((samples[i * 3 + 1] - originY) / cell)));
    const iz = Math.min(nz - 1, Math.max(0, Math.floor((samples[i * 3 + 2] - originZ) / cell)));
    const key = ix + nx * (iy + ny * iz);
    next[i] = heads[key];
    heads[key] = i;
  }
  const bestD = new Float32Array(sampleCount);
  const bestTri = new Int32Array(sampleCount);
  const bestSigned = new Float32Array(sampleCount);
  const awayByTri = new Float32Array(indices.length);
  for (let pass = 0; pass < passes; pass += 1) {
    bestD.fill(LAYER_REACH);
    bestTri.fill(-1);
    const push = new Float32Array(out.length / 3);
    const direction = new Float32Array(out.length);
    for (let t = 0; t < indices.length; t += 3) {
      const ia = indices[t] * 3;
      const ib = indices[t + 1] * 3;
      const ic = indices[t + 2] * 3;
      const ax = out[ia];
      const ay = out[ia + 1];
      const az = out[ia + 2];
      const bx = out[ib];
      const by = out[ib + 1];
      const bz = out[ib + 2];
      const cx = out[ic];
      const cy = out[ic + 1];
      const cz = out[ic + 2];
      const centX = (ax + bx + cx) / 3;
      const centY = (ay + by + cy) / 3;
      const centZ = (az + bz + cz) / 3;
      const away = spineAway(centX, centY, centZ, spine, surface);
      awayByTri[t] = away[0];
      awayByTri[t + 1] = away[1];
      awayByTri[t + 2] = away[2];
      const radius = Math.max(
        Math.hypot(ax - centX, ay - centY, az - centZ),
        Math.hypot(bx - centX, by - centY, bz - centZ),
        Math.hypot(cx - centX, cy - centY, cz - centZ),
      );
      const reach = LAYER_REACH + radius;
      const reach2 = reach * reach;
      const minX = Math.min(ax, bx, cx) - LAYER_REACH;
      const minY = Math.min(ay, by, cy) - LAYER_REACH;
      const minZ = Math.min(az, bz, cz) - LAYER_REACH;
      const maxX = Math.max(ax, bx, cx) + LAYER_REACH;
      const maxY = Math.max(ay, by, cy) + LAYER_REACH;
      const maxZ = Math.max(az, bz, cz) + LAYER_REACH;
      const x0 = Math.min(nx - 1, Math.max(0, Math.floor((minX - originX) / cell)));
      const y0 = Math.min(ny - 1, Math.max(0, Math.floor((minY - originY) / cell)));
      const z0 = Math.min(nz - 1, Math.max(0, Math.floor((minZ - originZ) / cell)));
      const x1 = Math.min(nx - 1, Math.max(0, Math.floor((maxX - originX) / cell)));
      const y1 = Math.min(ny - 1, Math.max(0, Math.floor((maxY - originY) / cell)));
      const z1 = Math.min(nz - 1, Math.max(0, Math.floor((maxZ - originZ) / cell)));
      for (let iz = z0; iz <= z1; iz += 1) {
        for (let iy = y0; iy <= y1; iy += 1) {
          for (let ix = x0; ix <= x1; ix += 1) {
            let sample = heads[ix + nx * (iy + ny * iz)];
            while (sample >= 0) {
              const px = samples[sample * 3];
              const py = samples[sample * 3 + 1];
              const pz = samples[sample * 3 + 2];
              const linked = next[sample];
              const ox = px - centX;
              const oy = py - centY;
              const oz = pz - centZ;
              if (px < minX || py < minY || pz < minZ || px > maxX || py > maxY || pz > maxZ || ox * ox + oy * oy + oz * oz > reach2) {
                sample = linked;
                continue;
              }
              closestOnTriangle(px, py, pz, ax, ay, az, bx, by, bz, cx, cy, cz);
              if (!HIT.corner) {
                const dx = px - HIT.x;
                const dy = py - HIT.y;
                const dz = pz - HIT.z;
                const dist2 = dx * dx + dy * dy + dz * dz;
                if (dist2 < bestD[sample] * bestD[sample]) {
                  bestD[sample] = Math.sqrt(dist2);
                  bestTri[sample] = t;
                  bestSigned[sample] = dx * awayByTri[t] + dy * awayByTri[t + 1] + dz * awayByTri[t + 2];
                }
              }
              sample = linked;
            }
          }
        }
      }
    }
    let moved = false;
    let pokes = 0;
    for (let sample = 0; sample < sampleCount; sample += 1) {
      const tri = bestTri[sample];
      if (tri < 0 || bestSigned[sample] <= -clearance) continue;
      if (bestSigned[sample] > 0.0005) pokes += 1;
      const need = Math.min(0.4, bestSigned[sample] + clearance);
      for (let k = 0; k < 3; k += 1) {
        const vertex = indices[tri + k];
        if (need > push[vertex]) {
          push[vertex] = need;
          direction[vertex * 3] = awayByTri[tri];
          direction[vertex * 3 + 1] = awayByTri[tri + 1];
          direction[vertex * 3 + 2] = awayByTri[tri + 2];
          moved = true;
        }
      }
    }
    if (pokes === 0 || !moved) break;
    for (let i = 0; i < push.length; i += 1) {
      if (push[i] <= 0) continue;
      out[i * 3] += direction[i * 3] * push[i];
      out[i * 3 + 1] += direction[i * 3 + 1] * push[i];
      out[i * 3 + 2] += direction[i * 3 + 2] * push[i];
    }
  }
  return out;
}
