/** Wall-clock playback state. Never feed quantized display time back into this clock. */
export interface PlaybackClock {
  elapsed: number;
  lastMs: number | null;
}

function durationLimit(duration: number): number {
  return Number.isFinite(duration) && duration > 0 ? duration : 0;
}

/** Seek, pause, or reconfigure without counting the gap to the next animation frame. */
export function resetPlayback(position: number, duration: number): PlaybackClock {
  const elapsed = Number.isFinite(position)
    ? Math.min(durationLimit(duration), Math.max(0, position))
    : 0;
  return { elapsed, lastMs: null };
}

export function tickPlayback(
  clock: PlaybackClock,
  nowMs: number,
  fps: number,
  duration: number,
): { clock: PlaybackClock; time: number } {
  const limit = durationLimit(duration);
  const start = resetPlayback(clock.elapsed, limit).elapsed;
  // rAF timestamps are monotonic; tolerate an invalid/backwards timestamp
  // without advancing twice when the next valid callback arrives.
  const lastMs = clock.lastMs === null || !Number.isFinite(clock.lastMs) ? null : clock.lastMs;
  const nextMs = Number.isFinite(nowMs)
    ? lastMs === null ? nowMs : Math.max(lastMs, nowMs)
    : lastMs;
  const delta = lastMs === null || nextMs === null ? 0 : (nextMs - lastMs) / 1000;
  if (limit === 0) return { clock: { elapsed: 0, lastMs: nextMs }, time: 0 };

  // The loop interval is [0, duration). Keep overshoot and fractional-frame
  // remainder even when the display refresh rate exceeds the chosen FPS.
  const elapsed = (start + delta) % limit;
  const rate = Number.isFinite(fps) && fps >= 1 ? fps : 1;
  const frameTime = Math.floor(elapsed * rate + 1e-9) / rate;
  const time = frameTime < limit ? frameTime : 0;
  return { clock: { elapsed, lastMs: nextMs }, time };
}
