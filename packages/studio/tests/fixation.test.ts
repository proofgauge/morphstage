import { expect, it } from 'vitest';
import { eulerMatrix } from '../src/gnm/lbs';
import { fixation } from '../src/motion/fixation';
import { evaluateAnimation } from '../src/motion/engine';
import { applyLife } from '../src/motion/life';

const left = [.032, 0, 0], right = [-.032, 0, 0];
const identity = eulerMatrix(0, 0, 0);

it('converges on close targets and preserves explicitly zero pitch', () => {
  const near = fixation([0, 0, .32], identity, left, right);
  const far = fixation([0, 0, 2], identity, left, right);
  expect(near.left_eye.yaw).toBeLessThan(far.left_eye.yaw);
  expect(far.left_eye.yaw).toBeLessThan(0);
  expect(near.right_eye.yaw).toBeCloseTo(-near.left_eye.yaw, 8);
  const pose = evaluateAnimation('talk', .6, undefined, undefined, undefined, near);
  applyLife(pose, .6, undefined, undefined, near);
  expect(pose.joints.left_eye.flex).toBe(0);
  expect(pose.joints.right_eye.flex).toBe(0);
});

it('reprojects calibrated pupil rays under a moving parent', () => {
  const head = eulerMatrix(.08, -.17, -.14);
  const rotate = (m: Float32Array, v: number[]) =>
    [0, 3, 6].map(i => m[i] * v[0] + m[i+1] * v[1] + m[i+2] * v[2]);
  const axes = { left_eye: [.002, -.009, 1], right_eye: [-.001, -.006, 1] };
  const marks = { left_eye: left, right_eye: right };
  for (const z of [.27, .7, 3]) {
    const target = [.04, -.07, z];
    const stereo = fixation(rotate(head, target), head, rotate(head, left), rotate(head, right), axes);
    for (const name of ['left_eye', 'right_eye'] as const) {
      const j = stereo[name];
      const ray = rotate(eulerMatrix(j.flex * Math.PI/180, j.yaw * Math.PI/180, 0), axes[name]);
      const delta = target.map((v, i) => v - marks[name][i]);
      for (let k = 0; k < 3; k++) {
        expect(ray[k] / Math.hypot(...ray)).toBeCloseTo(delta[k] / Math.hypot(...delta), 5);
      }
    }
  }
});

it('rejects invalid or unreachable targets and bad parent frames', () => {
  for (const target of [[0, 0, -1], [NaN, 0, .5], [1, 0, .1], [0, .7, .4]]) {
    expect(() => fixation(target, identity, left, right)).toThrow();
  }
  expect(() => fixation([0, 0, 1], identity, right, left)).toThrow();
  expect(() => fixation([0, 0, 1], identity, left, left)).toThrow();
  expect(() => fixation([0, 0, 1], [1,0,0, 0,1,0, 0,0,-1], left, right)).toThrow();
});
