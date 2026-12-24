import * as THREE from 'three';
import { expect,it } from 'vitest';
import { opticalCosEdges,opticalWeights } from '../src/gnm/eyeOptics';
import { makeEyeOpticalMaterial } from '../src/gnm/eyeOpticalMaterial';

it('shares normalized angle weights with exact region endpoints and no texture',()=>{
  const a=Float32Array.of(13.736858,22.330833),edges=opticalCosEdges(a);
  const v=(angle:number)=>opticalWeights(Math.sin(angle*Math.PI/180),0,Math.cos(angle*Math.PI/180),edges);
  expect(v(10)).toEqual([0,0,1]);
  expect(v(18)).toEqual([0,1,0]);
  expect(v(30)).toEqual([1,0,0]);
  for(const [x,y] of [[edges[0],edges[1]],[edges[2],edges[3]]]){
    const z=(x+y)/2,w=opticalWeights(Math.sqrt(1-z*z),0,z,edges);
    expect(w.reduce((sum,u)=>sum+u,0)).toBeCloseTo(1,12);
    expect(w.some(q=>Math.abs(q-.5)<1e-8)).toBe(true);
  }
  expect(()=>opticalWeights(0,0,0,edges)).toThrow();
  for(const a of [[NaN,22],[14,13],[14,14.05],[14,181]])expect(()=>opticalCosEdges(Float32Array.from(a))).toThrow();
});

it('preserves authored linear colors and original region roughness in standard shader hooks',()=>{
  const optical={directions:new Float32Array(0),angles:Float32Array.of(13.736858,22.330833)};
  const m=makeEyeOpticalMaterial(optical,'#3d5c4a');
  const shader={uniforms:{...THREE.ShaderLib.standard.uniforms},vertexShader:THREE.ShaderLib.standard.vertexShader,
    fragmentShader:THREE.ShaderLib.standard.fragmentShader};
  m.onBeforeCompile(shader as Parameters<typeof m.onBeforeCompile>[0],undefined as unknown as THREE.WebGLRenderer);
  const u=shader.uniforms as Record<string,{value:unknown}>;
  expect(u.msEyeSclera.value).toEqual(new THREE.Color('#f4f1ea'));
  expect(u.msEyeIris.value).toEqual(new THREE.Color('#3d5c4a'));
  expect(u.msEyePupil.value).toEqual(new THREE.Color('#050505'));
  expect(shader.vertexShader).toContain('msEyeLocal = msEyeOptical;');
  expect(shader.fragmentShader).toContain('diffuseColor.rgb=mix(mix(msEyeSclera,msEyeIris,msIris),msEyePupil,msPupil)');
  expect(shader.fragmentShader).toContain('roughnessFactor=mix(mix(0.18,0.22,msIris),0.28,msPupil)');
  expect(m.customProgramCacheKey()).toBe('morphstage-optical-boundary-v1');
  expect(m.map).toBeNull();
});
