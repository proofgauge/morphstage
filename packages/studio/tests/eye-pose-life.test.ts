import { expect, it } from 'vitest';
import { evaluateAnimation, type JointOverrides } from '../src/motion/engine';
import { applyLife } from '../src/motion/life';

const eyes = ['left_eye', 'right_eye'] as const;
const axes = ['flex', 'yaw', 'roll'] as const;

for (const time of [0, 0.6, 3.31, 12]) {
  it(`retains explicit eye axes (including zero) at ${time}s`, () => {
    const auto = applyLife(evaluateAnimation('walk', time), time, undefined, 0.42);
    expect(auto.joints.left_eye.yaw).toBe(6 * (Math.sin(time * 0.37) * 0.55 + Math.sin(time * 1.13) * 0.25));
    expect(auto.joints.left_eye.flex).toBe(4 * (Math.sin(time * 0.29 + 1.2) * 0.2));
    for (const overrides of [
      { left_eye: { yaw: 0, roll: 1 }, right_eye: { flex: 3 } },
      { left_eye: { flex: -4 }, right_eye: { yaw: 5, roll: 2 } },
    ] as JointOverrides[]) {
      const snapshot = structuredClone(overrides);
      const pose = evaluateAnimation('walk', time, undefined, undefined, undefined, overrides);
      const manual = applyLife(pose, time, undefined, 0.42, overrides);
      for (const eye of eyes) for (const axis of axes) {
        expect(manual.joints[eye][axis]).toBe(overrides[eye]?.[axis] ?? auto.joints[eye][axis]);
      }
      expect(overrides).toEqual(snapshot);
      expect(manual.root).toEqual(auto.root);
      expect(manual.orient).toEqual(auto.orient);
      expect(manual.expression).toEqual(auto.expression);
      expect(manual.support).toBe(auto.support);
      const nonEye = (joints: typeof auto.joints) => Object.fromEntries(
        Object.entries(joints).filter(([k]) => k !== 'left_eye' && k !== 'right_eye'),
      );
      expect(nonEye(manual.joints)).toEqual(nonEye(auto.joints));
    }
  });
}

it('keeps automatic, roll-only, disabled, and sleeping gaze semantics', () => {
  const t = 0.8;
  const auto = applyLife(evaluateAnimation('idle', t), t, undefined);
  for (const overrides of [{}, { left_eye: {} }, { left_eye: { roll: 2 } }, { neck: { yaw: 4 } }] as JointOverrides[]) {
    const pose = applyLife(evaluateAnimation('idle', t, undefined, undefined, undefined, overrides), t, undefined, undefined, overrides);
    for (const eye of eyes) {
      expect(pose.joints[eye].yaw).toBe(auto.joints[eye].yaw);
      expect(pose.joints[eye].flex).toBe(auto.joints[eye].flex);
    }
  }
  const overrides = { left_eye: { yaw: 5 } };
  const off = applyLife(evaluateAnimation('idle', t, undefined, undefined, undefined, overrides),
    t, { saccade: false }, undefined, overrides);
  expect(off.joints.left_eye.yaw).toBe(5);
  expect(off.joints.left_eye.flex).toBe(0);
  expect(off.joints.right_eye?.yaw ?? 0).toBe(0);
  const sleep = applyLife(evaluateAnimation('sleep_supine', t, undefined, undefined, undefined, overrides),
    t, undefined, undefined, overrides);
  expect(sleep.support).toBe('lie');
  expect(sleep.joints.left_eye.yaw).toBe(5);
  expect(sleep.joints.left_eye.flex).toBe(0);
  expect(sleep.expression.blink).toBe(1);
});

it('does not disturb sequence pose blending or a non-eye joint override', () => {
  const seq = [{ clip: 'walk', duration: 2 }, { clip: 'idle', duration: 1, blend: 0.35 }];
  const t = 1.91;
  const base = applyLife(evaluateAnimation('walk', t, seq), t, undefined);
  const explicit = { left_eye: { yaw: 5, flex: 3 }, right_eye: { yaw: 5, flex: 3 } };
  const pose = applyLife(evaluateAnimation('walk', t, seq, undefined, undefined, explicit), t, undefined, undefined, explicit);
  expect(pose.root).toEqual(base.root);
  expect(pose.expression).toEqual(base.expression);
  expect(pose.joints.head).toEqual(base.joints.head);
  for (const eye of eyes) {
    expect(pose.joints[eye].yaw).toBe(5);
    expect(pose.joints[eye].flex).toBe(3);
  }
});
