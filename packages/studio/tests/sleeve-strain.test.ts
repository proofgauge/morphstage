import { describe, expect, it } from 'vitest';
import { raisedUpperArmMobility, relaxSleeveStrain } from '../src/wardrobe/sleeveStrain';

function fixture() {
  const reference = new Float32Array([0,1,0,.02,1,0,0,1.02,0,.02,1.02,0]);
  const baseline = reference.slice();
  baseline[5]=.008; baseline[11]=.005;
  return {reference,baseline,tris:new Uint32Array([0,1,2,1,3,2]),mobility:new Float64Array([0,1,0,1])};
}
const distance=(a: Float32Array,b: Float32Array)=>Math.sqrt(a.reduce((sum,v,i)=>sum+(v-b[i])**2,0));

describe('bounded post-collision business sleeve fitting',()=>{
  it('only moves upper-arm-dominant sources of physically elevated arms',()=>{
    const names=['hips','neck','left_shoulder','left_arm','left_elbow','right_shoulder','right_arm','right_elbow'];
    const joints=new Float32Array([0,1,0,0,2,0,.1,1.8,0,.2,1.8,0,.4,2.3,0,-.1,1.8,0,-.2,1.8,0,-.35,1.3,0]);
    const skin=new Uint16Array(20),weight=new Float32Array(20);
    [2,3,4,6,0].forEach((v,i)=>{skin[4*i]=v;weight[4*i]=1;});
    expect(Array.from(raisedUpperArmMobility(skin,weight,joints,names))).toEqual([1,1,0,0,0]);
    joints.set([.35,1.3,0],12);
    expect(Array.from(raisedUpperArmMobility(skin,weight,joints,names))).toEqual([0,0,0,0,0]);
  });
  it('reduces the same synthetic bulge without moving anchors or mutating the old mesh',()=>{
    const {reference,baseline,tris,mobility}=fixture();
    const old=baseline.slice();
    const result=relaxSleeveStrain(reference,baseline,tris,mobility,()=>true,()=>true);
    expect(distance(result,reference)).toBeLessThan(distance(baseline,reference));
    expect(result.slice(0,3)).toEqual(baseline.slice(0,3));
    expect(result.slice(6,9)).toEqual(baseline.slice(6,9));
    expect(baseline).toEqual(old);
    expect(relaxSleeveStrain(reference,baseline,tris,mobility,()=>true,()=>true)).toEqual(result);
  });
  it('retains the old mesh when source or triangle constraints reject the proposal',()=>{
    const {reference,baseline,tris,mobility}=fixture();
    expect(relaxSleeveStrain(reference,baseline,tris,mobility,()=>false,()=>true)).toEqual(baseline);
    expect(relaxSleeveStrain(reference,baseline,tris,mobility,()=>true,()=>false)).toEqual(baseline);
    expect(relaxSleeveStrain(reference,baseline,tris,new Float64Array(4),()=>true,()=>true)).toEqual(baseline);
  });
});
