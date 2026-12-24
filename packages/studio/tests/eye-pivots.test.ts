import { expect, it } from 'vitest';
import { actorEyeAsset, type GnmAsset } from '../src/gnm/load';

it('preserves legacy bind and computes nonaccumulating left/right deltas only', () => {
  const neutral = Float32Array.from({ length: 12 }, (_, i) => i);
  const base = { jointBind: neutral, manifest: { morphs: ['height', 'face_depth'] } } as GnmAsset;
  expect(actorEyeAsset(base, { height: 1 })).toBe(base);
  const asset: GnmAsset = { ...base, eyeBind: {
    ids: [3, 1], neutral, deltas: Float32Array.from({ length: 12 }, (_, i) => i + 1),
  } };
  const state = { height: 0.5, face_depth: 0.25 };
  const actor = actorEyeAsset(asset, state);
  expect(Array.from(actor.jointBind)).toEqual([0, 1, 2, 0, 1, 2, 6, 7, 8, 6, 7, 8]);
  expect(actorEyeAsset(actor, {}).jointBind).toEqual(neutral);
  expect(actorEyeAsset(actor, state).jointBind).toEqual(actor.jointBind);
  expect(Array.from(asset.jointBind)).toEqual([...Array(12).keys()]);
});
