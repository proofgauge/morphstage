import { describe, expect, it } from 'vitest';
import { evaluateAnimation, evaluateClip, locomotionTravel } from '../src/motion/engine';

const period = 1.08;

describe('ordinary walk recovery experiment', () => {
  it.each([
    [0.48, -8, 12, -8, 26, 10, 8],
    [0.62, -5, 36, -16, 40, 18, 16],
    [0.76, 18, 58, 8, 68, -8, 3.7668038409],
  ])('preserves ankle/toe and special gait at phase %f', (phase, hip, knee, oldHip, oldKnee, foot, toe) => {
    const time = period * phase;
    const pose = evaluateClip('walk', time);
    const cane = evaluateClip('walk_cane', time);
    expect(pose.joints.left_leg.flex).toBeCloseTo(hip);
    expect(pose.joints.left_knee.flex).toBeCloseTo(knee);
    expect(cane.joints.left_leg.flex).toBeCloseTo(oldHip);
    expect(cane.joints.left_knee.flex).toBeCloseTo(oldKnee);
    expect(pose.joints.left_foot.flex).toBeCloseTo(foot);
    expect(pose.joints.left_foot).toEqual(cane.joints.left_foot);
    expect(pose.joints.left_toe_base.flex).toBeCloseTo(toe, 4);
    expect(pose.joints.left_toe_base).toEqual(cane.joints.left_toe_base);
    const explicitLimp = evaluateClip('walk', time, { limp_side: 'left', limp_bias: 0 });
    expect(explicitLimp.joints.left_leg.flex).toBeCloseTo(oldHip);
    expect(explicitLimp.joints.left_knee.flex).toBeCloseTo(oldKnee);
    const limp = evaluateClip('limp', time, { limp_side: 'left', limp_bias: 0.5 });
    expect(limp.joints.left_leg.flex).toBeCloseTo(oldHip * (1 - 0.58 * 0.5));
    expect(limp.joints.left_knee.flex).toBeCloseTo(oldKnee * (1 - 0.42 * 0.5));
  });

  it('smooths the root switch and leaves authored sequences on their previous base', () => {
    for (const boundary of [0, 0.5, 1]) {
      const a = evaluateClip('walk', period * (boundary - 1e-5));
      const b = evaluateClip('walk', period * (boundary + 1e-5));
      expect(Math.abs(a.root[0] - b.root[0])).toBeLessThan(1e-4);
      expect(Math.abs(a.joints.hips.roll - b.joints.hips.roll)).toBeLessThan(0.01);
    }
    const sequence = evaluateAnimation('walk', period * 0.62, [{ clip: 'walk', duration: 2 }]);
    expect(sequence.continuousContact).toBeUndefined();
    expect(sequence.joints.left_leg.flex).toBeCloseTo(-16);
    expect(sequence.joints.left_knee.flex).toBeCloseTo(40);
  });

  it('keeps the shared stride, half-cycle symmetry, and run', () => {
    for (let i = 0; i <= 120; i += 1) {
      const time = period * i / 60;
      const left = evaluateClip('walk', time);
      const right = evaluateClip('walk', time + period / 2);
      const alias = evaluateClip('walk_cycle', time);
      expect(left).toEqual(alias);
      expect(left.support).toBe('walk');
      expect(left.continuousContact).toBe(true);
      expect(left.root[2]).toBeCloseTo(locomotionTravel('walk', time)[1]);
      for (const part of ['leg', 'knee', 'foot', 'toe_base']) {
        expect(left.joints[`left_${part}`].flex).toBeCloseTo(right.joints[`right_${part}`].flex);
      }
    }
    const run = evaluateClip('run', 0.7 * 0.74);
    expect(run.joints.left_knee.flex).toBeCloseTo(88);
    expect(run.joints.left_foot.flex).toBeCloseTo(-6);
  });
});
