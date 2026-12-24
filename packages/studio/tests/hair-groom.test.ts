import { describe, it, expect } from 'vitest';
import fixture from '../../../tests/fixtures/hair_groom_pattern.json';
import spec from '../../../schema/hair-groom.json';
import { buildHairGroom, applyGroomWind, groomSurface } from '../src/wardrobe/hairGroom';
import type { GnmAsset } from '../src/gnm/load';

function fixtureAsset(): GnmAsset {
  const count=fixture.positions.length, jointCount=fixture.jointNames.length;
  return {
    manifest: {schema:'fixture',vertexCount:count,triangleCount:fixture.faces.length,jointCount,jointNames:fixture.jointNames,morphs:[],correctives:[],anatomy:[],chunks:{},parts:{}},
    positions:Float32Array.from(fixture.positions.flat()),normals:Float32Array.from(fixture.normals.flat()),
    uvs:new Float32Array(count*2),indices:Uint32Array.from(fixture.faces.flat()),
    skinIndex:Uint16Array.from(fixture.skinIndex.flat()),skinWeight:Float32Array.from(fixture.skinWeight.flat()),
    jointBind:Float32Array.from(fixture.jointBind.flat()),jointParent:new Int16Array(jointCount).fill(-1),
    morphs:{},correctives:{},anatomy:{},masks:{skin:Uint8Array.from(fixture.skin),head:Uint8Array.from(fixture.head)},parts:{},
    rig:{rom:{},scapulohumeral:{onset_deg:30,ratio:.33}},
  };
}

describe('neutral surface-bound hair groom',()=>{
  it('matches the shared source/coordinate oracle and preserves roots under changes of shape',()=>{
    const a=fixtureAsset(), ref=fixture.expected;
    const rest=a.positions.slice(), h=buildHairGroom(a,rest,'short_textured');
    const cap=ref.cap_sourced.length, stride=spec.rings*spec.sides;
    expect(h.sources.length).toBe(ref.vertex_count);
    expect(h.indices.length).toBe(ref.index_count);
    expect([...h.sources.slice(0,cap)]).toEqual(ref.cap_sourced);
    expect([...h.sources].filter((_,i)=>i>=cap&&(i-cap)%stride===0)).toEqual(ref.guide_roots);
    expect([...h.indices.slice(0,ref.indices_start.length)]).toEqual(ref.indices_start);
    expect([...h.sources].some(id=>[6,7,8,9].includes(id))).toBe(false);
    for(let i=0;i<rest.length;i+=3){rest[i]*=1.12;rest[i+1]+=.1;}
    const m=buildHairGroom(a,rest,'short_textured');
    expect(m.indices).toEqual(h.indices);expect(m.sources).toEqual(h.sources);expect(m.tip).toEqual(h.tip);
    for(const sample of ref.samples){
      const i=sample.i;
      for(let j=0;j<3;j++){
        expect(Math.abs(h.positions[3*i+j]-sample.p[j])).toBeLessThan(2e-6);
        expect(Math.abs(m.positions[3*i+j]-sample.morphed[j])).toBeLessThan(2e-6);
      }
      expect(h.tip[i]).toBeCloseTo(sample.weight,6); expect(h.sources[i]).toBe(sample.source);
    }
    expect(h.positions.every(Number.isFinite)).toBe(true);
    expect(h.indices.every(i=>i<h.sources.length)).toBe(true);
    const moved=applyGroomWind(h.positions,[.1,.05,-.2],.36,.25,h.tip);
    let nonzero=false;
    for(let i=0;i<h.tip.length;i++)for(let j=0;j<3;j++){
      const k=3*i+j;
      if(h.tip[i]===0) expect(moved[k]).toBe(h.positions[k]);
      else nonzero ||= moved[k]!==h.positions[k];
    }
    expect(nonzero).toBe(true);
    expect(()=>applyGroomWind(h.positions,[.1,.05,-.2],.36,.25,new Float32Array(h.tip.length).fill(NaN))).toThrow();
    expect(()=>buildHairGroom(a,rest,'short_textured',NaN)).toThrow();
  });
  it('uses the same bounded dielectric surface as offline hair',()=>{
    expect(groomSurface(0)).toEqual({roughness:.72,specular:.24,coat:0,coatRoughness:.32});
    expect(groomSurface(1)).toEqual({roughness:.48,specular:.38,coat:.28,coatRoughness:.32});
    expect(groomSurface(-1)).toEqual(groomSurface(0));
    expect(groomSurface(2)).toEqual(groomSurface(1));
    expect(groomSurface(.5).roughness).toBeCloseTo(.6,12);
    expect(()=>groomSurface(Infinity)).toThrow();
  });
  it('explicit native preview length alters geometry, not stable roots or preview clump count',()=>{
    const a=fixtureAsset();
    const short=buildHairGroom(a,a.positions,'short_textured',1,.01);
    const long=buildHairGroom(a,a.positions,'short_textured',1,.10);
    expect(short.guideCount).toBe(fixture.expected.guide_roots.length);
    expect(long.guideCount).toBe(short.guideCount);
    expect(long.sources).toEqual(short.sources);
    expect(long.indices).toEqual(short.indices);
    expect(long.positions).not.toEqual(short.positions);
    expect(()=>buildHairGroom(a,a.positions,'short_textured',1,.31)).toThrow();
  });
  it('density is bounded, monotonic and consistent for retained style IDs',()=>{
    const a=fixtureAsset(), before=a.masks.skin.slice();
    for(const style of Object.keys(spec.styles)){
      const results=[0,.5,1].map(d=>buildHairGroom(a,a.positions,style,d));
      expect(results[0].sources.length).toBeLessThanOrEqual(results[1].sources.length);
      expect(results[1].sources.length).toBeLessThan(results[2].sources.length);
      expect(results[2].positions.every(Number.isFinite)).toBe(true);
    }
    expect(a.masks.skin).toEqual(before);
  });
});
