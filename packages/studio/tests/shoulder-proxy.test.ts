import { describe, expect, it } from 'vitest';
import { elevationRise, shoulderDrive, type Vec3 } from '../src/motion/shoulderProxy';
import { applyAnatomy, applyRom, evaluateClip, type ShoulderRigContext } from '../src/motion/engine';

const bind = new Float32Array([.25, 1.3, 0, .55, 1, 0, -.25, 1.3, 0, -.55, 1, 0]);
const rig: ShoulderRigContext = {
  jointNames: ['left_arm', 'left_elbow', 'right_arm', 'right_elbow'],
  jointBind: bind, onset_deg: 30, ratio: 0.33,
  rom: {
    left_arm: { flex: [-50, 170], yaw: [-90, 60], roll: [-80, 80] },
    left_shoulder: { flex: [-20, 5], yaw: [-20, 25], roll: [-15, 30] },
  },
};
const leftSign: Vec3 = [-0.15, -1, 1], rightSign: Vec3 = [-0.15, 1, -1];
const leftBind: Vec3 = [1, -1, 0], rightBind: Vec3 = [-1, -1, 0];

describe('bounded shoulder elevation proxy', () => {
  it.each([[leftSign, leftBind], [rightSign, rightBind]])(
    'responds to physical roll elevation, not a raw flex-only angle',
    (sign, neutral) => {
      for (const [roll, expected] of [[0, 0], [20, 20], [30, 30], [60, 60], [80, 80]]) {
        expect(elevationRise([0, 0, roll], sign, neutral)).toBeCloseTo(expected, 8);
        expect(shoulderDrive([0, 0, roll], sign, neutral, 30)).toBeCloseTo(Math.max(0, expected - 30), 8);
      }
      expect(elevationRise([0, 0, -20], sign, neutral)).toBe(0);
      expect(shoulderDrive([80, 0, 0], sign, neutral, 30)).toBeGreaterThanOrEqual(50);
      expect(shoulderDrive([NaN, 0, 80], sign, neutral, 30)).toBeCloseTo(50, 8);
      expect(shoulderDrive([45, 0, 0], sign, [0, 0, 0], 30)).toBe(15);
    },
  );
  it('evaluates combined Euler rotations with mirrored rig signs', () => {
    const left = elevationRise([40, 17, 65], leftSign, leftBind);
    expect(left).toBeCloseTo(elevationRise([40, 17, 65], rightSign, rightBind), 8);
    expect(Math.abs(left - 65)).toBeGreaterThan(0.1);
    expect(shoulderDrive([40, 17, 65], leftSign, leftBind, 30)).toBeGreaterThanOrEqual(10);
  });
  it('respects explicit shoulder control and joint ROM', () => {
    const pose = evaluateClip('stand', 0);
    pose.joints.left_arm = { flex: 0, yaw: 0, roll: 999 };
    pose.joints.left_shoulder = { flex: 2, yaw: 0, roll: 3 };
    applyAnatomy(pose, rig, { left_shoulder: { roll: 3 } });
    expect(pose.joints.left_shoulder.roll).toBe(3);
    expect(pose.joints.left_shoulder.flex).toBeGreaterThan(2);
    expect(pose.joints.left_shoulder.flex).toBeLessThan(7);
    applyRom(pose, rig.rom!);
    expect(pose.joints.left_arm.roll).toBe(80);
    expect(pose.joints.left_shoulder.flex).toBe(5);
  });
  it('keeps low-roll clip behavior while supporting the actual orans clip on this joint-vector fixture', () => {
    for (const clip of ['idle', 'walk', 'run', 'reach']) {
      for (const time of [0, 0.36, 0.7]) {
        // Omit ROM here so comparison isolates the compatible drive instead
        // of intentionally clamping another joint in the fixture.
        const old = applyAnatomy(evaluateClip(clip, time));
        const next = applyAnatomy(evaluateClip(clip, time), { ...rig, rom: undefined });
        expect(next.joints.left_shoulder).toEqual(old.joints.left_shoulder);
        expect(next.joints.right_shoulder).toEqual(old.joints.right_shoulder);
      }
    }
    const orans = evaluateClip('pray_orans', 0.36);
    const prior = orans.joints.left_shoulder.roll;
    applyAnatomy(orans, rig);
    expect(orans.joints.left_shoulder.roll).toBeGreaterThan(prior);
  });
});
