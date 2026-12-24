/** Photoreal textile controls, mirrored by Blender's fabric_reflectance.py. */
import * as THREE from 'three';
import { assertWardrobeHex } from './colorContract';
const ABSORB = { linen: .85, wool: .7, silk: .55, cotton: .9, denim: .95 } as const;
export type Textile = keyof typeof ABSORB;
export function isTextile(fabric: string): fabric is Textile { return Object.hasOwn(ABSORB, fabric); }
export function fabricSurfaceParameters(fabric: Textile, spec: {roughness:number;sheen:number}, wetness: number) {
  if (!Number.isFinite(wetness) || !isTextile(fabric)) throw new Error('Invalid textile or wetness');
  const w=Math.min(1,Math.max(0,wetness)), a=ABSORB[fabric];
  return {
    roughness: Math.max(.12,spec.roughness-.28*w*a), metalness:0,
    specular: .2+.3*w, sheen:spec.sheen*(1-.6*w*a),
    sheen_roughness:.65, coat:.35*w*a, coat_roughness:.16, darken:.38*w*a,
  };
}
export function textileMaterialParameters(fabric: Textile, spec: {roughness:number;sheen:number}, wetness: number,
  authoredColor: string, darken: boolean) {
  const p=fabricSurfaceParameters(fabric,spec,wetness);
  // Decode sRGB after matching continuous attenuation, not an encoded RGB
  // passed directly to the linear-space material.
  assertWardrobeHex(authoredColor, 'authoredColor');
  const raw=authoredColor.slice(1);
  const s=raw.length===3?raw.split('').map(c=>c+c).join(''):raw;
  const f=darken?1-p.darken:1;
  const color=new THREE.Color().setRGB(...([0,2,4].map(i=>parseInt(s.slice(i,i+2),16)/255*f) as [number,number,number]),THREE.SRGBColorSpace);
  // Three and Cycles are different BRDF implementations; comparable
  // parameter intent, not pixel-level optical equivalence.
  return {color,roughness:p.roughness,metalness:p.metalness,specularIntensity:p.specular*2,
    sheen:p.sheen,sheenColor:new THREE.Color(0xffffff),sheenRoughness:p.sheen_roughness,
    clearcoat:p.coat,clearcoatRoughness:p.coat_roughness};
}
