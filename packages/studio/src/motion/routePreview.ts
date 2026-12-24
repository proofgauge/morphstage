/* Standalone road/footfall preview, no scene/actor/pose mutations. */
import { RouteTrajectory } from './routeTrajectoryPrototype';
import { FootfallPlanError, WorldFootfallPlan } from './worldFootfallsPrototype';

export const ROUTE_PREVIEW_SCHEMA = 'morphstage.route-preview.v1';
export const MAX_TEXT_BYTES = 16_384;
const MAX_POINTS = 16, MAX_DISTANCE_M = 30, MAX_HOLD_S = 60;
const LATERAL_M = .10, FOOT_MARGIN_M = .05;
const ROUTE = { accel_mps2: 1, decel_mps2: 1, yaw_rate_rad_s: 1.5,
  lateral_accel_mps2: 1.5, stride_m: .8 };
const DOC_KEYS = ['schema', 'mode', 'width_m', 'speed_mps', 'waypoints'] as const;
const POINT_KEYS = ['x', 'z', 'speed_mps', 'stop', 'hold_s', 'round_radius_m'] as const;

export interface PreviewWaypoint {
  x: number; z: number; speed_mps?: number; stop?: boolean;
  hold_s?: number; round_radius_m?: number;
}
export interface RoutePreviewDocument {
  schema: typeof ROUTE_PREVIEW_SCHEMA; mode: 'walk'; width_m: number;
  speed_mps: number; waypoints: PreviewWaypoint[];
}
export interface RoutePreview {
  document: RoutePreviewDocument; route: RouteTrajectory;
  plan: WorldFootfallPlan | null; status: 'planned' | 'no_plan'; reason: string | null;
}
export class RoutePreviewError extends Error {}

function object(value: unknown, allowed: readonly string[], label: string): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)
    || Object.getPrototypeOf(value) !== Object.prototype
    || Object.keys(value).some(key => !allowed.includes(key))) {
    throw new RoutePreviewError('Invalid/unknown ' + label + ' fields');
  }
  return value as Record<string, unknown>;
}
function numeric(value: unknown, lo: number, hi: number, label: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < lo || value > hi) {
    throw new RoutePreviewError(label + ' must be finite in [' + lo + ', ' + hi + ']');
  }
  return value;
}
function get(q: Record<string, unknown>, key: string, fallback: unknown): unknown {
  return Object.hasOwn(q, key) ? q[key] : fallback;
}

export function normalizeRoutePreview(raw: unknown): RoutePreviewDocument {
  const doc = object(raw, DOC_KEYS, 'route preview');
  if (DOC_KEYS.some(k => !Object.hasOwn(doc, k)) || doc.schema !== ROUTE_PREVIEW_SCHEMA)
    throw new RoutePreviewError('Expected complete morphstage.route-preview.v1');
  if (doc.mode !== 'walk')
    throw new RoutePreviewError('Only walk planning is supported; run flight and actual actor motion are not available');
  const width = numeric(doc.width_m, .1, 10, 'full width_m');
  const speed = numeric(doc.speed_mps, .2, 2, 'speed_mps');
  const source = doc.waypoints;
  if (!Array.isArray(source) || source.length < 2 || source.length > MAX_POINTS)
    throw new RoutePreviewError('Expected 2–16 waypoints');
  const points: PreviewWaypoint[] = [];
  let total = 0, holds = 0;
  for (let i = 0; i < source.length; i++) {
    const q = object(source[i], POINT_KEYS, 'waypoint');
    const x = numeric(q.x, -1000, 1000, 'x'), z = numeric(q.z, -1000, 1000, 'z');
    const cap = numeric(get(q, 'speed_mps', speed), .2, 2, 'outgoing speed_mps');
    const hold = numeric(get(q, 'hold_s', 0), 0, 30, 'hold_s');
    const radius = numeric(get(q, 'round_radius_m', 0), 0, 10, 'round_radius_m');
    const stop = get(q, 'stop', false);
    if (typeof stop !== 'boolean') throw new RoutePreviewError('stop must be a boolean');
    if (radius > 0 && (i === 0 || i === source.length - 1 || stop || hold > 0))
      throw new RoutePreviewError('Round radius requires an interior non-stop waypoint');
    if (points.length) {
      const d = Math.hypot(x - points[points.length - 1].x, z - points[points.length - 1].z);
      if (d < .02) throw new RoutePreviewError('Consecutive waypoints must be at least 0.02 m apart');
      total += d;
    }
    holds += hold;
    if (total > MAX_DISTANCE_M || holds > MAX_HOLD_S)
      throw new RoutePreviewError('Preview budget: at most 30 m authored path and 60 s total hold');
    points.push({ x, z, speed_mps: cap, stop, hold_s: hold, round_radius_m: radius });
  }
  return { schema: ROUTE_PREVIEW_SCHEMA, mode: 'walk', width_m: width, speed_mps: speed, waypoints: points };
}

export function parseRoutePreviewText(text: string): RoutePreviewDocument {
  if (typeof text !== 'string' || text.length > MAX_TEXT_BYTES
    || new TextEncoder().encode(text).length > MAX_TEXT_BYTES)
    throw new RoutePreviewError('Route JSON text exceeds 16,384 UTF-8 bytes');
  let raw: unknown;
  try { raw = JSON.parse(text) as unknown; }
  catch { throw new RoutePreviewError('Invalid route JSON'); }
  return normalizeRoutePreview(raw);
}

export function defaultRoutePreview(): RoutePreviewDocument {
  return { schema: ROUTE_PREVIEW_SCHEMA, mode: 'walk', width_m: .8, speed_mps: 1.2,
    waypoints: [{ x: 0, z: 0 }, { x: 0, z: 2, stop: true, hold_s: 1 }, { x: 2, z: 2 }] };
}

export function buildRoutePreview(raw: unknown): RoutePreview {
  const doc = normalizeRoutePreview(raw), half = doc.width_m / 2;
  const route = new RouteTrajectory(doc.waypoints, { ...ROUTE,
    corridor_m: Math.max(0, half - LATERAL_M - FOOT_MARGIN_M) });
  try {
    const plan = new WorldFootfallPlan(route, { foot_corridor_m: half,
      lateral_m: LATERAL_M, foot_margin_m: FOOT_MARGIN_M, mode: 'walk' });
    return { document: doc, route, plan, status: 'planned', reason: null };
  } catch (error) {
    if (!(error instanceof FootfallPlanError)) throw error;
    return { document: doc, route, plan: null, status: 'no_plan', reason: error.message };
  }
}
