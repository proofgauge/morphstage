export interface JointPose {
  flex: number;
  yaw: number;
  roll: number;
}

export interface BodyPose {
  joints: Record<string, JointPose>;
  root: [number, number, number];
  orient: [number, number, number];
  support: string;
  expression: Record<string, number>;
}

export type JointOverrides = Record<string, Partial<JointPose>>;

const SIGN: Record<string, [number, number, number]> = {
  hips: [1, 1, 1],
  spine_1: [1, 1, 1],
  spine_2: [1, 1, 1],
  spine_3: [1, 1, 1],
  neck: [1, 1, 1],
  head: [1, 1, 1],
  right_knee: [1, 0, 0],
  left_knee: [1, 0, 0],
  right_leg: [-1, 1, 1],
  left_leg: [-1, -1, -1],
  right_elbow: [0, 0, 1],
  left_elbow: [0, 0, -1],
  right_arm: [-0.15, 1, -1],
  left_arm: [-0.15, -1, 1],
  right_shoulder: [0.2, 1, -1],
  left_shoulder: [0.2, -1, 1],
  right_foot: [1, 1, 1],
  left_foot: [1, -1, -1],
  left_eye: [1, 1, 1],
  right_eye: [1, 1, 1],
};

function joint(pose: BodyPose, name: string): JointPose {
  if (!pose.joints[name]) pose.joints[name] = { flex: 0, yaw: 0, roll: 0 };
  return pose.joints[name];
}

function empty(): BodyPose {
  return { joints: {}, root: [0, 0, 0], orient: [0, 0, 0], support: 'stand', expression: {} };
}

function ease(t: number): number {
  const u = Math.min(1, Math.max(0, t));
  return u * u * (3 - 2 * u);
}

export function poseIdle(t: number): BodyPose {
  const pose = empty();
  const breath = Math.sin(t * 1.55);
  const sway = Math.sin(t * 0.55);
  joint(pose, 'spine_2').flex = 1.6 * breath;
  joint(pose, 'spine_3').flex = 1.1 * breath;
  joint(pose, 'head').yaw = 2.4 * sway;
  joint(pose, 'hips').roll = 1.3 * sway;
  joint(pose, 'left_arm').roll = 4 + 1.2 * breath;
  joint(pose, 'right_arm').roll = 4 + 1.2 * breath;
  pose.root[1] = 0.006 * breath;
  pose.expression.blink = 0;
  return pose;
}

const WALK_PERIOD = 1.08;
const RUN_PERIOD = 0.7;
const WALK_STEP = 0.56;
const RUN_STEP = 0.82;

function lerpKeys(u: number, keys: [number, number][]): number {
  const phase = ((u % 1) + 1) % 1;
  for (let i = 0; i < keys.length - 1; i += 1) {
    const [u0, v0] = keys[i];
    const [u1, v1] = keys[i + 1];
    if (phase >= u0 && phase <= u1) {
      const w = ease((phase - u0) / Math.max(u1 - u0, 1e-6));
      return v0 + (v1 - v0) * w;
    }
  }
  return keys[keys.length - 1][1];
}

const WALK_LEG: [number, number][] = [[0, 20], [0.1, 16], [0.3, 4], [0.48, -8], [0.62, -16], [0.76, 8], [0.9, 18], [1, 20]];
const WALK_KNEE: [number, number][] = [[0, 5], [0.1, 16], [0.3, 7], [0.48, 26], [0.62, 40], [0.76, 68], [0.9, 24], [1, 5]];
const WALK_FOOT: [number, number][] = [[0, -14], [0.1, -3], [0.3, 1], [0.48, 10], [0.62, 18], [0.76, -8], [0.9, -14], [1, -14]];
const WALK_TOE: [number, number][] = [[0, -6], [0.3, 0], [0.48, 8], [0.62, 16], [0.8, 2], [1, -6]];
const RUN_LEG: [number, number][] = [[0, 28], [0.12, 18], [0.32, 2], [0.46, -16], [0.58, -26], [0.74, -4], [0.9, 20], [1, 28]];
const RUN_KNEE: [number, number][] = [[0, 12], [0.12, 28], [0.32, 16], [0.46, 18], [0.58, 48], [0.74, 88], [0.9, 36], [1, 12]];
const RUN_FOOT: [number, number][] = [[0, -10], [0.12, -2], [0.32, 4], [0.46, 16], [0.58, 18], [0.74, -6], [0.9, -10], [1, -10]];

export function locomotionTravel(clip: string, time: number): [number, number] {
  if (clip === 'run') return [0, (RUN_STEP / (RUN_PERIOD * 0.5)) * Math.max(0, time)];
  if (clip === 'walk' || clip === 'walk_cycle' || clip === 'limp' || clip === 'walk_cane') {
    return [0, (WALK_STEP / (WALK_PERIOD * 0.5)) * Math.max(0, time)];
  }
  return [0, 0];
}

function applyLeg(pose: BodyPose, side: 'left' | 'right', u: number, run: boolean) {
  joint(pose, `${side}_leg`).flex = lerpKeys(u, run ? RUN_LEG : WALK_LEG);
  joint(pose, `${side}_knee`).flex = lerpKeys(u, run ? RUN_KNEE : WALK_KNEE);
  joint(pose, `${side}_foot`).flex = lerpKeys(u, run ? RUN_FOOT : WALK_FOOT);
  joint(pose, `${side}_toe_base`).flex = lerpKeys(u, WALK_TOE) * (run ? 1.15 : 1);
}

function gaitCycle(t: number, run: boolean): BodyPose {
  const pose = empty();
  const period = run ? RUN_PERIOD : WALK_PERIOD;
  const step = run ? RUN_STEP : WALK_STEP;
  const phase = ((t / period) % 1 + 1) % 1;
  applyLeg(pose, 'left', phase, run);
  applyLeg(pose, 'right', phase + 0.5, run);
  const swing = Math.sin(phase * Math.PI * 2);
  const arm = run ? 34 : 20;
  joint(pose, 'left_arm').flex = -arm * swing;
  joint(pose, 'right_arm').flex = arm * swing;
  joint(pose, 'left_elbow').flex = (run ? 42 : 16) + (run ? 16 : 8) * Math.max(0, -swing);
  joint(pose, 'right_elbow').flex = (run ? 42 : 16) + (run ? 16 : 8) * Math.max(0, swing);
  joint(pose, 'left_shoulder').yaw = 5 * swing;
  joint(pose, 'right_shoulder').yaw = -5 * swing;
  joint(pose, 'hips').yaw = -7 * swing;
  joint(pose, 'spine_1').yaw = 4.5 * swing;
  joint(pose, 'spine_2').yaw = 3.5 * swing;
  joint(pose, 'spine_3').yaw = 2 * swing;
  joint(pose, 'spine_3').flex = run ? 9 : 2.5;
  joint(pose, 'head').yaw = -1.6 * swing;
  const bob = 0.5 - 0.5 * Math.cos(phase * Math.PI * 4);
  pose.root[1] = (run ? -0.016 : -0.01) + (run ? 0.028 : 0.018) * bob;
  const stanceLeft = phase < 0.5;
  pose.root[0] = (stanceLeft ? -0.028 : 0.028) * (0.55 + 0.45 * Math.sin(((phase % 0.5) / 0.5) * Math.PI));
  joint(pose, 'hips').roll = stanceLeft ? -4.2 : 4.2;
  pose.root[2] = (step / (period * 0.5)) * Math.max(0, t);
  pose.support = run ? 'run' : 'walk';
  return pose;
}

export interface PostureState {
  lumbar_bend: number;
  thoracic_stoop: number;
  pelvic_tilt: number;
  knee_flex_l: number;
  knee_flex_r: number;
}

export interface GaitState {
  limp_side: 'none' | 'left' | 'right';
  limp_bias: number;
  hip_drop: number;
  stride_compensation: number;
  cane_hand: 'left' | 'right';
}

export const DEFAULT_POSTURE: PostureState = {
  lumbar_bend: 0,
  thoracic_stoop: 0,
  pelvic_tilt: 0.5,
  knee_flex_l: 0,
  knee_flex_r: 0,
};

export const DEFAULT_GAIT: GaitState = {
  limp_side: 'none',
  limp_bias: 0,
  hip_drop: 0,
  stride_compensation: 0.5,
  cane_hand: 'right',
};

function resolveGait(gait: Partial<GaitState> | undefined, forceLimp: boolean): GaitState {
  const next = { ...DEFAULT_GAIT, ...(gait ?? {}) };
  if (forceLimp && next.limp_side === 'none') next.limp_side = 'right';
  if (forceLimp && next.limp_bias <= 0) next.limp_bias = 0.62;
  if (forceLimp && next.hip_drop <= 0) next.hip_drop = 0.5;
  if (!gait?.cane_hand && next.limp_side === 'right') next.cane_hand = 'left';
  if (!gait?.cane_hand && next.limp_side === 'left') next.cane_hand = 'right';
  return next;
}

function poseLimp(time: number, gait: GaitState): BodyPose {
  const pose = evaluateClip('walk', time);
  const weak = gait.limp_side === 'left' ? 'left' : 'right';
  const strong = weak === 'left' ? 'right' : 'left';
  const phase = Math.sin((time / WALK_PERIOD) * Math.PI * 2);
  const weakSwing = weak === 'left' ? Math.max(0, phase) : Math.max(0, -phase);
  // Antalgic gait: shorter weak-side swing, quieter knee, longer sound-side stride,
  // Trendelenburg pelvic drop, and a small vault over the painful stance.
  joint(pose, `${weak}_leg`).flex *= 1 - 0.58 * gait.limp_bias;
  joint(pose, `${weak}_knee`).flex *= 1 - 0.42 * gait.limp_bias;
  joint(pose, `${weak}_foot`).flex *= 1 - 0.3 * gait.limp_bias;
  joint(pose, `${strong}_leg`).flex *= 1 + 0.38 * gait.stride_compensation;
  joint(pose, `${strong}_knee`).flex *= 1 + 0.12 * gait.stride_compensation;
  joint(pose, 'hips').roll += gait.hip_drop * 11 * (weak === 'left' ? 1 : -1) * (0.55 + 0.45 * weakSwing);
  joint(pose, 'hips').yaw *= 1 - 0.25 * gait.limp_bias;
  joint(pose, 'spine_1').roll += gait.hip_drop * 4 * (weak === 'left' ? -1 : 1);
  joint(pose, 'spine_2').flex += 3 * gait.limp_bias;
  pose.root[0] += (weak === 'left' ? -1 : 1) * 0.018 * gait.limp_bias;
  pose.root[1] -= 0.014 * gait.limp_bias;
  pose.root[1] += 0.01 * gait.stride_compensation * (1 - weakSwing);
  return pose;
}

function poseWalkCane(time: number, gait: GaitState): BodyPose {
  const pose = gait.limp_side !== 'none' ? poseLimp(time, gait) : evaluateClip('walk', time);
  const hand = gait.cane_hand;
  const phase = Math.sin((time / WALK_PERIOD) * Math.PI * 2);
  // Cane plants as the opposite leg swings and unloads as body weight returns to that side.
  const plant = 0.5 + 0.5 * (hand === 'right' ? phase : -phase);
  joint(pose, `${hand}_arm`).flex = 14 + 12 * plant;
  joint(pose, `${hand}_arm`).roll = hand === 'right' ? 8 : -8;
  joint(pose, `${hand}_elbow`).flex = 18 + 10 * (1 - plant);
  joint(pose, `${hand}_shoulder`).roll = hand === 'right' ? 5 : -5;
  const other = hand === 'right' ? 'left' : 'right';
  joint(pose, `${other}_arm`).flex *= 0.4;
  joint(pose, 'spine_2').flex += 5;
  joint(pose, 'spine_1').flex += 3;
  pose.root[1] -= 0.008 * plant;
  return pose;
}

function clonePose(pose: BodyPose): BodyPose {
  const joints: Record<string, JointPose> = {};
  for (const [name, jointPose] of Object.entries(pose.joints)) {
    joints[name] = { ...jointPose };
  }
  return {
    joints,
    root: [pose.root[0], pose.root[1], pose.root[2]],
    orient: [pose.orient[0], pose.orient[1], pose.orient[2]],
    support: pose.support,
    expression: { ...pose.expression },
  };
}

export function applyPosture(pose: BodyPose, posture?: Partial<PostureState>): BodyPose {
  pose = clonePose(pose);
  const values = { ...DEFAULT_POSTURE, ...(posture ?? {}) };
  joint(pose, 'spine_1').flex += values.lumbar_bend * 24;
  joint(pose, 'spine_2').flex += values.thoracic_stoop * 22;
  joint(pose, 'spine_3').flex += values.thoracic_stoop * 12;
  joint(pose, 'hips').flex += (values.pelvic_tilt - 0.5) * 28;
  joint(pose, 'neck').flex += -values.thoracic_stoop * 10;
  joint(pose, 'head').flex += -values.thoracic_stoop * 4;
  joint(pose, 'left_knee').flex += values.knee_flex_l * 70;
  joint(pose, 'right_knee').flex += values.knee_flex_r * 70;
  joint(pose, 'left_leg').flex += values.knee_flex_l * 18;
  joint(pose, 'right_leg').flex += values.knee_flex_r * 18;
  pose.root[1] -= values.knee_flex_l * 0.045 + values.knee_flex_r * 0.045 + values.lumbar_bend * 0.02;
  return pose;
}

function poseStand(time: number): BodyPose {
  const pose = empty();
  const breath = Math.sin(time * 1.35);
  joint(pose, 'spine_2').flex = 1.2 * breath;
  joint(pose, 'left_arm').roll = 6;
  joint(pose, 'right_arm').roll = 6;
  joint(pose, 'left_elbow').flex = 8;
  joint(pose, 'right_elbow').flex = 8;
  return pose;
}

function sleepBreath(pose: BodyPose, time: number): void {
  const breath = Math.sin(time * 0.82);
  joint(pose, 'spine_2').flex += 2.4 * breath;
  joint(pose, 'spine_3').flex += 1.8 * breath;
  pose.expression.blink = 1;
  pose.expression.sleep = 1;
  pose.support = 'lie';
}

function poseSleepSupine(time: number): BodyPose {
  const pose = empty();
  pose.orient = [-88, 0, 0];
  joint(pose, 'left_arm').roll = 18;
  joint(pose, 'right_arm').roll = 18;
  joint(pose, 'left_arm').flex = 8;
  joint(pose, 'right_arm').flex = 8;
  joint(pose, 'left_elbow').flex = 16;
  joint(pose, 'right_elbow').flex = 22;
  joint(pose, 'left_leg').flex = 4;
  joint(pose, 'right_leg').flex = 6;
  joint(pose, 'left_knee').flex = 8;
  joint(pose, 'right_knee').flex = 10;
  joint(pose, 'head').roll = 6;
  sleepBreath(pose, time);
  return pose;
}

function poseSleepSide(time: number): BodyPose {
  const pose = poseSleepSupine(time);
  pose.orient = [-88, 0, 82];
  joint(pose, 'left_leg').flex = 28;
  joint(pose, 'right_leg').flex = 34;
  joint(pose, 'left_knee').flex = 42;
  joint(pose, 'right_knee').flex = 48;
  joint(pose, 'left_arm').flex = 36;
  joint(pose, 'left_elbow').flex = 58;
  joint(pose, 'right_arm').flex = 22;
  joint(pose, 'right_elbow').flex = 40;
  joint(pose, 'head').flex = 8;
  joint(pose, 'spine_2').roll = 6;
  return pose;
}

function poseSleepCurl(time: number): BodyPose {
  const pose = poseSleepSide(time);
  joint(pose, 'left_leg').flex = 62;
  joint(pose, 'right_leg').flex = 68;
  joint(pose, 'left_knee').flex = 96;
  joint(pose, 'right_knee').flex = 104;
  joint(pose, 'hips').flex = 18;
  joint(pose, 'spine_1').flex = 16;
  joint(pose, 'spine_2').flex = 14;
  joint(pose, 'left_arm').flex = 48;
  joint(pose, 'left_elbow').flex = 88;
  joint(pose, 'right_arm').flex = 42;
  joint(pose, 'right_elbow').flex = 76;
  joint(pose, 'head').flex = 14;
  return pose;
}

function claspHands(pose: BodyPose): void {
  joint(pose, 'left_arm').flex = 46;
  joint(pose, 'right_arm').flex = 46;
  joint(pose, 'left_arm').yaw = 32;
  joint(pose, 'right_arm').yaw = 32;
  joint(pose, 'left_elbow').flex = 98;
  joint(pose, 'right_elbow').flex = 98;
  joint(pose, 'left_shoulder').roll = 10;
  joint(pose, 'right_shoulder').roll = 10;
}

function poseGassho(time: number): BodyPose {
  const pose = poseStand(time);
  joint(pose, 'left_arm').flex = 38;
  joint(pose, 'right_arm').flex = 38;
  joint(pose, 'left_arm').yaw = 42;
  joint(pose, 'right_arm').yaw = 42;
  joint(pose, 'left_elbow').flex = 112;
  joint(pose, 'right_elbow').flex = 112;
  joint(pose, 'head').flex = 8;
  pose.expression.blink = 0.4;
  return pose;
}

function poseWakeUp(time: number): BodyPose {
  const u = Math.min(1, Math.max(0, time / 8));
  const push = poseSleepSide(time);
  push.orient = [-48, 0, 36];
  joint(push, 'right_arm').flex = 42;
  joint(push, 'right_elbow').flex = 28;
  joint(push, 'spine_2').flex = 18;
  push.support = 'wake';
  const rise = evaluateClip('sit', time);
  joint(rise, 'left_leg').flex = 48;
  joint(rise, 'right_leg').flex = 48;
  joint(rise, 'left_knee').flex = 52;
  joint(rise, 'right_knee').flex = 52;
  rise.root[1] = -0.18;
  const keys: [number, BodyPose][] = [
    [0, poseSleepSupine(time)],
    [0.16, poseSleepSide(time)],
    [0.34, push],
    [0.52, evaluateClip('sit', time)],
    [0.74, rise],
    [1, poseStand(time)],
  ];
  let pose = keys[keys.length - 1][1];
  for (let i = 0; i < keys.length - 1; i += 1) {
    if (u >= keys[i][0] && u <= keys[i + 1][0]) {
      pose = blendPoses(keys[i][1], keys[i + 1][1], (u - keys[i][0]) / Math.max(1e-6, keys[i + 1][0] - keys[i][0]));
      break;
    }
  }
  if (u < 0.14) {
    pose.expression.blink = 1;
    pose.support = 'lie';
  } else if (u < 0.48) {
    pose.support = 'wake';
  } else if (u < 0.78) {
    pose.support = 'sit';
  } else {
    pose.support = 'stand';
  }
  return pose;
}

export function applyJointOverrides(pose: BodyPose, overrides?: JointOverrides): BodyPose {
  if (!overrides) return pose;
  pose = clonePose(pose);
  for (const [name, angles] of Object.entries(overrides)) {
    const target = joint(pose, name);
    if (typeof angles.flex === 'number') target.flex = angles.flex;
    if (typeof angles.yaw === 'number') target.yaw = angles.yaw;
    if (typeof angles.roll === 'number') target.roll = angles.roll;
  }
  return pose;
}

export function evaluateClip(name: string, time: number, gait?: Partial<GaitState>): BodyPose {
  const aliases: Record<string, string> = {
    walk_cycle: 'walk',
    turntable: 'idle',
    none: 'idle',
    sleep: 'sleep_supine',
    lie_down: 'sleep_supine',
    get_up: 'wake_up',
    gassho: 'pray_gassho',
    orans: 'pray_orans',
    prostrate: 'pray_prostrate',
  };
  const clip = aliases[name] ?? name;
  if (clip === 'walk') {
    const pose = gaitCycle(time, false);
    if (gait?.limp_side && gait.limp_side !== 'none') {
      return blendPoses(pose, poseLimp(time, resolveGait(gait, false)), gait.limp_bias ?? 0.5);
    }
    return pose;
  }
  if (clip === 'run') {
    const pose = gaitCycle(time, true);
    joint(pose, 'spine_2').flex = 8;
    return pose;
  }
  if (clip === 'crouch') {
    const pose = empty();
    joint(pose, 'left_leg').flex = 78;
    joint(pose, 'right_leg').flex = 78;
    joint(pose, 'left_knee').flex = 118;
    joint(pose, 'right_knee').flex = 118;
    joint(pose, 'hips').flex = 18;
    joint(pose, 'left_elbow').flex = 42;
    joint(pose, 'right_elbow').flex = 42;
    pose.root[1] = -0.38;
    return pose;
  }
  if (clip === 'kneel' || clip === 'pray') {
    const pose = empty();
    joint(pose, 'right_knee').flex = 92;
    joint(pose, 'left_leg').flex = 72;
    joint(pose, 'left_knee').flex = 88;
    pose.root[1] = -0.42;
    pose.support = 'kneel';
    if (clip === 'pray') {
      claspHands(pose);
      joint(pose, 'head').flex = 14;
      joint(pose, 'neck').flex = 8;
      pose.expression.blink = 0.55;
    }
    return pose;
  }
  if (clip === 'sit') {
    const pose = empty();
    joint(pose, 'left_leg').flex = 86;
    joint(pose, 'right_leg').flex = 86;
    joint(pose, 'left_knee').flex = 88;
    joint(pose, 'right_knee').flex = 88;
    pose.root[1] = -0.4;
    pose.support = 'sit';
    return pose;
  }
  if (clip === 'limp') return poseLimp(time, resolveGait(gait, true));
  if (clip === 'walk_cane') return poseWalkCane(time, resolveGait(gait, gait?.limp_side !== undefined && gait.limp_side !== 'none'));
  if (clip === 'stand') return poseStand(time);
  if (clip === 'reach') {
    const pose = poseStand(time);
    const reach = 0.5 + 0.5 * Math.sin(time * 1.1);
    joint(pose, 'right_arm').flex = 78 + 28 * reach;
    joint(pose, 'right_elbow').flex = 18;
    joint(pose, 'left_arm').flex = 16;
    joint(pose, 'head').flex = -4;
    return pose;
  }
  if (clip === 'turn') {
    const pose = poseStand(time);
    const yaw = 48 * Math.sin(time * 0.65);
    joint(pose, 'hips').yaw = yaw * 0.22;
    joint(pose, 'spine_1').yaw = yaw * 0.28;
    joint(pose, 'spine_2').yaw = yaw * 0.32;
    joint(pose, 'spine_3').yaw = yaw * 0.24;
    joint(pose, 'neck').yaw = yaw * 0.35;
    joint(pose, 'head').yaw = yaw * 0.45;
    return pose;
  }
  if (clip === 'sleep_supine') return poseSleepSupine(time);
  if (clip === 'sleep_side') return poseSleepSide(time);
  if (clip === 'sleep_curl') return poseSleepCurl(time);
  if (clip === 'wake_up') return poseWakeUp(time);
  if (clip === 'pray_gassho') return poseGassho(time);
  if (clip === 'pray_gassho_sit') {
    const pose = evaluateClip('sit', time);
    const hands = poseGassho(time);
    for (const name of ['left_arm', 'right_arm', 'left_elbow', 'right_elbow', 'head']) {
      pose.joints[name] = { ...hands.joints[name] };
    }
    pose.expression.blink = 0.45;
    return pose;
  }
  if (clip === 'pray_orans') {
    const pose = poseStand(time);
    joint(pose, 'left_arm').roll = 82;
    joint(pose, 'right_arm').roll = 78;
    joint(pose, 'left_arm').flex = 18;
    joint(pose, 'right_arm').flex = 18;
    joint(pose, 'left_arm').yaw = -12;
    joint(pose, 'right_arm').yaw = 12;
    joint(pose, 'left_elbow').flex = 14;
    joint(pose, 'right_elbow').flex = 14;
    joint(pose, 'head').flex = -14;
    joint(pose, 'spine_3').flex = -6;
    return pose;
  }
  if (clip === 'pray_prostrate') {
    const pose = evaluateClip('kneel', time);
    pose.orient = [-62, 0, 0];
    joint(pose, 'hips').flex = 28;
    joint(pose, 'spine_1').flex = 22;
    joint(pose, 'spine_2').flex = 24;
    joint(pose, 'spine_3').flex = 16;
    joint(pose, 'neck').flex = 18;
    joint(pose, 'head').flex = 16;
    joint(pose, 'left_arm').flex = 70;
    joint(pose, 'right_arm').flex = 70;
    joint(pose, 'left_elbow').flex = 28;
    joint(pose, 'right_elbow').flex = 28;
    pose.support = 'prostrate';
    pose.expression.blink = 0.7;
    return pose;
  }
  if (clip === 'talk') {
    const pose = poseIdle(time);
    const beat = Math.sin(time * 2.4);
    joint(pose, 'right_arm').flex = 28 + 16 * beat;
    joint(pose, 'right_elbow').flex = 48 + 12 * Math.sin(time * 2.4 + 0.6);
    pose.expression.jaw_open = 0.25 + 0.35 * Math.max(0, Math.sin(time * 7.5));
    pose.expression.smile = 0.2;
    return pose;
  }
  return poseIdle(time);
}

export function blendPoses(a: BodyPose, b: BodyPose, t: number): BodyPose {
  const u = ease(t);
  const out = empty();
  const names = new Set([...Object.keys(a.joints), ...Object.keys(b.joints)]);
  for (const name of names) {
    const ja = a.joints[name] ?? { flex: 0, yaw: 0, roll: 0 };
    const jb = b.joints[name] ?? { flex: 0, yaw: 0, roll: 0 };
    out.joints[name] = {
      flex: ja.flex + (jb.flex - ja.flex) * u,
      yaw: ja.yaw + (jb.yaw - ja.yaw) * u,
      roll: ja.roll + (jb.roll - ja.roll) * u,
    };
  }
  out.root = [
    a.root[0] + (b.root[0] - a.root[0]) * u,
    a.root[1] + (b.root[1] - a.root[1]) * u,
    a.root[2] + (b.root[2] - a.root[2]) * u,
  ];
  out.orient = [
    a.orient[0] + (b.orient[0] - a.orient[0]) * u,
    a.orient[1] + (b.orient[1] - a.orient[1]) * u,
    a.orient[2] + (b.orient[2] - a.orient[2]) * u,
  ];
  out.support = u > 0.5 ? b.support : a.support;
  const keys = new Set([...Object.keys(a.expression), ...Object.keys(b.expression)]);
  for (const key of keys) {
    out.expression[key] = (a.expression[key] ?? 0) * (1 - u) + (b.expression[key] ?? 0) * u;
  }
  return out;
}

export function sampleSequence(
  sequence: { clip: string; duration: number; blend?: number }[],
  time: number,
  gait?: Partial<GaitState>,
): BodyPose {
  if (!sequence.length) return poseIdle(time);
  let cursor = 0;
  let current = evaluateClip(sequence[0].clip, time, gait);
  for (let i = 0; i < sequence.length; i += 1) {
    const item = sequence[i];
    const start = cursor;
    const end = cursor + item.duration;
    const local = time - start;
    const pose = evaluateClip(item.clip, Math.max(0, local), gait);
    if (i === 0) current = pose;
    else {
      const blend = item.blend ?? 0.35;
      const prev = evaluateClip(sequence[i - 1].clip, Math.max(0, time - (start - sequence[i - 1].duration)), gait);
      current = local < blend ? blendPoses(prev, pose, local / Math.max(blend, 1e-4)) : pose;
    }
    if (time < end) return current;
    cursor = end;
  }
  return current;
}

export function applyRom(
  pose: BodyPose,
  rom: Record<string, { flex: [number, number]; yaw: [number, number]; roll: [number, number] }>,
): BodyPose {
  for (const [name, limits] of Object.entries(rom)) {
    const j = pose.joints[name];
    if (!j) continue;
    j.flex = Math.min(limits.flex[1], Math.max(limits.flex[0], j.flex));
    j.yaw = Math.min(limits.yaw[1], Math.max(limits.yaw[0], j.yaw));
    j.roll = Math.min(limits.roll[1], Math.max(limits.roll[0], j.roll));
  }
  return pose;
}

export function applyAnatomy(pose: BodyPose): BodyPose {
  const hips = joint(pose, 'hips');
  joint(pose, 'spine_1').yaw += -0.35 * hips.yaw;
  joint(pose, 'spine_2').yaw += -0.25 * hips.yaw;
  joint(pose, 'spine_3').flex += 0.15 * hips.flex;
  for (const side of ['left', 'right'] as const) {
    const elevation = Math.max(0, joint(pose, `${side}_arm`).flex - 30);
    joint(pose, `${side}_shoulder`).roll += 0.33 * elevation * 0.35;
    joint(pose, `${side}_shoulder`).flex += 0.33 * elevation * 0.25;
  }
  return pose;
}

/** Official elbow bone frame +Y, converted to world-aligned Rz*Ry*Rx. */
export function elbowHingeEuler(
  bind: Float32Array, orientations: Float32Array, names: string[], name: string,
  flex: number, legacyRoll: number,
): [number, number, number] {
  const side = name.split('_')[0];
  const [arm, elbow, hand] = ['arm', 'elbow', 'hand'].map(part => names.indexOf(side + '_' + part));
  const sub = (end: number, start: number) => [0, 1, 2].map(k => bind[end * 3 + k] - bind[start * 3 + k]);
  const u = sub(elbow, arm), v = sub(hand, elbow);
  const axis = [1, 4, 7].map(k => orientations[elbow * 9 + k]);
  const unit = (a: number[]) => {
    const d = Math.hypot(...a);
    if (!Number.isFinite(d) || d < 1e-8) throw Error('Invalid elbow bone frame');
    return a.map(x => x / d);
  };
  const U = unit(u), V = unit(v), A = unit(axis);
  const dot = (a: number[], b: number[]) => a.reduce((s, x, i) => s + x * b[i], 0);
  const normal = unit([U[1]*V[2]-U[2]*V[1], U[2]*V[0]-U[0]*V[2], U[0]*V[1]-U[1]*V[0]]);
  if (dot(normal, A) < 0.99) throw Error('Official elbow bending axis does not match the bind geometry');
  const neutral = Math.acos(Math.max(-1, Math.min(1, dot(U,V))));
  const angle = Math.min(Math.max(0, flex * Math.PI / 180), Math.max(0, 150 * Math.PI / 180 - neutral));
  const [x,y,z] = A;
  const c = Math.cos(angle), s = Math.sin(angle), t = 1 - c;
  const a = [
    t*x*x+c,t*x*y-s*z,t*x*z+s*y,
    t*x*y+s*z,t*y*y+c,t*y*z-s*x,
    t*x*z-s*y,t*y*z+s*x,t*z*z+c,
  ];
  const cr = Math.cos(legacyRoll), sr = Math.sin(legacyRoll);
  const m = [cr*a[0]-sr*a[3],cr*a[1]-sr*a[4],cr*a[2]-sr*a[5],
    sr*a[0]+cr*a[3],sr*a[1]+cr*a[4],sr*a[2]+cr*a[5],a[6],a[7],a[8]];
  const ry = Math.asin(Math.max(-1,Math.min(1,-m[6])));
  if (Math.abs(Math.cos(ry)) > 1e-6) return [Math.atan2(m[7],m[8]),ry,Math.atan2(m[3],m[0])];
  return [Math.atan2(-m[5],m[4]),ry,0];
}

export function poseToLocal(
  pose: BodyPose, jointNames: string[], jointBind?: Float32Array, boneOrient?: Float32Array,
): Float32Array {
  const local = new Float32Array(jointNames.length * 3);
  const index = new Map(jointNames.map((name, i) => [name, i]));
  for (const [name, j] of Object.entries(pose.joints)) {
    const i = index.get(name);
    if (i === undefined) continue;
    const sign = SIGN[name] ?? [1, 1, 1];
    if ((name === 'left_elbow' || name === 'right_elbow') && j.flex > 0 && jointBind && boneOrient) {
      local.set(elbowHingeEuler(jointBind, boneOrient, jointNames, name, j.flex, j.roll * Math.PI / 180 * sign[2]), i * 3);
      continue;
    }
    local[i * 3] = (j.flex * Math.PI) / 180 * sign[0];
    local[i * 3 + 1] = (j.yaw * Math.PI) / 180 * sign[1];
    local[i * 3 + 2] = (j.roll * Math.PI) / 180 * sign[2];
  }
  return local;
}

export function correctiveWeights(pose: BodyPose): Record<string, number> {
  const flex = (name: string, scale: number) => Math.min(1, Math.max(0, (pose.joints[name]?.flex ?? 0) / scale));
  const crouch = 0.5 * (flex('left_knee', 120) + flex('right_knee', 120));
  return {
    flex_elbow_l: flex('left_elbow', 140),
    flex_elbow_r: flex('right_elbow', 140),
    flex_knee_l: flex('left_knee', 140),
    flex_knee_r: flex('right_knee', 140),
    raise_arm_l: flex('left_arm', 150),
    raise_arm_r: flex('right_arm', 150),
    crouch_compress: Math.min(1, crouch),
    jaw_open: pose.expression.jaw_open ?? 0,
    smile: pose.expression.smile ?? 0,
    blink: pose.expression.blink ?? 0,
  };
}

export function evaluateAnimation(
  clip: string,
  time: number,
  sequence?: { clip: string; duration: number; blend?: number }[],
  posture?: Partial<PostureState>,
  gait?: Partial<GaitState>,
  joints?: JointOverrides,
): BodyPose {
  let pose: BodyPose;
  if (sequence && sequence.length) {
    const duration = sequence.reduce((sum, item) => sum + item.duration, 0);
    pose = sampleSequence(sequence, duration > 0 ? time % duration : time, gait);
  } else {
    pose = evaluateClip(clip, time, gait);
  }
  return applyJointOverrides(applyPosture(pose, posture), joints);
}

const BVH_MAP: Record<string, string> = {
  hips: 'hips',
  pelvis: 'hips',
  spine: 'spine_1',
  spine1: 'spine_2',
  spine2: 'spine_3',
  neck: 'neck',
  head: 'head',
  leftarm: 'left_arm',
  rightarm: 'right_arm',
  leftforearm: 'left_elbow',
  rightforearm: 'right_elbow',
  leftupleg: 'left_leg',
  rightupleg: 'right_leg',
  leftleg: 'left_knee',
  rightleg: 'right_knee',
  leftfoot: 'left_foot',
  rightfoot: 'right_foot',
};

export function parseBvh(text: string): { joints: string[]; channels: string[][]; frames: number[][]; frameTime: number } {
  const tokens = text.replace(/\n/g, ' ').split(/\s+/).filter(Boolean);
  const joints: string[] = [];
  const channels: string[][] = [];
  for (let i = 0; i < tokens.length; i += 1) {
    if (tokens[i] === 'ROOT' || tokens[i] === 'JOINT') joints.push(tokens[i + 1]);
    if (tokens[i] === 'CHANNELS') {
      const count = Number(tokens[i + 1]);
      channels.push(tokens.slice(i + 2, i + 2 + count));
    }
    if (tokens[i] === 'MOTION') break;
  }
  const motion = tokens.indexOf('MOTION');
  const framesN = Number(tokens[motion + 2]);
  const frameTime = Number(tokens[motion + 5]);
  const width = channels.reduce((sum, ch) => sum + ch.length, 0);
  const values = tokens.slice(motion + 6).map(Number);
  const frames: number[][] = [];
  for (let f = 0; f < framesN; f += 1) frames.push(values.slice(f * width, (f + 1) * width));
  return { joints, channels, frames, frameTime };
}

export function sampleBvh(
  clip: { joints: string[]; channels: string[][]; frames: number[][]; frameTime: number },
  time: number,
): BodyPose {
  const pose = empty();
  if (!clip.frames.length) return pose;
  const frame = Math.floor(time / Math.max(clip.frameTime, 1e-5)) % clip.frames.length;
  const row = clip.frames[frame];
  let cursor = 0;
  clip.joints.forEach((name, ji) => {
    const chans = clip.channels[ji] ?? [];
    const values: Record<string, number> = {};
    chans.forEach((ch, k) => {
      values[ch] = row[cursor + k] ?? 0;
    });
    cursor += chans.length;
    const mapped = BVH_MAP[name.toLowerCase().replace(/[^a-z0-9]/g, '')];
    if (!mapped) return;
    const target = joint(pose, mapped);
    target.flex = values.Xrotation ?? 0;
    target.yaw = values.Yrotation ?? 0;
    target.roll = values.Zrotation ?? 0;
  });
  return pose;
}
