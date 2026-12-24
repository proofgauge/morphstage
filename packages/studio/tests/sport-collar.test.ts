import { describe, expect, it } from 'vitest';
import fixture from '../../../tests/fixtures/sport_collar.json';
import { collarSources, collarBlend, fitSportCollar, COLLAR_TARGET_M } from '../src/wardrobe/sportCollar';
import type { GnmAsset } from '../src/gnm/load';
import type { GarmentLayer } from '../src/wardrobe/build';

const offset=.018+.15*.016;
function synthetic():{asset:GnmAsset;layer:GarmentLayer;selected:Uint8Array}{
  const n=fixture.positions.length,positions=Float32Array.from(fixture.positions.flat());
  const normals=new Float32Array(3*n);for(let i=0;i<n;i++)normals[3*i+2]=1;
  const selected=Uint8Array.from(fixture.selected);
  const asset:GnmAsset={
    manifest:{schema:'fixture',vertexCount:n,triangleCount:fixture.faces.length,jointCount:fixture.jointNames.length,jointNames:fixture.jointNames,morphs:[],correctives:[],anatomy:[],chunks:{},parts:{}},
    positions,normals,uvs:new Float32Array(2*n),indices:Uint32Array.from(fixture.faces.flat()),
    skinIndex:Uint16Array.from(fixture.skinIndex.flat()),skinWeight:Float32Array.from(fixture.skinWeight.flat()),
    jointBind:new Float32Array(3*fixture.jointNames.length),jointParent:new Int16Array(fixture.jointNames.length).fill(-1),morphs:{},correctives:{},anatomy:{},
    masks:{skin:new Uint8Array(n).fill(1),head:Uint8Array.from(fixture.headMask)},parts:{},rig:{rom:{},scapulohumeral:{onset_deg:30,ratio:2}},
  };
  const layer:GarmentLayer={name:'top',positions:positions.slice(0,3*(n-1)),
    indices:Uint32Array.from(fixture.faces.filter((_,i)=>selected[i]).flat()),
    sources:Int32Array.from({length:n-1},(_,i)=>i),skinIndex:asset.skinIndex.slice(0,4*(n-1)),skinWeight:asset.skinWeight.slice(0,4*(n-1)),colorKey:'primary',material:'fabric'};
  for(let i=2;i<layer.positions.length;i+=3)layer.positions[i]+=offset;
  return {asset,layer,selected};
}
describe('fitted anatomical sport collar',()=>{
  it('fits only the closed neck/head-cut boundary and its neutral material band',()=>{
    const {asset,layer,selected}=synthetic();
    expect([...collarSources(asset,selected)]).toEqual(fixture.collar);
    const blend=collarBlend(asset,layer,selected,2*offset);
    expect([...blend.slice(0,4)]).toEqual([1,1,1,1]);
    expect([...blend.slice(4,8)].every(w=>w>0&&w<1)).toBe(true);
    expect([...blend.slice(8)]).toEqual([0,0,0,0]);
    const before=layer.positions.slice(),fitted=fitSportCollar(asset,asset.positions,layer,selected,offset);
    for(let i=0;i<4;i++)expect(fitted[3*i+2]).toBeCloseTo(COLLAR_TARGET_M,7);
    expect(fitted.slice(24)).toEqual(before.slice(24));
    expect(layer.positions).toEqual(before);
    expect([...layer.sources!]).toEqual(Array.from({length:12},(_,i)=>i));
  });
  it('refuses an incomplete collar, retaining its original material',()=>{
    const {asset,layer,selected}=synthetic();
    selected[1]=0;
    expect([...collarSources(asset,selected)]).toEqual([]);
    expect(fitSportCollar(asset,asset.positions,layer,selected,offset)).toEqual(layer.positions);
  });
});
