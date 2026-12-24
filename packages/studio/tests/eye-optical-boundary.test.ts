import * as THREE from 'three';
import { expect,it } from 'vitest';
import { opticalCosEdges,opticalWeights } from '../src/gnm/eyeOptics';
import { makeEyeOpticalMaterial, resetOpticalEyeTint } from '../src/gnm/eyeOpticalMaterial';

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
  expect(shader.fragmentShader).toContain('diffuseColor.rgb*=mix(mix(msEyeSclera,msEyeIris,msIris),msEyePupil,msPupil)');
  expect(shader.fragmentShader).toContain('roughnessFactor=mix(mix(0.18,0.22,msIris),0.28,msPupil)');
  expect(m.customProgramCacheKey()).toBe('morphstage-optical-boundary-v2');
  expect(m.map).toBeNull();
});

it('optical presentation tint is stable and restores normal without changing authored or legacy colors',()=>{
  const optics={directions:new Float32Array(0),angles:Float32Array.of(13.736858,22.330833)};
  const optical=makeEyeOpticalMaterial(optics,'#3d5c4a');
  const legacy=new THREE.MeshStandardMaterial({color:'#aa3355',roughness:.22});
  const legacyGroup=[new THREE.MeshStandardMaterial({color:'#f4f1ea',roughness:.18}),legacy,
    new THREE.MeshStandardMaterial({color:'#050505',roughness:.28})];
  const originals=legacyGroup.map(m=>m.color.clone());
  const shader={uniforms:THREE.UniformsUtils.clone(THREE.ShaderLib.standard.uniforms),
    vertexShader:THREE.ShaderLib.standard.vertexShader,fragmentShader:THREE.ShaderLib.standard.fragmentShader};
  optical.onBeforeCompile(shader as Parameters<typeof optical.onBeforeCompile>[0],undefined as unknown as THREE.WebGLRenderer);
  const u=shader.uniforms as Record<string,{value:unknown}>;
  const normal=(u.msEyeIris.value as THREE.Color).clone();
  expect(optical.color.clone().multiply(normal)).toEqual(normal);
  for(let i=0;i<5;i++){
    resetOpticalEyeTint(optical);
    // Same operation previously applied by Humanoid's presentation traversal.
    optical.color.multiplyScalar(.22);
    expect(optical.color.r).toBeCloseTo(.22,12);
    expect(optical.color.clone().multiply(normal).r).toBeCloseTo(normal.r*.22,12);
    expect(u.msEyeIris.value).toEqual(normal);
  }
  resetOpticalEyeTint(optical);
  expect(optical.color.toArray()).toEqual([1,1,1]);
  expect(optical.color.clone().multiply(normal)).toEqual(normal);
  resetOpticalEyeTint(legacy);resetOpticalEyeTint(legacyGroup);
  expect(legacyGroup.map(m=>m.color)).toEqual(originals);
  expect(legacyGroup.map(m=>m.roughness)).toEqual([.18,.22,.28]);
  expect(optical.customProgramCacheKey()).toBe('morphstage-optical-boundary-v2');
  optical.dispose();legacyGroup.forEach(m=>m.dispose());
});
