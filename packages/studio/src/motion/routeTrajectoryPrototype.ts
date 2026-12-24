/* Isolated stateless CPU route/time prototype: XZ plane, +Y up. */
type Vec = [number, number];
export interface RouteWaypoint {
  x: number; z: number; speed_mps?: number; hold_s?: number;
  round_radius_m?: number; stop?: boolean;
}
export interface RouteSettings {
  accel_mps2: number; decel_mps2: number; yaw_rate_rad_s: number;
  lateral_accel_mps2: number; stride_m: number; corridor_m: number;
}
interface Point { xz: Vec; speed: number; hold: number; radius: number; stop: boolean }
interface Primitive {
  kind: 'line' | 'arc'; p0: Vec; p1: Vec; u: Vec; length_m: number;
  cap: number; stop_after: boolean; hold_after: number;
  s0: number; s1: number; h0: number; h1: number;
  center?: Vec; radius_m?: number; sign?: number; angle_rad?: number;
}
interface Corner {
  entry: Vec; exit: Vec; arc: Primitive | null; stop: boolean;
  mode: 'straight' | 'stop' | 'stop_turn' | 'round';
  trim_m?: number; radius_m?: number; deviation_m?: number;
}
type Pending =
  | { state: 'move'; primitive: number; local: number; ds: number; v0: number; a: number }
  | { state: 'hold'; s: number; xz: Vec; heading: number }
  | { state: 'turn'; s: number; xz: Vec; heading: number; delta: number };
type Timed = Pending & { t0: number; t1: number };
export interface RouteGeometry {
  position: [number, number, number]; distance_m: number;
  heading_rad: number; phase_cycles: number;
}
export interface RouteSample extends RouteGeometry {
  time_s: number; speed_mps: number; acceleration_mps2: number;
  state: 'move' | 'turn' | 'hold' | 'end';
}

const EPS = 1e-9, PI = Math.PI, TAU = 2 * PI, MAX_ROUND_DEFLECTION = 2 * PI / 3;
const DEFAULTS: RouteSettings = { accel_mps2: 1.2, decel_mps2: 1.5, yaw_rate_rad_s: 1.8,
  lateral_accel_mps2: 1.5, stride_m: .75, corridor_m: 0 };

function number(value: unknown, label: string, positive = false, nonnegative = false): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || (positive && value <= 0) || (nonnegative && value < 0)) throw new RangeError('Invalid ' + label);
  return value;
}
function unit(a: Vec, b: Vec): [Vec, number] {
  const dx = b[0] - a[0], dz = b[1] - a[1], length = Math.hypot(dx, dz);
  if (!Number.isFinite(length) || length <= EPS) throw new RangeError('Route segment must have finite nonzero length');
  return [[dx / length, dz / length], length];
}
function delta(previous: number, raw: number): number {
  const x = raw - previous + PI;
  const d = (x % TAU + TAU) % TAU - PI;
  return d === -PI ? PI : d;
}
const heading = (u: Vec) => Math.atan2(u[0], u[1]);
function right(ends: number[], x: number): number {
  let lo = 0, hi = ends.length;
  while (lo < hi) { const mid = Math.floor((lo + hi) / 2); if (x < ends[mid]) hi = mid; else lo = mid + 1; }
  return lo;
}
function normalize(waypoints: readonly RouteWaypoint[], settings?: Partial<RouteSettings> | null): [Point[], RouteSettings] {
  if (!Array.isArray(waypoints) || waypoints.length < 2) throw new RangeError('At least two waypoints required');
  if (settings != null && (typeof settings !== 'object' || Array.isArray(settings))) throw new RangeError('Invalid route settings');
  const cfg: RouteSettings = { ...DEFAULTS };
  for (const name of Object.keys(DEFAULTS) as (keyof RouteSettings)[]) {
    if (settings && name in settings) cfg[name] = number(settings[name], name, name !== 'corridor_m', name === 'corridor_m');
  }
  const points: Point[] = [];
  for (const source of waypoints as readonly RouteWaypoint[]) {
    if (!source || typeof source !== 'object' || Array.isArray(source)) throw new RangeError('Invalid waypoint');
    const xz: Vec = [number(source.x, 'x'), number(source.z, 'z')];
    const speed = number(source.speed_mps === undefined ? 1.4 : source.speed_mps, 'speed_mps', true);
    if (!Number.isFinite(speed * speed)) throw new RangeError('Speed squared overflows');
    const hold = number(source.hold_s === undefined ? 0 : source.hold_s, 'hold_s', false, true);
    const radius = number(source.round_radius_m === undefined ? 0 : source.round_radius_m, 'round_radius_m', false, true);
    const stop = source.stop === undefined ? false : source.stop;
    if (typeof stop !== 'boolean') throw new RangeError('stop must be boolean');
    const point: Point = { xz, speed, hold, radius, stop: stop || hold > 0 };
    const old = points[points.length - 1];
    if (old && old.xz[0] === xz[0] && old.xz[1] === xz[1]) {
      points.pop(); point.hold += old.hold; point.stop ||= old.stop;
      if (!Number.isFinite(point.hold)) throw new RangeError('Hold duration overflow');
    }
    points.push(point);
  }
  if (points.length < 2) throw new RangeError('Route has no length');
  return [points, cfg];
}
const emptyTiming = () => ({ s0: 0, s1: 0, h0: 0, h1: 0 });

export class RouteTrajectory {
  readonly points: Point[];
  readonly settings: RouteSettings;
  readonly corners: { waypoint: number; mode: Corner['mode']; angle_rad: number; radius_m: number; deviation_m: number; trim_m: number }[] = [];
  readonly primitives: Primitive[] = [];
  readonly boundary_speeds: number[];
  readonly timeline: Timed[] = [];
  readonly distance_m: number;
  readonly duration_s: number;
  private readonly ends: number[];
  private readonly timeEnds: number[];

  constructor(waypoints: readonly RouteWaypoint[], settings?: Partial<RouteSettings> | null) {
    [this.points, this.settings] = normalize(waypoints, settings);
    const p = this.points, c = this.settings;
    const segments = p.slice(0, -1).map((q, i) => unit(q.xz, p[i + 1].xz));
    const corners: Corner[] = p.map(q => ({ entry: q.xz, exit: q.xz, arc: null,
      stop: q.stop, mode: q.stop ? 'stop' : 'straight' }));
    for (let i = 1; i < p.length - 1; i++) {
      const u = segments[i - 1][0], v = segments[i][0];
      const cross = u[0] * v[1] - u[1] * v[0], dot = Math.max(-1, Math.min(1, u[0] * v[0] + u[1] * v[1]));
      const angle = Math.atan2(Math.abs(cross), dot), q = corners[i];
      if (angle > EPS) {
        q.stop = true; q.mode = 'stop_turn';
        if (!p[i].stop && angle < MAX_ROUND_DEFLECTION && p[i].radius > 0 && c.corridor_m > 0) {
          const tan = Math.tan(angle / 2), factor = 2 * Math.sin(angle / 4) ** 2;
          const r = Math.min(p[i].radius, .45 * Math.min(segments[i - 1][1], segments[i][1]) / tan, c.corridor_m / factor);
          const trim = r * tan;
          if (r > EPS && trim > EPS) {
            const [x, z] = p[i].xz, entry: Vec = [x - trim * u[0], z - trim * u[1]], exit: Vec = [x + trim * v[0], z + trim * v[1]];
            const sign = cross > 0 ? 1 : -1, center: Vec = [entry[0] - sign * r * u[1], entry[1] + sign * r * u[0]];
            const cap = Math.min(p[i - 1].speed, p[i].speed, Math.sqrt(c.lateral_accel_mps2 * r), c.yaw_rate_rad_s * r);
            q.entry = entry; q.exit = exit; q.stop = false; q.mode = 'round';
            q.arc = { kind: 'arc', p0: entry, p1: exit, center, u, radius_m: r, sign,
              angle_rad: angle, length_m: r * angle, cap, stop_after: false, hold_after: 0, ...emptyTiming() };
            q.trim_m = trim; q.radius_m = r; q.deviation_m = r * factor;
          }
        }
      }
      this.corners.push({ waypoint: i, mode: q.mode, angle_rad: angle,
        radius_m: q.radius_m ?? 0, deviation_m: q.deviation_m ?? 0, trim_m: q.trim_m ?? 0 });
    }
    for (let i = 0; i < p.length - 1; i++) {
      const start = corners[i].exit, end = corners[i + 1].entry, [u, length] = unit(start, end);
      this.primitives.push({ kind: 'line', p0: start, p1: end, u, length_m: length, cap: p[i].speed,
        stop_after: corners[i + 1].stop || i + 1 === p.length - 1, hold_after: p[i + 1].hold, ...emptyTiming() });
      const arc = corners[i + 1].arc;
      if (arc) this.primitives.push(arc);
    }
    let distance = 0, previous: number | undefined;
    for (const q of this.primitives) {
      const raw = heading(q.u), h: number = previous === undefined ? raw : previous + delta(previous, raw);
      q.s0 = distance; distance += q.length_m;
      if (!Number.isFinite(distance) || distance <= q.s0 || !Number.isFinite(q.cap) || q.cap <= 0) throw new RangeError('Invalid route primitive');
      q.s1 = distance; q.h0 = h;
      previous = q.kind === 'arc' ? h - q.sign! * q.angle_rad! : h;
      q.h1 = previous;
    }
    this.distance_m = distance;
    if (!Number.isFinite(distance / c.stride_m)) throw new RangeError('Phase distance overflow');
    this.ends = this.primitives.map(q => q.s1);
    const a = c.accel_mps2, d = c.decel_mps2, n = this.primitives.length;
    const speeds = [0];
    for (let i = 1; i < n; i++) speeds.push(this.primitives[i - 1].stop_after ? 0 : Math.min(this.primitives[i - 1].cap, this.primitives[i].cap));
    speeds.push(0);
    for (let i = 0; i < n; i++) speeds[i + 1] = Math.min(speeds[i + 1], Math.sqrt(speeds[i] ** 2 + 2 * a * this.primitives[i].length_m));
    for (let i = n - 1; i >= 0; i--) speeds[i] = Math.min(speeds[i], Math.sqrt(speeds[i + 1] ** 2 + 2 * d * this.primitives[i].length_m));
    this.boundary_speeds = speeds;
    let t = 0;
    const append = (record: Pending, duration: number) => {
      if (duration <= 0) return;
      const end = t + duration;
      if (end <= t && duration <= EPS) return;
      if (!Number.isFinite(end) || end <= t) throw new RangeError('Invalid motion duration');
      this.timeline.push({ ...record, t0: t, t1: end }); t = end;
    };
    const hold = (q: Primitive, atEnd: boolean, duration: number) =>
      append({ state: 'hold', s: atEnd ? q.s1 : q.s0, xz: atEnd ? q.p1 : q.p0, heading: atEnd ? q.h1 : q.h0 }, duration);
    hold(this.primitives[0], false, p[0].hold);
    for (let i = 0; i < n; i++) {
      const q = this.primitives[i], length = q.length_m, v0 = speeds[i], v1 = speeds[i + 1];
      const peak2 = (2 * a * d * length + d * v0 ** 2 + a * v1 ** 2) / (a + d);
      if (!Number.isFinite(peak2)) throw new RangeError('Velocity envelope overflow');
      const vp = Math.max(v0, v1, Math.min(q.cap, Math.sqrt(Math.max(0, peak2))));
      if (vp <= 0) throw new RangeError('Route cannot move');
      const da = Math.max(0, (vp * vp - v0 * v0) / (2 * a)), dd = Math.max(0, (vp * vp - v1 * v1) / (2 * d));
      const cruise = Math.max(0, length - da - dd);
      let local = 0;
      for (const [ds, startSpeed, acceleration, duration] of [[da, v0, a, (vp - v0) / a], [cruise, vp, 0, cruise / vp], [dd, vp, -d, (vp - v1) / d]]) {
        append({ state: 'move', primitive: i, local, ds, v0: startSpeed, a: acceleration }, duration); local += ds;
      }
      if (i + 1 < n && q.stop_after) {
        const next = this.primitives[i + 1].h0, dh = next - q.h1;
        if (Math.abs(dh) > EPS) append({ state: 'turn', s: q.s1, xz: q.p1, heading: q.h1, delta: dh }, 1.5 * Math.abs(dh) / c.yaw_rate_rad_s);
        if (q.hold_after > 0) append({ state: 'hold', s: q.s1, xz: q.p1, heading: next }, q.hold_after);
      } else if (i + 1 === n) hold(q, true, q.hold_after);
    }
    this.duration_s = t;
    this.timeEnds = this.timeline.map(q => q.t1);
  }

  private geometry(q: Primitive, local: number): [Vec, number] {
    local = Math.min(q.length_m, Math.max(0, local));
    if (local === 0) return [q.p0, q.h0];
    if (local === q.length_m) return [q.p1, q.h1];
    if (q.kind === 'line') return [[q.p0[0] + q.u[0] * local, q.p0[1] + q.u[1] * local], q.h0];
    const phi = q.sign! * local / q.radius_m!, center = q.center!;
    const dx = q.p0[0] - center[0], dz = q.p0[1] - center[1], co = Math.cos(phi), si = Math.sin(phi);
    return [[center[0] + dx * co - dz * si, center[1] + dx * si + dz * co], q.h0 - phi];
  }

  atDistance(distance_m: number): RouteGeometry {
    const s = Math.min(this.distance_m, Math.max(0, number(distance_m, 'distance_m')));
    const q = this.primitives[Math.min(this.primitives.length - 1, right(this.ends, s))];
    const geom: [Vec, number] = s === this.distance_m ? [q.p1, q.h1] : this.geometry(q, s - q.s0);
    const [xz, h] = geom;
    return { position: [xz[0], 0, xz[1]], distance_m: s, heading_rad: h, phase_cycles: s / this.settings.stride_m };
  }

  at(time_s: number): RouteSample {
    const t = Math.min(this.duration_s, Math.max(0, number(time_s, 'time_s')));
    if (t === this.duration_s) return { ...this.atDistance(this.distance_m), time_s: t, speed_mps: 0, acceleration_mps2: 0, state: 'end' };
    const event = this.timeline[right(this.timeEnds, t)], dt = t - event.t0;
    let xz: Vec, h: number, s: number, speed: number, acceleration: number;
    if (event.state === 'move') {
      const q = this.primitives[event.primitive];
      const local = Math.min(q.length_m, event.local + Math.min(event.ds, Math.max(0, event.v0 * dt + .5 * event.a * dt * dt)));
      [xz, h] = this.geometry(q, local); s = Math.min(q.s1, q.s0 + local);
      speed = Math.max(0, event.v0 + event.a * dt); acceleration = event.a;
    } else {
      xz = event.xz; s = event.s; h = event.heading;
      if (event.state === 'turn') { const u = dt / (event.t1 - event.t0); h += event.delta * (u * u * (3 - 2 * u)); }
      speed = 0; acceleration = 0;
    }
    return { position: [xz[0], 0, xz[1]], time_s: t, distance_m: s, heading_rad: h,
      speed_mps: speed, acceleration_mps2: acceleration, phase_cycles: s / this.settings.stride_m, state: event.state };
  }
}
