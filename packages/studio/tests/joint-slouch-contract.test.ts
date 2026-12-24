import { describe, expect, it } from 'vitest';
import { validateJointSlouch } from '../src/gnm/load';

describe('offline experimental slouch endpoint contract', () => {
  const bind = new Float32Array([0, .95, .1, .1, 1.55, -.1]);
  const marker = {jointMorphSlouch: 'mesh-full-endpoint-v1'};
  const pitch = new Float32Array(bind);
  const y = Math.fround(bind[4] - Math.fround(1.05)), z = bind[5];
  pitch[4] = 1.05 + y*Math.cos(.28) - z*Math.sin(.28);
  pitch[5] = y*Math.sin(.28) + z*Math.cos(.28);
  const delta = new Float32Array(pitch.map((x,i) => x-bind[i]));
  it('validates exact authored endpoint and retains unmarked legacy data', () => {
    expect(() => validateJointSlouch(marker,bind,{posture_slouch:delta})).not.toThrow();
    expect(() => validateJointSlouch({},bind,{posture_slouch:new Float32Array(6)})).not.toThrow();
  });
  it('rejects unknown, absent, or unrelated marked endpoints', () => {
    expect(() => validateJointSlouch({jointMorphSlouch:'unknown'},bind,{posture_slouch:delta})).toThrow();
    expect(() => validateJointSlouch(marker,bind,{})).toThrow();
    expect(() => validateJointSlouch(marker,bind,{posture_slouch:new Float32Array(6)})).toThrow();
  });
});
