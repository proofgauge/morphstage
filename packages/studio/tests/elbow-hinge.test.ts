import { expect, it } from 'vitest';
import { poseToLocal, type BodyPose } from '../src/motion/engine';
import { forwardKinematics } from '../src/gnm/lbs';

// Pure numeric synthetic hinge; an official GNM mesh is not distributed here.
it('maps elbow flex onto a supplied bone-local +Y axis and preserves the other controls', () => {
  const names = ['left_arm','left_elbow','left_hand'];
  const bind = new Float32Array([0,0,0, 1,0,0, 2,0,0.2]);
  const orientations = new Float32Array(27);
  // Upper +X, forearm +X/+Z, so the increasing bend axis is negative Y.
  orientations.set([1,0,0, 0,-1,0, 0,0,-1], 9);
  const parents = Int16Array.from([-1,0,1]);
  for (const flex of [0, 10, 45, 90, 150]) {
    const pose: BodyPose = { joints: { left_elbow: { flex, yaw: 0, roll: 0 } },
      root: [0,0,0], orient: [0,0,0], support: 'stand', expression: {} };
    const legacy = poseToLocal(pose,names);
    const corrected = poseToLocal(pose,names,bind,orientations);
    expect(Array.from(corrected.slice(0,3))).toEqual(Array.from(legacy.slice(0,3)));
    expect(Array.from(corrected.slice(6))).toEqual(Array.from(legacy.slice(6)));
    if (!flex) expect(corrected).toEqual(legacy);
    const {joints} = forwardKinematics(bind, parents, corrected, [0,0,0]);
    const v = [joints[6]-joints[3], joints[7]-joints[4], joints[8]-joints[5]];
    const angle = Math.acos(Math.max(-1,Math.min(1,v[0]/Math.hypot(...v))))*180/Math.PI;
    expect(angle).toBeCloseTo(Math.min(150,Math.atan(0.2)*180/Math.PI+flex),3);
    expect(Math.hypot(...v)).toBeCloseTo(Math.hypot(1,.2),6);
  }
});
