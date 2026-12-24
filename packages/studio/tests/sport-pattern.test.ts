import { describe, expect, it } from 'vitest';
import fixture from '../../../tests/fixtures/sport_pattern.json';
import type { GnmAsset } from '../src/gnm/load';
import { buildWardrobe, resolveWardrobe } from '../src/wardrobe/build';
import { sportPatternFaces } from '../src/wardrobe/sportPattern';

function assetFixture(): GnmAsset {
  const count=fixture.positions.length;
  const normals=new Float32Array(3*count);
  for (let i=0;i<count;i+=1) normals[3*i+2]=1;
  return {
    manifest: { schema:'fixture',vertexCount:count,triangleCount:fixture.faces.length,
      jointCount:fixture.jointNames.length,jointNames:fixture.jointNames,morphs:[],correctives:[],anatomy:[],chunks:{},parts:{} },
    positions:new Float32Array(fixture.positions.flat()), normals, uvs:new Float32Array(count*2),
    indices:new Uint32Array(fixture.faces.flat()),
    skinIndex:new Uint16Array(fixture.skinIndex.flat()),skinWeight:new Float32Array(fixture.skinWeight.flat()),
    jointBind:new Float32Array(fixture.jointBind.flat()),jointParent:new Int16Array(fixture.jointNames.length).fill(-1),
    morphs:{},correctives:{},anatomy:{},masks:{skin:new Uint8Array(count).fill(1),head:new Uint8Array(fixture.headMask)},parts:{},
    rig:{rom:{},scapulohumeral:{onset_deg:30,ratio:2}},
  };
}
const selected=(mask: Uint8Array)=>Array.from(mask.keys()).filter(i=>Boolean(mask[i]));
const sources=(faces: number[])=>Array.from(new Set(faces.flatMap(i=>fixture.faces[i]))).sort((a,b)=>a-b);

describe('shared neutral sport patterns',()=>{
  it.each([0,.22,1] as const)('keeps proper collar/cuff/waist source masks at sleeve %s',length=>{
    const asset=assetFixture(), originalSkin=asset.masks.skin.slice(), originalHead=asset.masks.head.slice();
    const {top,bottom}=sportPatternFaces(asset,length);
    const expected=fixture.expectedTop[String(length) as keyof typeof fixture.expectedTop];
    expect(selected(top)).toEqual(expected);
    expect(selected(bottom)).toEqual(fixture.expectedBottom);
    const state=resolveWardrobe('sport_set','',{sleeve_length:length});
    const baseline=buildWardrobe(asset,asset.positions,state);
    const shifted=asset.positions.slice();
    for (let i=1;i<shifted.length;i+=3) shifted[i]+=.12;
    const moved=buildWardrobe(asset,shifted,state);
    for (const [name,ids] of [['top',expected],['bottom',fixture.expectedBottom]] as const) {
      const a=baseline.find(layer=>layer.name===name)!, b=moved.find(layer=>layer.name===name)!;
      expect(Array.from(a.sources!)).toEqual(sources(ids));
      expect(a.sources).toEqual(b.sources);
      expect(a.indices).toEqual(b.indices);
    }
    expect(asset.masks.skin).toEqual(originalSkin);
    expect(asset.masks.head).toEqual(originalHead);
  });
});
