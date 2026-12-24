import { describe, expect, it } from 'vitest';
import { plantLocomotion, shiftXYZ } from '../src/motion/plant';

// Independent synthetic points, not GNM asset data. Two foot sets and a non-foot point.
const bind = new Float32Array([
   0.10, 0.02, 0.00,  0.12, 0.03, 0.04,  0.11, 0.11, 0.02,
  -0.10, 0.02, 0.00, -0.12, 0.03, 0.04, -0.11, 0.11, 0.02,
   0.20, 0.90, 0.00,
]);

function close(actual: ArrayLike<number>, expected: ArrayLike<number>) {
  expect(actual.length).toBe(expected.length);
  for (let i = 0; i < actual.length; i += 1) expect(actual[i]).toBeCloseTo(expected[i], 5);
}

describe('stance geometry on independent synthetic points', () => {
  const cases = [
    { support: 'walk', start: 0, first: 0, translation: -0.5 },
    { support: 'walk', start: 0.6, first: 3, translation: 0.5 },
    { support: 'run', start: 0, first: 0, translation: -0.5 },
    { support: 'run', start: 0.4, first: 3, translation: 0.5 },
  ];

  it.each(cases)('selects $support stance $first in bind space and contacts the posed sole', ({ support, start, first, translation }) => {
    const key = `synthetic-${support}-${first}`;
    // Cross the centerline, raise both feet past the original bind cutoff,
    // and bring a non-foot point lower than the actual stance sole.
    const posed = shiftXYZ(bind, [translation, 0.23, 0.6]);
    posed.set([0.1, 0.005, 10], 18);
    const original = posed.slice();
    const delta = plantLocomotion(posed, support, start, key, bind);
    close(delta, [0, 0.012 - 0.25, 0]);
    const planted = shiftXYZ(posed, delta);
    expect(planted[first * 3 + 1]).toBeCloseTo(0.012, 5);

    const moved = posed.slice();
    for (let v = first; v < first + 3; v += 1) {
      moved[v * 3] += 0.07;
      moved[v * 3 + 1] += 0.04;
      moved[v * 3 + 2] += 0.13;
    }
    const opposite = 3 - first;
    for (let v = opposite; v < opposite + 3; v += 1) {
      moved[v * 3] += 10;
      moved[v * 3 + 1] -= 2;
      moved[v * 3 + 2] += 5;
    }
    moved.set([-0.1, -3, -10], 18);
    const correction = plantLocomotion(moved, support, start + 0.1, key, bind);
    close(correction, [-0.07, 0.012 - 0.29, -0.13]);
    const now = shiftXYZ(moved, correction);
    close(now.slice(first * 3, (first + 2) * 3), planted.slice(first * 3, (first + 2) * 3));
    expect(posed).toEqual(original);
  });

  it('does not invent or reuse a stance contact when no candidate exists', () => {
    const key = 'synthetic-missing-stance';
    plantLocomotion(bind, 'walk', 0, key, bind);
    const noLeft = bind.slice(9);
    expect(plantLocomotion(noLeft, 'walk', 0.1, key, noLeft)).toEqual([0, 0, 0]);
    const moved = shiftXYZ(bind, [0.4, 0, 0.3]);
    close(plantLocomotion(moved, 'walk', 0.2, key, bind), [0, -0.008, 0]);
    const empty = new Float32Array();
    expect(plantLocomotion(empty, 'walk', 0.3, key, empty)).toEqual([0, 0, 0]);
    close(plantLocomotion(bind, 'walk', 0.4, key, bind), [0, -0.008, 0]);
  });

  it('retains the old call signature and requires corresponding supplied vertices', () => {
    close(plantLocomotion(bind, 'walk', 0, 'legacy'), [0, -0.008, 0]);
    expect(plantLocomotion(bind, 'stand', 0)).toEqual([0, 0, 0]);
    expect(() => plantLocomotion(bind, 'walk', 0, 'mismatch', bind.slice(0, 9))).toThrow(/vertices must match/);
  });
});

describe('stance anchor lifetime', () => {
  it.each([{ support: 'walk', period: 1.08 }, { support: 'run', period: 0.70 }])('reanchors after a same-side $support seek', ({ support, period }) => {
    const key = `synthetic-seek-${support}`;
    plantLocomotion(bind, support, 0, key, bind);
    const moving = shiftXYZ(bind, [0.2, 0, 0.3]);
    close(plantLocomotion(moving, support, 0.1, key, bind), [-0.2, -0.008, -0.3]);
    const seek = shiftXYZ(bind, [0.5, 0, 0.9]);
    close(plantLocomotion(seek, support, period + 0.1, key, bind), [0, -0.008, 0]);
    const next = shiftXYZ(seek, [0.1, 0, 0.2]);
    close(plantLocomotion(next, support, period + 0.2, key, bind), [-0.1, -0.008, -0.2]);
    close(plantLocomotion(moving, support, 0.1, key, bind), [0, -0.008, 0]);
  });

  it('discards the anchor after nonwalking support, without clearing another key', () => {
    const keyA = 'synthetic-reset-A';
    const keyB = 'synthetic-reset-B';
    plantLocomotion(bind, 'walk', 0, keyA, bind);
    plantLocomotion(bind, 'walk', 0, keyB, bind);
    const moved = shiftXYZ(bind, [0.4, 0, 0.3]);
    expect(plantLocomotion(moved, 'stand', 0.1, keyA, bind)).toEqual([0, 0, 0]);
    close(plantLocomotion(moved, 'walk', 0.2, keyA, bind), [0, -0.008, 0]);
    close(plantLocomotion(moved, 'walk', 0.2, keyB, bind), [-0.4, -0.008, -0.3]);
  });
});


describe('rolling ordinary-walk experiment', () => {
  it('uses each source reference and carries an adjacent support correction, not a seek', () => {
    const bind = new Float32Array([0.1, 0.02, 0, 0.1, 0.05, 0.2, -0.1, 0.02, 0, -0.1, 0.05, 0.2]);
    const key = 'rolling-walk-synthetic';
    plantLocomotion(bind, 'walk', 0.50, key, bind, true);
    const rolled = shiftXYZ(bind, [0, 0, 0.3]);
    rolled[1] = 0.06;
    rolled[4] = 0.012;
    close(plantLocomotion(rolled, 'walk', 0.53, key, bind, true), [0, 0, -0.3]);
    const handed = shiftXYZ(bind, [0, 0, 0.31]);
    close(plantLocomotion(handed, 'walk', 0.54, key, bind, true), [0, -0.008, -0.3]);
    close(plantLocomotion(shiftXYZ(bind, [0, 0, 0.9]), 'walk', 0.90, key, bind, true), [0, -0.008, 0]);
    close(plantLocomotion(handed, 'walk', 0.91, key, bind), [0, -0.008, 0]);
    plantLocomotion(bind, 'stand', 1, key);
  });
});
