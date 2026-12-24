import { describe, expect, it } from 'vitest';
import { ClothStrip, CLOTH_PROTOTYPE as spec, type StripFrame } from '../src/wardrobe/clothInertiaPrototype';

function trace(pulseTicks: number, contact: boolean) {
  const cloth = new ClothStrip(pulseTicks, contact);
  const frames: StripFrame[] = [];
  const hem: number[] = [];
  for (let tick = 0; tick <= spec.end_tick; tick++) {
    const frame = cloth.at(tick);
    frames.push(frame);
    hem.push(cloth.hem.reduce((sum, idx) => sum + frame.positions[idx * 3 + 2], 0) / cloth.hem.length);
  }
  return { cloth, frames, hem };
}

function bytes(positions: Float64Array): Uint8Array {
  return new Uint8Array(positions.buffer, positions.byteOffset, positions.byteLength).slice();
}

describe('independent cloth strip experiment', () => {
  it.each(spec.pulse_ticks)('measures causal hem response for a %s-tick contact pulse', pulseTicks => {
    const { cloth, frames, hem } = trace(pulseTicks, true);
    const free = trace(pulseTicks, false).hem;
    const response = hem.map((value, i) => value - free[i]);
    const eventTicks = frames.filter(frame => frame.contactCorrections > 0).map(frame => frame.tick);
    expect(eventTicks.length).toBeGreaterThan(0);
    const firstContact = eventTicks[0];
    const peak = Math.max(...response), peakTick = response.indexOf(peak);
    const pusherPeak = spec.pulse_start_tick + pulseTicks / 2;
    const gap = Math.min(...frames.map(frame => frame.minimumTriangleGapM ?? Infinity));
    const stretch = Math.max(...frames.map(frame => frame.maximumStretchRatio));
    const area = Math.min(...frames.map(frame => frame.minimumTriangleAreaM2));
    const before = firstContact ? Math.max(...response.slice(0, firstContact).map(Math.abs)) : 0;
    let pinError = 0;
    for (const frame of frames) {
      for (const pin of cloth.pins) {
        for (let d = 0; d < 3; d++) pinError = Math.max(pinError, Math.abs(frame.positions[pin * 3 + d] - cloth.rest[pin][d]));
      }
    }
    const report = {
      pulse_ticks: pulseTicks, step_hz: spec.step_hz,
      first_contact_tick: firstContact, pusher_peak_tick: pusherPeak,
      hem_peak_tick: peakTick, hem_peak_lag_ticks: peakTick - pusherPeak,
      hem_peak_response_m: peak, precontact_difference_m: before,
      minimum_sampled_triangle_gap_m: gap, maximum_stretch_ratio: stretch,
      minimum_triangle_area_m2: area, maximum_pin_error_m: pinError,
      final_response_m: response[response.length - 1],
    };
    console.log('MORPHSTAGE_CLOTH_PROTOTYPE_TS ' + JSON.stringify(report));
    const gate = spec.gate;
    expect(Math.max(...free.map(Math.abs))).toBeLessThanOrEqual(1e-10);
    expect(firstContact).toBeGreaterThan(0);
    expect(firstContact).toBeLessThanOrEqual(pusherPeak);
    expect(before).toBeLessThanOrEqual(gate.precontact_hem_difference_m);
    expect(peak).toBeGreaterThanOrEqual(gate.minimum_hem_response_m);
    expect(peakTick - pusherPeak).toBeGreaterThanOrEqual(gate.minimum_peak_lag_ticks);
    expect(peakTick - pusherPeak).toBeLessThanOrEqual(gate.maximum_peak_lag_ticks);
    expect(gap).toBeGreaterThanOrEqual(gate.minimum_triangle_gap_m);
    expect(stretch).toBeLessThanOrEqual(gate.maximum_stretch_ratio);
    expect(area).toBeGreaterThan(1e-8);
    expect(pinError).toBe(0);
    expect(Math.abs(report.final_response_m)).toBeLessThanOrEqual(peak * gate.maximum_final_response_fraction);
    expect(frames.every(frame => frame.positions.every(Number.isFinite))).toBe(true);
  });

  it('uses an identical canonical tick at multiple output rates and after seek/repeat', () => {
    const target = 100;
    const expected = bytes(new ClothStrip().at(target).positions);
    for (const fps of [24, 30, 60]) {
      const cloth = new ClothStrip();
      let frame = cloth.at(0);
      for (let tick = 0; tick <= target; tick += spec.step_hz / fps) frame = cloth.at(tick);
      expect(frame.tick).toBe(target);
      expect(bytes(frame.positions)).toEqual(expected);
    }
    const cloth = new ClothStrip();
    cloth.at(35);
    expect(bytes(cloth.at(target).positions)).toEqual(expected);
    cloth.at(140);
    const replay = cloth.at(target);
    expect(bytes(replay.positions)).toEqual(expected);
    replay.positions.fill(-123);
    expect(bytes(cloth.at(target).positions)).toEqual(expected);
    for (const invalid of [-1, 1.5, spec.end_tick + 1]) expect(() => cloth.at(invalid)).toThrow(RangeError);
  });
});
