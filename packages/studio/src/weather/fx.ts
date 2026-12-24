export interface WindState {
  direction_deg: number;
  strength: number;
  gust: number;
  turbulence: number;
}

export interface WeatherState {
  rain_intensity: number;
  wetness: number;
  wetness_rate: number;
  wetness_keys?: { t: number; wetness: number }[];
}

export function resolveWind(input?: Partial<WindState>): WindState {
  return {
    direction_deg: input?.direction_deg ?? 40,
    strength: input?.strength ?? 0,
    gust: input?.gust ?? 0.25,
    turbulence: input?.turbulence ?? 0.2,
  };
}

export function resolveWeather(input: Partial<WeatherState> | undefined, time: number): WeatherState {
  const rain = input?.rain_intensity ?? 0;
  const base = input?.wetness ?? 0;
  const rate = input?.wetness_rate ?? 0.18;
  let wetness = Math.min(1, Math.max(0, base + rain * rate * Math.max(0, time)));
  if (input?.wetness_keys?.length) {
    const keys = [...input.wetness_keys].sort((a, b) => a.t - b.t);
    if (time <= keys[0].t) wetness = keys[0].wetness;
    else if (time >= keys[keys.length - 1].t) wetness = keys[keys.length - 1].wetness;
    else {
      for (let i = 0; i < keys.length - 1; i += 1) {
        if (time >= keys[i].t && time <= keys[i + 1].t) {
          const u = (time - keys[i].t) / Math.max(1e-6, keys[i + 1].t - keys[i].t);
          wetness = keys[i].wetness + (keys[i + 1].wetness - keys[i].wetness) * u;
        }
      }
    }
  }
  return { rain_intensity: rain, wetness, wetness_rate: rate, wetness_keys: input?.wetness_keys };
}

export function windForce(wind: WindState, time: number, velocity: [number, number, number]): [number, number, number] {
  const angle = (wind.direction_deg * Math.PI) / 180;
  const gust = wind.gust * (0.55 + 0.45 * Math.sin(time * 1.7) + 0.2 * Math.sin(time * 3.3 + 0.8));
  const strength = wind.strength * (0.65 + gust);
  return [
    Math.sin(angle) * strength - velocity[0] * 0.35,
    0.08 * wind.turbulence * Math.sin(time * 2.4) * strength - velocity[1] * 0.35,
    Math.cos(angle) * strength - velocity[2] * 0.35,
  ];
}

export function applyWindCards(positions: Float32Array, force: [number, number, number], time: number, turbulence: number): Float32Array {
  const out = positions.slice();
  for (let i = 0; i < out.length / 3; i += 1) {
    if (i % 4 < 2) continue;
    const ripple = Math.sin(out[i * 3] * 9 + out[i * 3 + 1] * 6 + time * 5.2) * turbulence;
    out[i * 3] += force[0] * 0.045 + ripple * 0.012;
    out[i * 3 + 1] += force[1] * 0.045 + Math.abs(ripple) * 0.004;
    out[i * 3 + 2] += force[2] * 0.045 + ripple * 0.008;
  }
  return out;
}

export function applyWindGarment(positions: Float32Array, force: [number, number, number], time: number, turbulence: number, damp: number): Float32Array {
  const out = positions.slice();
  let ymin = Infinity;
  let ymax = -Infinity;
  for (let i = 1; i < out.length; i += 3) {
    ymin = Math.min(ymin, out[i]);
    ymax = Math.max(ymax, out[i]);
  }
  const span = Math.max(1e-4, ymax - ymin);
  for (let i = 0; i < out.length / 3; i += 1) {
    const freedom = ((ymax - out[i * 3 + 1]) / span) ** 1.15;
    const ripple = Math.sin(out[i * 3] * 8 + time * 4.4) * turbulence;
    const w = freedom * damp;
    out[i * 3] += force[0] * 0.07 * w + ripple * 0.01 * w;
    out[i * 3 + 1] += Math.abs(ripple) * 0.004 * w;
    out[i * 3 + 2] += force[2] * 0.07 * w + ripple * 0.012 * w;
  }
  return out;
}

export function darkenHex(color: string, wetness: number, amount: number): string {
  const raw = color.replace('#', '');
  const full = raw.length === 3 ? raw.split('').map((c) => c + c).join('') : raw;
  const factor = 1 - wetness * amount;
  const rgb = [0, 2, 4].map((i) => Math.max(0, Math.min(255, Math.round(parseInt(full.slice(i, i + 2), 16) * factor))));
  return `#${rgb.map((v) => v.toString(16).padStart(2, '0')).join('')}`;
}

export function rainLines(rain: number, force: [number, number, number], time: number, count = 280): Float32Array {
  if (rain <= 0.01) return new Float32Array(0);
  const out = new Float32Array(count * 6);
  const fall = [force[0] * 1.8, -1, force[2] * 1.8];
  const len = Math.hypot(fall[0], fall[1], fall[2]) || 1;
  fall[0] /= len;
  fall[1] /= len;
  fall[2] /= len;
  for (let i = 0; i < count; i += 1) {
    const sx = ((i * 17) % 100) / 100 - 0.5;
    const sz = ((i * 29) % 100) / 100 - 0.5;
    const phase = (time * (2.4 + rain * 2.2) + (i % 20) * 0.12) % 2.6;
    const hx = sx * 3.2 + fall[0] * phase;
    const hy = 2.5 - phase;
    const hz = sz * 3.2 + fall[2] * phase;
    const streak = 0.08 + rain * 0.16;
    out[i * 6] = hx;
    out[i * 6 + 1] = hy;
    out[i * 6 + 2] = hz;
    out[i * 6 + 3] = hx - fall[0] * streak;
    out[i * 6 + 4] = hy - fall[1] * streak;
    out[i * 6 + 5] = hz - fall[2] * streak;
  }
  return out;
}


export const ROOT_VELOCITY_STEP = 1 / 120;
export const MAX_ROOT_SPEED = 3;

type RootVector = [number, number, number];

// Sample the authored motion, independent of RAF and prior render calls.
// This is relative wind, not cloth inertia or a replacement for planting.
export function sampleRootVelocity(rootAt: (time: number) => RootVector, time: number, current: RootVector): RootVector {
  if (!Number.isFinite(time) || time < 0) throw new Error('Wind sample time must be finite and nonnegative');
  const backward = time >= ROOT_VELOCITY_STEP;
  const other = rootAt(time + (backward ? -ROOT_VELOCITY_STEP : ROOT_VELOCITY_STEP));
  const velocity = current.map((v, i) => (backward ? v - other[i] : other[i] - v) / ROOT_VELOCITY_STEP) as RootVector;
  if (current.length !== 3 || other.length !== 3 || !velocity.every(Number.isFinite)) throw new Error('Invalid root velocity sample');
  const speed = Math.hypot(...velocity);
  if (!Number.isFinite(speed)) throw new Error('Nonfinite root speed');
  return speed > MAX_ROOT_SPEED ? velocity.map(v => v * (MAX_ROOT_SPEED / speed)) as RootVector : velocity;
}
