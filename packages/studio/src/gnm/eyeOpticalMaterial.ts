import * as THREE from 'three';
import { opticalCosEdges, type EyeOptics } from './eyeOptics';

const opticalMaterials = new WeakSet<THREE.Material>();

/** The standard diffuse color is a presentation tint, never the authored iris. */
export function resetOpticalEyeTint(material: THREE.Material | THREE.Material[]): void {
  if (!Array.isArray(material) && opticalMaterials.has(material)) {
    (material as THREE.MeshStandardMaterial).color.setRGB(1,1,1);
  }
}

// Only boundary mixing changes. The endpoint palette and roughness are
// the existing MeshStandard materials, not a new iris texture.
export function makeEyeOpticalMaterial(optics: EyeOptics, irisColor: string): THREE.MeshStandardMaterial {
  const material=new THREE.MeshStandardMaterial({color:'#ffffff',roughness:.22});
  opticalMaterials.add(material);
  const e=opticalCosEdges(optics.angles);
  const replace=(source:string,anchor:string,code:string)=>{
    if(source.split(anchor).length!==2)throw new Error('Unsupported Studio optical shader anchor');
    return source.replace(anchor,anchor+'\n'+code);
  };
  material.onBeforeCompile=(shader)=>{
    shader.uniforms.msEyeEdges={value:new THREE.Vector4(...Array.from(e) as [number,number,number,number])};
    shader.uniforms.msEyeSclera={value:new THREE.Color('#f4f1ea')};
    shader.uniforms.msEyeIris={value:new THREE.Color(irisColor)};
    shader.uniforms.msEyePupil={value:new THREE.Color('#050505')};
    shader.vertexShader=replace(shader.vertexShader,'#include <common>',
      'attribute vec3 msEyeOptical; varying vec3 msEyeLocal;');
    shader.vertexShader=replace(shader.vertexShader,'#include <begin_vertex>',
      'msEyeLocal = msEyeOptical;');
    shader.fragmentShader=replace(shader.fragmentShader,'#include <common>',`
      varying vec3 msEyeLocal;
      uniform vec4 msEyeEdges;
      uniform vec3 msEyeSclera, msEyeIris, msEyePupil;
      float msEyeWeight(float z, float lo, float hi) {
        float t=clamp((z-lo)/(hi-lo),0.0,1.0);
        return t*t*t*(t*(t*6.0-15.0)+10.0);
      }`);
    shader.fragmentShader=replace(shader.fragmentShader,'#include <color_fragment>',`
      float msEyeZ=normalize(msEyeLocal).z;
      float msPupil=msEyeWeight(msEyeZ,msEyeEdges.x,msEyeEdges.y);
      float msIris=msEyeWeight(msEyeZ,msEyeEdges.z,msEyeEdges.w);
      diffuseColor.rgb*=mix(mix(msEyeSclera,msEyeIris,msIris),msEyePupil,msPupil);
    `);
    shader.fragmentShader=replace(shader.fragmentShader,'#include <roughnessmap_fragment>',
      'roughnessFactor=mix(mix(0.18,0.22,msIris),0.28,msPupil);');
  };
  material.customProgramCacheKey=()=> 'morphstage-optical-boundary-v2';
  return material;
}
