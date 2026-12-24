import { describe,expect,it } from 'vitest';
import { resolveHairControls,nativeStrandCount,presetHairLength } from '../src/contract/hairControls';
describe('hair control semantics',()=>{
  it('separates authored density zero from explicit absence',()=>{
    expect(nativeStrandCount(resolveHairControls({}))).toBe(0);
    expect(nativeStrandCount(resolveHairControls({hair_detail:'native_strands',hair_density:0}))).toBe(54000);
    expect(nativeStrandCount(resolveHairControls({hair_detail:'native_strands',hair_density:.5}))).toBe(60000);
    expect(nativeStrandCount(resolveHairControls({hair_detail:'native_strands'}))).toBe(120000);
    expect(nativeStrandCount(resolveHairControls({hair_detail:'native_strands',hair_present:false}))).toBe(0);
    expect(presetHairLength('short_textured')).toBeCloseTo(.035);
  });
  it('rejects invalid explicit control values',()=>{
    expect(()=>resolveHairControls({hair_density:NaN})).toThrow();
    expect(()=>resolveHairControls({hair_length_m:.1})).toThrow();
    expect(()=>resolveHairControls({hair_detail:'native_strands',hair_length_m:.31})).toThrow();
  });
});
