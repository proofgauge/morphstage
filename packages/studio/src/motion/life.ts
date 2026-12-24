import type { BodyPose, JointOverrides } from './engine';

export interface LifeState {
  blink: boolean;
  saccade: boolean;
  breath: boolean;
}

export const DEFAULT_LIFE: LifeState = { blink: true, saccade: true, breath: true };

function joint(pose: BodyPose, name: string) {
  if (!pose.joints[name]) pose.joints[name] = { flex: 0, yaw: 0, roll: 0 };
  return pose.joints[name];
}

export function blinkAmount(time: number, period = 3.4): number {
  const phase = time % period;
  const close = 0.09;
  const start = period - 0.18;
  if (phase < start) return 0;
  const u = (phase - start) / close;
  if (u < 1) return u * u * (3 - 2 * u);
  const open = (phase - start - close) / 0.09;
  return Math.max(0, 1 - open * open * (3 - 2 * open));
}

export function applyLife(
  pose: BodyPose, time: number, life: Partial<LifeState> | undefined,
  jaw?: number, jointOverrides?: JointOverrides,
): BodyPose {
  const flags = { ...DEFAULT_LIFE, ...(life ?? {}) };
  const sleeping = pose.support === 'lie' || pose.support === 'sleep';
  if (flags.breath && !sleeping) {
    const breath = Math.sin(time * 1.55);
    joint(pose, 'spine_2').flex += 0.7 * breath;
    joint(pose, 'spine_3').flex += 0.45 * breath;
    pose.root[1] += 0.003 * breath;
  }
  if (sleeping) {
    pose.expression.blink = 1;
    pose.expression.sleep = 1;
  } else if (flags.blink) {
    pose.expression.blink = Math.max(pose.expression.blink ?? 0, blinkAmount(time));
  }
  if (flags.saccade && !sleeping) {
    const glance = Math.sin(time * 0.37) * 0.55 + Math.sin(time * 1.13) * 0.25;
    const nod = Math.sin(time * 0.29 + 1.2) * 0.2;
    // The explicit overrides are already applied to pose. Keep each
    // authored eye axis (zero included) and automate only the missing axis.
    for (const name of ['left_eye', 'right_eye']) {
      const authored = jointOverrides?.[name];
      if (typeof authored?.yaw !== 'number') joint(pose, name).yaw = glance * 6;
      if (typeof authored?.flex !== 'number') joint(pose, name).flex = nod * 4;
    }
  }
  if (typeof jaw === 'number') {
    pose.expression.jaw_open = Math.max(0, Math.min(1, jaw));
  }
  return pose;
}

export async function decodeLipEnvelope(file: File, fps: number, duration: number): Promise<Float32Array> {
  const context = new AudioContext();
  const buffer = await context.decodeAudioData(await file.arrayBuffer());
  const channel = buffer.getChannelData(0);
  const frames = Math.max(1, Math.round(duration * fps));
  const envelope = new Float32Array(frames);
  for (let i = 0; i < frames; i += 1) {
    const t0 = Math.floor((i / fps) * buffer.sampleRate);
    const t1 = Math.floor(((i + 1) / fps) * buffer.sampleRate);
    let sum = 0;
    let count = 0;
    for (let s = t0; s < t1 && s < channel.length; s += 1) {
      sum += channel[s] * channel[s];
      count += 1;
    }
    envelope[i] = count ? Math.sqrt(sum / count) : 0;
  }
  let peak = 0;
  for (const value of envelope) peak = Math.max(peak, value);
  if (peak > 1e-5) {
    for (let i = 0; i < envelope.length; i += 1) envelope[i] = Math.min(1, envelope[i] / peak);
  }
  await context.close();
  return envelope;
}

export function sampleEnvelope(envelope: Float32Array | null, time: number, fps: number): number {
  if (!envelope || envelope.length === 0) return 0;
  const index = Math.max(0, Math.min(envelope.length - 1, Math.round(time * fps)));
  return envelope[index];
}
