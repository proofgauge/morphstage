import { describe, expect, it } from 'vitest';
import type { GnmAsset } from '../src/gnm/load';
import type { GarmentLayer } from '../src/wardrobe/build';
import { SHELL_LAYER_CLEARANCE } from '../src/wardrobe/collide';
import { fitSportWaistEase, SPORT_WAIST_FADE_M } from '../src/wardrobe/sportWaistEase';

function fixture() {
  const positions=Float32Array.from([0,.02,.06,.1,-.02].flatMap(y=>[-.01,.01].flatMap(x=>[x,y,0])));
  const n=positions.length/3, normals=new Float32Array(positions.length);
  for(let i=0;i<n;i++)normals[3*i+2]=1;
  const tri=Uint32Array.from([0,1,2,1,3,2,2,3,4,3,5,4,4,5,6,5,7,6]);
  const asset:GnmAsset={
    manifest:{schema:'fixture',vertexCount:n,triangleCount:tri.length/3,jointCount:0,jointNames:[],
      morphs:[],correctives:[],anatomy:[],chunks:{},parts:{}},
    positions,normals,uvs:new Float32Array(2*n),indices:tri,
    skinIndex:new Uint16Array(n*4),skinWeight:new Float32Array(n*4),jointBind:new Float32Array(0),
    jointParent:new Int16Array(0),morphs:{},correctives:{},anatomy:{},
    masks:{skin:new Uint8Array(n).fill(1),head:new Uint8Array(n)},parts:{},
    rig:{rom:{},scapulohumeral:{onset_deg:30,ratio:2}},
  };
  function layer(name:string,sources:number[],indices:Uint32Array):GarmentLayer{
    return {name,sources:Int32Array.from(sources),indices,
      positions:Float32Array.from(sources.flatMap(s=>[positions[s*3],positions[s*3+1],positions[s*3+2]+.02])),
      skinIndex:new Uint16Array(sources.length*4),skinWeight:new Float32Array(sources.length*4),
      colorKey:'primary',material:'fabric'};
  }
  return {asset,top:layer('top',[0,1,2,3,4,5,6,7],tri),
    bottom:layer('bottom',[8,9,0,1],Uint32Array.from([0,1,2,1,3,2])),layer};
}
describe('sport waist material ease',()=>{
  it('allocates the exact rest layer gap and fades from shared sources',()=>{
    const {asset,top,bottom}=fixture();
    const before=top.positions.slice(),under=bottom.positions.slice();
    const result=fitSportWaistEase(asset,asset.positions,top,bottom);
    expect(result[2]).toBeCloseTo(.02+SHELL_LAYER_CLEARANCE,7);
    expect(result[5]).toBeCloseTo(.02+SHELL_LAYER_CLEARANCE,7);
    const u=asset.positions[2*3+1]/SPORT_WAIST_FADE_M;
    expect(result[8]).toBeCloseTo(.02+SHELL_LAYER_CLEARANCE*(1-u*u*(3-2*u)),7);
    expect(result.slice(12)).toEqual(before.slice(12));
    expect(top.positions).toEqual(before);expect(bottom.positions).toEqual(under);
  });
  it('invalidates the neutral cached profile when shared source rows change',()=>{
    const {asset,top,bottom,layer}=fixture();
    asset.manifest.schema='morphstage.gnm.v1';
    const first=fitSportWaistEase(asset,asset.positions,top,bottom);
    expect(fitSportWaistEase(asset,asset.positions,top,bottom)).toEqual(first);
    const revised=layer('bottom',[8,9,2,3],bottom.indices);
    const next=fitSportWaistEase(asset,asset.positions,top,revised);
    expect(next[8]).toBeCloseTo(.02+SHELL_LAYER_CLEARANCE,7);
    expect(next[2]).toBeLessThan(first[2]);
    expect(fitSportWaistEase(asset,asset.positions,top,layer('bottom',[8,9],new Uint32Array(0)))).toEqual(top.positions);
  });
});
