import { describe, expect, it } from 'vitest';
import { resetPlayback, tickPlayback } from '../src/contract/playback';
import { DEFAULT_SCENE, sampleCamera, sampleMorphs } from '../src/contract/scene';

describe('wall-clock scene preview', () => {
  it.each([4, 8, 12, 24, 30, 60])(
    'advances at %i scene FPS on a faster 144 Hz display',
    (fps) => {
      let clock = resetPlayback(0, 4);
      const times = new Set<number>();
      for (let index = 0; index <= 144; index += 1) {
        const tick = tickPlayback(clock, (index * 1000) / 144, fps, 4);
        clock = tick.clock;
        times.add(tick.time);
        expect(tick.time * fps).toBeCloseTo(Math.round(tick.time * fps), 10);
      }
      expect(clock.elapsed).toBeCloseTo(1, 10);
      expect(times.has(1)).toBe(true);
      expect(times.size).toBe(fps + 1);
    },
  );

  it('advances the existing camera and morph timeline at the selected frame time', () => {
    // Ordinary 60 Hz browser callbacks are shorter than a 24 fps preview
    // frame. The former floor((previousSample + dt) * fps) loop stayed at 0.
    const scene = DEFAULT_SCENE;
    let tick = tickPlayback(resetPlayback(0, scene.animation.duration), 0, 24, 4);
    for (let index = 1; index <= 60; index += 1) {
      tick = tickPlayback(tick.clock, (index * 1000) / 60, 24, 4);
    }
    expect(tick.time).toBe(1);
    expect(sampleCamera(scene.camera.move, tick.time).orbit_deg).toBeCloseTo(108, 8);
    const morphs = scene.character.morphs;
    const keys = [
      { t: 0, morphs: { ...morphs, weight: 0.2 } },
      { t: 4, morphs: { ...morphs, weight: 0.8 } },
    ];
    expect(sampleMorphs(morphs, keys, tick.time).weight).toBeCloseTo(0.35, 8);
  });

  it('loops at the requested duration and preserves delayed-callback overshoot', () => {
    let tick = tickPlayback(resetPlayback(0.95, 1), 1000, 20, 1);
    expect(tick.time).toBeCloseTo(0.95, 10);
    tick = tickPlayback(tick.clock, 2300, 20, 1);
    expect(tick.clock.elapsed).toBeCloseTo(0.25, 10);
    expect(tick.time).toBeCloseTo(0.25, 10);
    tick = tickPlayback(tick.clock, 3050, 20, 1);
    expect(tick.time).toBe(0);
    expect(tick.clock.elapsed).toBeCloseTo(0, 10);
  });

  it('excludes paused time but preserves the subframe remainder on resume', () => {
    let tick = tickPlayback(resetPlayback(0, 4), 0, 24, 4);
    tick = tickPlayback(tick.clock, 20, 24, 4);
    expect(tick.time).toBe(0);
    const paused = resetPlayback(tick.clock.elapsed, 4);
    tick = tickPlayback(paused, 10000, 24, 4);
    expect(tick.clock.elapsed).toBeCloseTo(0.02, 10);
    expect(tick.time).toBe(0);
    tick = tickPlayback(tick.clock, 10025, 24, 4);
    expect(tick.time).toBeCloseTo(1 / 24, 10);
  });

  it('does not alter elapsed time when the preview FPS changes', () => {
    let tick = tickPlayback(resetPlayback(0, 4), 0, 24, 4);
    tick = tickPlayback(tick.clock, 75, 24, 4);
    const switched = resetPlayback(tick.clock.elapsed, 4);
    tick = tickPlayback(switched, 1000, 8, 4);
    expect(tick.clock.elapsed).toBeCloseTo(0.075, 10);
    expect(tick.time).toBe(0);
    tick = tickPlayback(tick.clock, 1050, 8, 4);
    expect(tick.time).toBe(0.125);
  });

  it('seeks and restarts from the explicitly selected position, including scene replacement', () => {
    const seek = resetPlayback(2.35, 4);
    expect(seek.elapsed).toBe(2.35);
    expect(seek.lastMs).toBeNull();
    const resumed = tickPlayback(seek, 5000, 20, 4);
    expect(resumed.time).toBeCloseTo(2.35, 10);
    expect(tickPlayback(resumed.clock, 5100, 20, 4).time).toBeCloseTo(2.45, 10);
    // Preset / import / Reset all use the same explicit seek-to-zero path.
    expect(tickPlayback(resetPlayback(0, 8), 100000, 12, 8).time).toBe(0);
    const shortened = resetPlayback(resumed.clock.elapsed, 1);
    expect(shortened.elapsed).toBe(1);
    expect(tickPlayback(shortened, 200000, 24, 1).time).toBe(0);
  });

  it('remains finite on invalid UI values or a non-monotonic callback', () => {
    expect(resetPlayback(-1, 4).elapsed).toBe(0);
    expect(resetPlayback(Number.NaN, 4).elapsed).toBe(0);
    expect(resetPlayback(2, 0).elapsed).toBe(0);
    expect(tickPlayback(resetPlayback(0, 0), 100, 0, 0).time).toBe(0);
    let tick = tickPlayback(resetPlayback(0, 4), 100, 24, 4);
    tick = tickPlayback(tick.clock, 50, 24, 4);
    expect(tick.clock.elapsed).toBe(0);
    tick = tickPlayback(tick.clock, 150, Number.NaN, 4);
    expect(tick.clock.elapsed).toBeCloseTo(0.05, 10);
    expect(tick.time).toBe(0);
  });
});
