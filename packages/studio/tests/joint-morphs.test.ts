import { describe, expect, it } from 'vitest';
import { applyJointMorphs, applyMorphs, readJointMorphs, type GnmAsset, type GnmManifest } from '../src/gnm/load';
import { forwardKinematics, linearBlendSkin } from '../src/gnm/lbs';

describe('identity-matched joint bind', () => {
  const jointBind = new Float32Array([0, 1, 0, .25, 1, 0]);
  const height = new Float32Array([0, .5, 0, .5, .5, 0]);
  const chest = new Float32Array([.125, 0, -.25, -.25, 0, .125]);
  const jointMorphs = { height, chest_volume: chest };
  const asset = { jointBind, jointMorphs, positions: jointBind.slice(),
    morphs: jointMorphs, correctives: {} } as GnmAsset;
  it('shares skin weights, preserves zero/legacy bind, and matches the Python numeric fixture', () => {
    expect([...applyJointMorphs(asset, {})]).toEqual([...jointBind]);
    expect([...applyJointMorphs({ ...asset, jointMorphs: undefined }, { height: 1 })]).toEqual([...jointBind]);
    const morphs = { height: .5, chest_volume: .25 };
    const expected = [-.0625, 1.25, .125, .625, 1.25, -.0625];
    const bind = applyJointMorphs(asset, morphs);
    expect([...bind]).toEqual(expected);
    expect([...applyMorphs(asset, morphs, {})]).toEqual(expected);
    expect([...jointBind]).toEqual([0, 1, 0, .25, 1, 0]);
    const fk = forwardKinematics(bind, new Int16Array([-1, 0]), new Float32Array(6), [0, 0, 0]);
    expect([...fk.joints]).toEqual(expected);
    expect([...linearBlendSkin(bind, bind, new Uint16Array([0,0,0,0,1,0,0,0]),
      new Float32Array([1,0,0,0,1,0,0,0]), fk.joints, fk.rotations)]).toEqual(expected);
  });
  it('rejects partial, undeclared and nonfinite optional tables', () => {
    const body = new Float32Array([...height, ...chest]);
    const chunks = {
      joint_morph_height: { offset: 0, bytes: 24, dtype: 'float32', shape: [2, 3] },
      joint_morph_chest_volume: { offset: 24, bytes: 24, dtype: 'float32', shape: [2, 3] },
    };
    const legacy = { morphs: ['height', 'chest_volume'], chunks: {} } as GnmManifest;
    expect(readJointMorphs(legacy, body.buffer, 2)).toEqual({});
    expect(() => readJointMorphs({ ...legacy, chunks }, body.buffer, 2)).toThrow(/Undeclared/);
    const complete = { ...legacy, chunks, jointMorphs: legacy.morphs };
    expect(() => readJointMorphs({ ...complete, jointMorphs: ['height'] }, body.buffer, 2)).toThrow(/Incomplete/);
    expect(() => readJointMorphs({ ...complete, chunks: { joint_morph_height: chunks.joint_morph_height } }, body.buffer, 2)).toThrow(/Incomplete/);
    expect([...readJointMorphs(complete, body.buffer, 2).chest_volume]).toEqual([...chest]);
    body[6] = NaN;
    expect(() => readJointMorphs(complete, body.buffer, 2)).toThrow(/Non-finite/);
  });
});
