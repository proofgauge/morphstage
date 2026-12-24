import { describe, expect, it } from 'vitest';
import { Color } from 'three';

describe('photoreal skin authored sRGB colors', () => {
  it('uses the same scene-linear values as Blender without a double conversion', () => {
    const color = new Color('#5c3317');
    expect(color.r).toBeCloseTo(0.10702310297826761, 6);
    expect(color.g).toBeCloseTo(0.033104766570885055, 6);
    expect(color.b).toBeCloseTo(0.008568125618069307, 6);
    expect(color.getHexString()).toBe('5c3317');
  });
});
