/** Static Three r172 program assembly and adverse lifecycle witnesses.
 * No WebGL renderer, browser, frames, GPU, or actual assets.
 */
import * as THREE from 'three';
import { describe,expect,it } from 'vitest';
import { makeEyeOpticalMaterial } from '../src/gnm/eyeOpticalMaterial';

const optics={directions:new Float32Array(0),angles:Float32Array.of(13.736858,22.330833)};
function build(m:THREE.MeshStandardMaterial) {
  const shader={uniforms:THREE.UniformsUtils.clone(THREE.ShaderLib.standard.uniforms),
    vertexShader:THREE.ShaderLib.standard.vertexShader,
    fragmentShader:THREE.ShaderLib.standard.fragmentShader};
  m.onBeforeCompile(shader as Parameters<typeof m.onBeforeCompile>[0],undefined as unknown as THREE.WebGLRenderer);
  return shader;
}
const chunks=THREE.ShaderChunk as unknown as Record<string,string>;
function expand(src:string):string {
  return src.replace(/^[ \t]*#include +<([\w\d./]+)>/gm,(_whole,key:string)=>{
    if(!Object.hasOwn(chunks,key))throw Error('Unknown Three shader chunk '+key);
    return expand(chunks[key]);
  });
}
const count=(s:string,p:string)=>s.split(p).length-1;
describe('r172 assembly-only optical inspection',()=>{
  it('resolves stock ShaderLib includes and orders the injected stage variables',()=>{
    expect(THREE.REVISION).toBe('172');
    const m=makeEyeOpticalMaterial(optics,'#3d5c4a'),s=build(m);
    const v=expand(s.vertexShader),f=expand(s.fragmentShader);
    expect(v).not.toMatch(/#include +</);expect(f).not.toMatch(/#include +</);
    expect(count(v,'attribute vec3 msEyeOptical;')).toBe(1);
    expect(count(v,'varying vec3 msEyeLocal;')).toBe(1);
    expect(count(f,'varying vec3 msEyeLocal;')).toBe(1);
    expect(count(f,'float msEyeWeight(')).toBe(1);
    expect(v.indexOf('varying vec3 msEyeLocal;')).toBeLessThan(v.indexOf('void main()'));
    expect(v.indexOf('void main()')).toBeLessThan(v.indexOf('msEyeLocal = msEyeOptical;'));
    expect(f.indexOf('vec4 diffuseColor = vec4( diffuse, opacity );')).toBeLessThan(f.indexOf('float msPupil='));
    expect(f.indexOf('float msIris=')).toBeLessThan(f.indexOf('float roughnessFactor = roughness;'));
    expect(f.indexOf('float roughnessFactor = roughness;')).toBeLessThan(f.indexOf('roughnessFactor=mix('));
    expect(f.indexOf('roughnessFactor=mix(')).toBeLessThan(f.indexOf('material.roughness = max( roughnessFactor, 0.0525 )'));
    m.dispose();
  });
  it('same static program key does not share authored per-material uniform objects',()=>{
    const first=makeEyeOpticalMaterial(optics,'#3d5c4a'),second=makeEyeOpticalMaterial(optics,'#aa3355');
    const a=build(first),b=build(second);
    expect(first.customProgramCacheKey()).toBe(second.customProgramCacheKey());
    expect(a.fragmentShader).toBe(b.fragmentShader);
    expect(a.uniforms.msEyeIris).not.toBe(b.uniforms.msEyeIris);
    expect(a.uniforms.msEyeIris.value).toEqual(new THREE.Color('#3d5c4a'));
    expect(b.uniforms.msEyeIris.value).toEqual(new THREE.Color('#aa3355'));
    second.color.set('#ffffff');second.color.multiplyScalar(.22);
    // Known adverse witness: silhouette modifies diffuse uniform input,
    // but the extension currently overwrites it with unchanged eye palette.
    expect(second.color.r).toBeCloseTo(.22,8);
    expect(b.uniforms.msEyeIris.value).toEqual(new THREE.Color('#aa3355'));
    expect(b.fragmentShader).toContain('diffuseColor.rgb=mix(');
    expect(b.fragmentShader).not.toContain('diffuseColor.rgb*=mix(');
    first.dispose();second.dispose();
  });
  it('fails closed on unsupported shader anchors rather than silently opening a different program',()=>{
    const m=makeEyeOpticalMaterial(optics,'#3d5c4a');
    const s={uniforms:{},vertexShader:'void main(){}',fragmentShader:'void main(){}'};
    expect(()=>m.onBeforeCompile(s as Parameters<typeof m.onBeforeCompile>[0],undefined as unknown as THREE.WebGLRenderer)).toThrow(/Unsupported Studio optical shader anchor/);
    m.dispose();
  });
  it('adverse lifecycle witness: Object3D.clear only removes manual Three meshes',()=>{
    const root=new THREE.Group(),g=new THREE.BufferGeometry(),m=makeEyeOpticalMaterial(optics,'#3d5c4a');
    const mesh=new THREE.Mesh(g,m);let geometryDisposals=0,materialDisposals=0;
    g.addEventListener('dispose',()=>geometryDisposals++);
    m.addEventListener('dispose',()=>materialDisposals++);
    root.add(mesh);root.clear();
    expect(root.children.length).toBe(0);
    expect([geometryDisposals,materialDisposals]).toEqual([0,0]);
    g.dispose();m.dispose();
    expect([geometryDisposals,materialDisposals]).toEqual([1,1]);
  });
});
