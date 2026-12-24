/* Isolated deterministic CPU sheet experiment; not connected to a character. */
import spec from '../../../../schema/cloth-inertia-prototype.json';

export const CLOTH_PROTOTYPE = spec;
type Vec = [number, number, number];
type Triangle = [number, number, number];
type Constraint = { i: number; j: number; rest: number; compliance: number; middle?: number };

const add = (a: Vec, b: Vec): Vec => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sub = (a: Vec, b: Vec): Vec => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a: Vec, x: number): Vec => [a[0] * x, a[1] * x, a[2] * x];
const dot = (a: Vec, b: Vec): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const norm = (a: Vec): number => Math.sqrt(dot(a, a));
const cross = (a: Vec, b: Vec): Vec => [
  a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0],
];
const zero = (): Vec => [0, 0, 0];

function closestTriangle(p: Vec, a: Vec, b: Vec, c: Vec): { point: Vec; bary: Vec } {
  const ab = sub(b, a), ac = sub(c, a), ap = sub(p, a);
  const d00 = dot(ab, ab), d01 = dot(ab, ac), d11 = dot(ac, ac);
  const d20 = dot(ap, ab), d21 = dot(ap, ac);
  const denominator = d00 * d11 - d01 * d01;
  if (denominator > 1e-24) {
    const v = (d11 * d20 - d01 * d21) / denominator;
    const w = (d00 * d21 - d01 * d20) / denominator;
    const u = 1 - v - w;
    if (Math.min(u, v, w) >= 0) return { point: add(add(mul(a, u), mul(b, v)), mul(c, w)), bary: [u, v, w] };
  }
  const vertices = [a, b, c];
  let bestD2 = Infinity, point = a;
  let bary: Vec = [1, 0, 0];
  for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) {
    const direction = sub(vertices[j], vertices[i]);
    const d2 = dot(direction, direction);
    const u = d2 > 1e-24 ? Math.min(1, Math.max(0, dot(sub(p, vertices[i]), direction) / d2)) : 0;
    const candidate = add(vertices[i], mul(direction, u));
    const delta = sub(candidate, p), distance2 = dot(delta, delta);
    if (distance2 < bestD2) {
      bestD2 = distance2;
      point = candidate;
      bary = zero();
      bary[i] = 1 - u;
      bary[j] = u;
    }
  }
  return { point, bary };
}

export interface StripFrame {
  tick: number;
  positions: Float64Array;
  contactCorrections: number;
  minimumTriangleGapM: number | null;
  maximumStretchRatio: number;
  minimumTriangleAreaM2: number;
}

export class ClothStrip {
  readonly rest: Vec[] = [];
  readonly triangles: Triangle[] = [];
  readonly pins: number[] = [];
  readonly hem: number[] = [];
  readonly dt = 1 / spec.step_hz;
  readonly radius = spec.pusher_radius_m + spec.clearance_m;
  private readonly invMass: number[] = [];
  private readonly constraints: Constraint[] = [];
  private readonly stretchEdges: Constraint[] = [];
  private positions: Vec[] = [];
  private velocities: Vec[] = [];
  private tick = 0;
  private contacts = 0;
  constructor(readonly pulseTicks = spec.pulse_ticks[0], readonly contactEnabled = true) {
    if (!spec.pulse_ticks.includes(pulseTicks)) throw new RangeError('Unsupported prototype pulse duration');
    const rows = spec.rows, cols = spec.columns;
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++) {
        const i = row * cols + col;
        this.rest.push([
          (col / (cols - 1) - 0.5) * spec.width_m,
          spec.top_y_m - row / (rows - 1) * spec.length_m, 0,
        ]);
        this.invMass.push(row === 0 ? 0 : 1);
        if (row === 0) this.pins.push(i);
        if (row === rows - 1 && col > 0 && col < cols - 1) this.hem.push(i);
        if (row + 1 < rows && col + 1 < cols) {
          this.triangles.push([i, i + cols, i + 1], [i + 1, i + cols, i + cols + 1]);
        }
      }
    }
    const edge = (i: number, j: number, compliance: number, stretch: boolean) => {
      const constraint = { i, j, rest: norm(sub(this.rest[i], this.rest[j])), compliance };
      this.constraints.push(constraint);
      if (stretch) this.stretchEdges.push(constraint);
    };
    const curvature = (i: number, middle: number, j: number) => {
      const rest=norm(sub(add(this.rest[i],this.rest[j]),mul(this.rest[middle],2)));
      this.constraints.push({i,j,middle,rest,compliance:spec.bend_compliance});
    };
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++) {
        const i = row * cols + col;
        if (col + 1 < cols) edge(i, i + 1, spec.stretch_compliance, true);
        if (row + 1 < rows) edge(i, i + cols, spec.stretch_compliance, true);
        if (row + 1 < rows && col + 1 < cols) {
          edge(i, i + cols + 1, spec.shear_compliance, true);
          edge(i + 1, i + cols, spec.shear_compliance, true);
        }
        if (col + 2 < cols) curvature(i,i+1,i+2);
        if (row + 2 < rows) curvature(i,i+cols,i+2*cols);
      }
    }
    this.reset();
  }

  private reset(): void {
    this.tick = 0;
    this.positions = this.rest.map(p => [...p] as Vec);
    this.velocities = this.rest.map(() => zero());
    this.contacts = 0;
  }

  pusherCenter(tick: number): Vec {
    const u = (tick - spec.pulse_start_tick) / this.pulseTicks;
    const pulse = 0 < u && u < 1 ? Math.sin(Math.PI * u) ** 2 : 0;
    return [0, spec.pusher_y_m, spec.pusher_base_z_m + spec.pusher_travel_m * pulse];
  }

  private distances(lambdas: Float64Array): void {
    for (let k = 0; k < this.constraints.length; k++) {
      const { i, j, rest, compliance, middle } = this.constraints[k];
      if (middle !== undefined) {
        const wi=this.invMass[i],wj=this.invMass[j],wm=this.invMass[middle];
        const diff=sub(add(this.positions[i],this.positions[j]),mul(this.positions[middle],2));
        const length=norm(diff),alpha=compliance/(this.dt*this.dt);
        if(length<=1e-12||wi+wj+4*wm===0)continue;
        const change=(-(length-rest)-alpha*lambdas[k])/(wi+wj+4*wm+alpha);
        lambdas[k]+=change;
        const delta=mul(diff,change/length);
        this.positions[i]=add(this.positions[i],mul(delta,wi));
        this.positions[j]=add(this.positions[j],mul(delta,wj));
        this.positions[middle]=sub(this.positions[middle],mul(delta,2*wm));
        continue;
      }
      const wi = this.invMass[i], wj = this.invMass[j];
      if (wi + wj === 0) continue;
      const diff = sub(this.positions[i], this.positions[j]), length = norm(diff);
      if (length <= 1e-12) continue;
      const alpha = compliance / (this.dt * this.dt);
      const change = (-(length - rest) - alpha * lambdas[k]) / (wi + wj + alpha);
      lambdas[k] += change;
      const delta = mul(diff, change / length);
      this.positions[i] = add(this.positions[i], mul(delta, wi));
      this.positions[j] = sub(this.positions[j], mul(delta, wj));
    }
  }

  private contact(center: Vec, normals: Vec[]): number {
    let count = 0;
    for (const tri of this.triangles) {
      const [a, b, c] = tri.map(i => this.positions[i]);
      let outside = false;
      for (let d = 0; d < 3; d++) {
        if (Math.min(a[d], b[d], c[d]) > center[d] + this.radius
          || Math.max(a[d], b[d], c[d]) < center[d] - this.radius) outside = true;
      }
      if (outside) continue;
      const { point, bary } = closestTriangle(center, a, b, c);
      const diff = sub(point, center), distance = norm(diff);
      if (distance >= this.radius) continue;
      const normal: Vec = distance > 1e-12 ? mul(diff, 1 / distance) : [0, 0, 1];
      const mass = tri.map(i => this.invMass[i]) as Vec;
      const denominator = mass[0] * bary[0] * bary[0] + mass[1] * bary[1] * bary[1] + mass[2] * bary[2] * bary[2];
      if (denominator <= 1e-12) continue;
      const multiplier = (this.radius - distance) / denominator;
      for (let v = 0; v < 3; v++) {
        const idx = tri[v], weight = mass[v] * bary[v];
        if (weight === 0) continue;
        const correction = mul(normal, weight * multiplier);
        this.positions[idx] = add(this.positions[idx], correction);
        normals[idx] = add(normals[idx], correction);
      }
      count++;
    }
    return count;
  }

  private step(): void {
    const dt = this.dt, damping = Math.exp(-spec.damping_per_s * dt);
    const before = this.positions.map(p => [...p] as Vec);
    const center = this.pusherCenter(this.tick + 1);
    const sphereVelocity = mul(sub(center, this.pusherCenter(this.tick)), 1 / dt);
    for (let i = 0; i < this.positions.length; i++) {
      if (this.invMass[i] > 0) this.velocities[i][1] -= spec.gravity_m_s2 * dt;
      this.velocities[i] = mul(this.velocities[i], damping);
      this.positions[i] = add(this.positions[i], mul(this.velocities[i], dt));
    }
    for (const i of this.pins) this.positions[i] = [...this.rest[i]] as Vec;
    const lambdas = new Float64Array(this.constraints.length), normals = this.rest.map(() => zero());
    this.contacts = 0;
    for (let i = 0; i < spec.iterations; i++) {
      this.distances(lambdas);
      if (this.contactEnabled) this.contacts += this.contact(center, normals);
    }
    if (this.contactEnabled) {
      for (let i = 0; i < spec.contact_cleanup_iterations; i++) {
        const count = this.contact(center, normals);
        this.contacts += count;
        if (!count) break;
      }
    }
    // Same local dissipative contact approximation as the Python experiment.
    for (let i = 0; i < this.positions.length; i++) {
      let velocity = mul(sub(this.positions[i], before[i]), 1 / dt);
      const length = norm(normals[i]);
      if (length > 1e-12) {
        const normal = mul(normals[i], 1 / length);
        const relative = sub(velocity, sphereVelocity);
        const speedNormal = dot(relative, normal);
        const tangent = sub(relative, mul(normal, speedNormal));
        velocity = sub(velocity, mul(normal, Math.min(0, speedNormal)));
        velocity = sub(velocity, mul(tangent, spec.contact_tangent_damping));
      }
      this.velocities[i] = velocity;
    }
    for (const i of this.pins) this.velocities[i] = zero();
    this.tick++;
  }

  private snapshot(): StripFrame {
    const center = this.pusherCenter(this.tick);
    let minGap = Infinity, minArea = Infinity, ratio = 0;
    for (const tri of this.triangles) {
      const [a, b, c] = tri.map(i => this.positions[i]);
      if (this.contactEnabled) {
        const { point } = closestTriangle(center, a, b, c);
        minGap = Math.min(minGap, norm(sub(point, center)) - this.radius);
      }
      minArea = Math.min(minArea, .5 * norm(cross(sub(b, a), sub(c, a))));
    }
    for (const { i, j, rest } of this.stretchEdges) ratio = Math.max(ratio, norm(sub(this.positions[i], this.positions[j])) / rest);
    return {
      tick: this.tick, positions: Float64Array.from(this.positions.flat()), contactCorrections: this.contacts,
      minimumTriangleGapM: this.contactEnabled ? minGap : null,
      maximumStretchRatio: ratio, minimumTriangleAreaM2: minArea,
    };
  }

  at(tick: number): StripFrame {
    if (!Number.isInteger(tick) || tick < 0 || tick > spec.end_tick) throw new RangeError('Prototype time must be a bounded integer simulation tick');
    if (tick < this.tick) this.reset();
    while (this.tick < tick) this.step();
    return this.snapshot();
  }
}
