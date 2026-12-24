import { describe,it,expect } from 'vitest';
import { fabricSurfaceParameters,isTextile,textileMaterialParameters } from '../src/wardrobe/fabricReflectance';
import { FABRIC_SPECS } from '../src/humanoid/morphs';
import fixture from '../../../tests/fixtures/fabric_reflectance.json';
describe('photoreal textile reflectance',()=>{
  for(const row of fixture) it(row.name,()=>{
    if(!isTextile(row.fabric)) throw new Error('fixture fabric');
    const spec=FABRIC_SPECS[row.fabric], p=fabricSurfaceParameters(row.fabric,spec,row.wetness);
    for(const [k,v] of Object.entries(row.parameters)) expect(p[k as keyof typeof p]).toBeCloseTo(v,11);
    const m=textileMaterialParameters(row.fabric,spec,row.wetness,row.color,row.darken);
    expect(m.color.r).toBeCloseTo(row.linear_rgb[0],7);
    expect(m.color.g).toBeCloseTo(row.linear_rgb[1],7);
    expect(m.color.b).toBeCloseTo(row.linear_rgb[2],7);
    expect(m.specularIntensity).toBe(p.specular*2);
    expect(m.clearcoat).toBe(p.coat);
  });
  it('rejects non-textile and nonfinite wetness',()=>{
    for(const x of ['leather','metal','marble','unknown']) expect(isTextile(x)).toBe(false);
    for(const x of [NaN,Infinity,-Infinity]) expect(()=>fabricSurfaceParameters('cotton',FABRIC_SPECS.cotton,x)).toThrow();
  });
});
