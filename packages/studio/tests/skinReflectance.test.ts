import { describe, expect, it } from 'vitest';
import { MeshPhysicalMaterial } from 'three';
import { skinSurface } from '../src/gnm/skinReflectance';

describe('photoreal skin scalar preview', () => {
  it('uses dry substrate optics without a water film and bounded wet controls', () => {
    const dry = skinSurface(0);
    const mid = skinSurface(0.5);
    const wet = skinSurface(1);
    expect(dry.roughness).toBeCloseTo(0.5886132216855726, 10);
    expect(dry.ior).toBe(1.38);
    expect(dry.specularIntensity).toBe(0.936);
    expect(dry.clearcoat).toBe(0);
    expect(mid.clearcoat).toBe(0.4);
    expect(wet.clearcoat).toBe(0.8);
    expect(mid.roughness).toBeCloseTo(0.515036568974876, 10);
    expect(wet.roughness).toBeCloseTo(0.44145991626417946, 10);
    expect(skinSurface(-10)).toEqual(dry);
    expect(skinSurface(10)).toEqual(wet);
    expect(() => skinSurface(Number.NaN)).toThrow();
  });

  it('preserves authored color through real material updates', () => {
    const mat = new MeshPhysicalMaterial({ color: '#5c3317', ...skinSurface(0) });
    Object.assign(mat, skinSurface(0.8));
    expect(mat.color.getHexString()).toBe('5c3317');
    expect(mat.roughness).toBeCloseTo(0.4708905773484581, 10);
    expect(mat.clearcoat).toBeCloseTo(0.64, 10);
    expect(mat.ior).toBe(1.38);
    expect(mat.specularIntensity).toBe(0.936);
    mat.dispose();
  });
});
