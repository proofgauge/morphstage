import { expect, it } from 'vitest';
import { evaluateAnimation, evaluateClip } from '../src/motion/engine';

const transfer = ['left_arm', 'right_arm', 'left_elbow', 'right_elbow', 'head'];

for (const time of [0, 0.25, 0.9, 1.7, 3.31, 8]) {
  it(`preserves the same five-joint seated prayer composition at ${time}s`, () => {
    const seated = evaluateClip('sit', time);
    const standing = evaluateClip('pray_gassho', time);
    const prayer = evaluateClip('pray_gassho_sit', time);
    const wanted = { ...seated.joints, ...Object.fromEntries(transfer.map(k => [k, standing.joints[k]])) };
    expect(prayer.joints).toEqual(wanted);
    expect(prayer.joints.neck).toEqual(seated.joints.neck);
    expect(prayer.root).toEqual(seated.root);
    expect(prayer.orient).toEqual(seated.orient);
    expect(prayer.support).toBe('sit');
    expect(prayer.expression).toEqual({ ...seated.expression, blink: 0.45 });
  });
}

it('retains the seated neck posture, explicit override, and sequence', () => {
  const posture = { thoracic_stoop: 0.35, lumbar_bend: 0.15 };
  const pose = evaluateAnimation('pray_gassho_sit', 0.7, undefined, posture);
  const seated = evaluateAnimation('sit', 0.7, undefined, posture);
  expect(pose.joints.neck).toEqual(seated.joints.neck);
  const explicit = evaluateAnimation('pray_gassho_sit', 0.7, undefined, posture, undefined,
    { neck: { flex: 9, yaw: -4 } });
  expect(explicit.joints.neck.flex).toBe(9);
  expect(explicit.joints.neck.yaw).toBe(-4);
  const seq = [{ clip: 'pray_gassho_sit', duration: 1 }, { clip: 'sit', duration: 1 }];
  for (const time of [0, 0.83, 1.1, 1.99]) {
    expect(evaluateAnimation('sit', time, seq).support).toBe('sit');
  }
});
