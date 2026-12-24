import { describe, expect, it } from 'vitest';
import { eyeMaterialGroups } from '../src/gnm/eyeMaterials';

describe('GNM eye group material routing', () => {
  it('keeps every source triangle and groups sclera, iris and the actual pupil', () => {
    const faces = new Uint32Array([0,1,2, 2,3,4, 4,5,6, 1,4,7]);
    const iris = new Uint8Array([0,0,1,1,1,1,1,0]);
    const pupil = new Uint8Array([0,0,0,0,1,1,1,0]);
    const parts = eyeMaterialGroups(faces, iris, pupil);
    expect(parts.counts).toEqual([6,3,3]);
    expect(Array.from(parts.indices)).toEqual([0,1,2,1,4,7,2,3,4,4,5,6]);
    const legacy = eyeMaterialGroups(faces, iris);
    expect(legacy.counts).toEqual([6,6,0]);
    expect(Array.from(legacy.indices)).toEqual([0,1,2,1,4,7,2,3,4,4,5,6]);
    expect(() => eyeMaterialGroups(faces, iris, new Uint8Array(8).fill(1))).toThrow(/source material groups/);
  });
});
