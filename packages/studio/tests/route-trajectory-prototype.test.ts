import { describe, expect, it } from 'vitest';
import fixture from '../../../tests/fixtures/route_trajectory_v1.json';
import { RouteTrajectory, type RouteSettings, type RouteWaypoint } from '../src/motion/routeTrajectoryPrototype';

type Expected = {
  distance_m: number; duration_s?: number; turn_angle_rad?: number;
  radius_m?: number; deviation_m?: number; arc_speed_cap_mps?: number;
  hold_distance_m?: number; hold_s?: number; crossing_s?: number[]; final_heading_rad?: number;
  samples?: { time_s: number; distance_m: number; speed_mps: number }[];
};
type Case = { id: string; waypoints: RouteWaypoint[]; settings?: Partial<RouteSettings>; expected: Expected };
const cases = fixture.cases as Case[];
const byName = (id: string) => cases.find(c => c.id === id)!;
const route = (id: string) => {
  const c = byName(id); return new RouteTrajectory(c.waypoints, { ...fixture.settings, ...c.settings });
};
const TOL = 1e-8;
function close(actual: number, expected: number, tol = TOL): void {
  expect(Math.abs(actual - expected)).toBeLessThanOrEqual(tol);
}
function corridorDistance(position: number[], points: RouteWaypoint[]): number {
  const [x, , z] = position;
  let best = Infinity;
  for (let i = 0; i < points.length - 1; i++) {
    const a = points[i], b = points[i + 1], dx = b.x - a.x, dz = b.z - a.z, norm = dx * dx + dz * dz;
    if (norm === 0) continue;
    const u = Math.min(1, Math.max(0, ((x - a.x) * dx + (z - a.z) * dz) / norm));
    best = Math.min(best, Math.hypot(x - (a.x + u * dx), z - (a.z + u * dz)));
  }
  return best;
}

describe('independent ordered route trajectory prototype', () => {
  it('matches an analytic speed/distance law on the straight road', () => {
    expect(fixture.version).toBe(1);
    const r = route('straight_analytic'), e = byName('straight_analytic').expected;
    close(r.distance_m, e.distance_m); close(r.duration_s, e.duration_s!);
    for (const item of e.samples!) {
      const out = r.at(item.time_s);
      close(out.distance_m, item.distance_m); close(out.speed_mps, item.speed_mps);
      close(out.position[2], item.distance_m); expect(out.position.slice(0, 2)).toEqual([0, 0]); close(out.heading_rad, 0);
    }
    expect(r.at(-1)).toEqual(r.at(0)); expect(r.at(100)).toEqual(r.at(r.duration_s));
  });

  it.each(['sharp', 'uturn', 'heading_unwrap'])('stops and turns at %s without cutting off-road', name => {
    const r = route(name);
    expect(r.primitives.every(q => q.kind === 'line')).toBe(true);
    const turns = r.timeline.filter(q => q.state === 'turn');
    expect(turns.length).toBeGreaterThan(0);
    expect(r.corners.every(q => q.mode === 'stop_turn')).toBe(true);
    for (const event of turns) {
      if (event.state !== 'turn') throw Error('Unexpected event');
      const start = r.at(event.t0), mid = r.at((event.t0 + event.t1) / 2), end = r.at(event.t1);
      expect(start.position).toEqual(mid.position); expect(mid.position).toEqual(end.position);
      expect([start.speed_mps, mid.speed_mps, end.speed_mps]).toEqual([0, 0, 0]);
      close(start.phase_cycles, mid.phase_cycles); close(mid.phase_cycles, end.phase_cycles);
      close(mid.heading_rad, event.heading + event.delta / 2); close(end.heading_rad, event.heading + event.delta);
      close(event.t1 - event.t0, 1.5 * Math.abs(event.delta) / r.settings.yaw_rate_rad_s);
    }
    if (name === 'heading_unwrap') close(r.at(r.duration_s).heading_rad, byName(name).expected.final_heading_rad!);
    else {
      const turn = turns[0];
      if (turn.state !== 'turn') throw Error('Unexpected event');
      close(turn.delta, byName(name).expected.turn_angle_rad!);
    }
  });

  it('uses a bounded inside fillet only with explicit corridor and speed caps', () => {
    const r = route('rounded'), expected = byName('rounded').expected, arc = r.primitives[1];
    expect(r.primitives.length).toBe(3); expect(r.timeline.some(e => e.state === 'turn')).toBe(false);
    expect(arc.kind).toBe('arc');
    close(arc.radius_m!, expected.radius_m!); close(r.corners[0].deviation_m, expected.deviation_m!);
    close(r.distance_m, expected.distance_m); close(arc.cap, expected.arc_speed_cap_mps!);
    close(r.primitives[0].h1, arc.h0); close(arc.h1, r.primitives[2].h0);
    expect(r.boundary_speeds[1]).toBeGreaterThan(0); expect(r.boundary_speeds[2]).toBeGreaterThan(0);
    for (let i = 0; i <= 100; i++) {
      const out = r.atDistance(arc.s0 + arc.length_m * i / 100);
      expect(corridorDistance(out.position, byName('rounded').waypoints)).toBeLessThanOrEqual(r.settings.corridor_m + TOL);
    }
    for (const event of r.timeline) {
      if (event.state === 'move' && event.primitive === 1) {
        const speed = r.at((event.t0 + event.t1) / 2).speed_mps;
        expect(speed / arc.radius_m!).toBeLessThanOrEqual(r.settings.yaw_rate_rad_s + TOL);
        expect(speed ** 2 / arc.radius_m!).toBeLessThanOrEqual(r.settings.lateral_accel_mps2 + TOL);
      }
    }
    const adjacent = route('adjacent_rounds');
    expect(adjacent.primitives.map(q => q.kind)).toEqual(['line', 'arc', 'line', 'arc', 'line']);
    close(adjacent.primitives[2].length_m, .025);
    for (const corner of adjacent.corners) close(corner.radius_m, byName('adjacent_rounds').expected.radius_m!);
  });

  it.each(['walk_run_stop', 'duplicate_hold'])('continues speed changes and stops on %s', name => {
    const r = route(name), expected = byName(name).expected;
    const target = r.timeline.find(e => e.state === 'hold' && Math.abs(e.s - expected.hold_distance_m!) < TOL)!;
    close(target.t1 - target.t0, expected.hold_s!);
    for (const t of [target.t0, (target.t0 + target.t1) / 2, target.t1]) {
      const out = r.at(t);
      close(out.distance_m, expected.hold_distance_m!); expect(out.speed_mps).toBe(0);
      close(out.phase_cycles, expected.hold_distance_m! / r.settings.stride_m);
    }
    if (name === 'walk_run_stop') {
      close(r.boundary_speeds[1], 1.2);
      expect(Math.max(...Array.from({ length: 501 }, (_, i) => r.at(r.duration_s * i / 500).speed_mps))).toBeGreaterThan(2.5);
    } else expect(r.points.length).toBe(3);
  });

  it('distinguishes repeated crossing locations by ordered arc length', () => {
    const r = route('crossing'), [a, b] = byName('crossing').expected.crossing_s!.map(s => r.atDistance(s));
    for (const sample of [a, b]) { close(sample.position[0], 1); close(sample.position[2], 1); }
    expect(b.distance_m).toBeGreaterThan(a.distance_m); expect(b.phase_cycles).toBeGreaterThan(a.phase_cycles);
    expect(Math.abs(b.heading_rad - a.heading_rad)).toBeGreaterThan(1);
  });

  it('keeps bounded continuous motion and byte-identical query order', () => {
    const report = [];
    for (const item of cases) {
      const r = route(item.id);
      close(r.distance_m, item.expected.distance_m);
      let previous: ReturnType<RouteTrajectory['at']> | undefined;
      for (let i = 0; i <= 500; i++) {
        const sample = r.at(r.duration_s * i / 500);
        expect(Object.values(sample).filter(v => typeof v === 'number').every(Number.isFinite)).toBe(true);
        expect(sample.position.every(Number.isFinite)).toBe(true);
        expect(sample.position[1]).toBe(0); expect(sample.speed_mps).toBeGreaterThanOrEqual(0);
        expect(corridorDistance(sample.position, item.waypoints)).toBeLessThanOrEqual(r.settings.corridor_m + TOL);
        close(sample.phase_cycles, sample.distance_m / r.settings.stride_m);
        if (previous) {
          const dt = sample.time_s - previous.time_s, ds = sample.distance_m - previous.distance_m, dv = sample.speed_mps - previous.speed_mps;
          expect(ds).toBeGreaterThanOrEqual(-TOL);
          expect(Math.hypot(...sample.position.map((v, j) => v - previous!.position[j]))).toBeLessThanOrEqual(ds + TOL);
          expect(dv).toBeLessThanOrEqual(r.settings.accel_mps2 * dt + TOL);
          expect(dv).toBeGreaterThanOrEqual(-r.settings.decel_mps2 * dt - TOL);
          expect(Math.abs(sample.heading_rad - previous.heading_rad)).toBeLessThanOrEqual(r.settings.yaw_rate_rad_s * dt + TOL);
        }
        previous = sample;
      }
      for (const event of r.timeline.slice(0, -1)) {
        const before = r.at(event.t1 - 1e-7), after = r.at(event.t1 + 1e-7);
        expect(Math.abs(before.speed_mps - after.speed_mps)).toBeLessThan(1e-5);
        expect(Math.abs(before.heading_rad - after.heading_rad)).toBeLessThan(1e-5);
      }
      const expected = JSON.stringify(r.at(1));
      for (const fps of [24, 30, 60]) {
        const other = route(item.id);
        let sample = other.at(0);
        for (let frame = 0; frame <= fps; frame++) sample = other.at(frame / fps);
        expect(JSON.stringify(sample)).toBe(expected);
      }
      r.at(r.duration_s); r.at(.1);
      expect(JSON.stringify(r.at(1))).toBe(expected); expect(JSON.stringify(r.at(1))).toBe(expected);
      report.push({ id: item.id, distance_m: r.distance_m, duration_s: r.duration_s,
        corners: r.corners, samples: [0, .1, .25, .5, .75, .9, 1].map(u => r.at(r.duration_s * u)) });
    }
    console.log('MORPHSTAGE_ROUTE_PROTOTYPE_TS ' + JSON.stringify(report));
  });

  it('rejects invalid route inputs and times', () => {
    const valid = [{ x: 0, z: 0 }, { x: 0, z: 1 }];
    for (const points of [[valid[0]], [valid[0], valid[0]], [{ x: Infinity, z: 0 }, valid[1]],
      [{ x: 0, z: 0, speed_mps: 0 }, valid[1]], [{ x: 0, z: 0, stop: 'yes' }, valid[1]],
      [{ x: 0, z: 0, hold_s: -1 }, valid[1]]]) {
      expect(() => new RouteTrajectory(points as RouteWaypoint[])).toThrow();
    }
    for (const settings of [{ accel_mps2: 0 }, { stride_m: -1 }, { corridor_m: -1 }, { yaw_rate_rad_s: NaN }]) {
      expect(() => new RouteTrajectory(valid, settings)).toThrow();
    }
    expect(() => route('sharp').at(NaN)).toThrow();
    expect(() => route('sharp').atDistance(Infinity)).toThrow();
  });
});
