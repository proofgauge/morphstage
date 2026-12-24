import {describe,it,expect} from 'vitest';
import {facialDiffuseRatio} from '../src/gnm/facialDiffuse';
import fixture from '../../../tests/fixtures/facial_diffuse.json';
describe('bounded neutral diffuse ratio',()=>{
 it('matches the reference and leaves nonhead color exact',()=>{
  const r=facialDiffuseRatio(new Float32Array(fixture.positions),new Uint32Array(fixture.indices),fixture.head,fixture.skin);
  r.forEach((v,i)=>expect(v).toBeCloseTo(fixture.expected[i],6));
  for(let i=0;i<fixture.head.length;i++)if(!fixture.head[i]||!fixture.skin[i]) expect(Array.from(r.subarray(i*3,i*3+3))).toEqual([1,1,1])
 });
 it('rejects degenerate head area and invalid mesh',()=>{
  expect(()=>facialDiffuseRatio(new Float32Array(9),new Uint32Array([0,1,2]),[1,1,1],[1,1,1])).toThrow();
  expect(()=>facialDiffuseRatio(new Float32Array(9),new Uint32Array([0,1,4]),[1,1,1],[1,1,1])).toThrow();
 });
});
