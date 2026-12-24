import { expect, it } from 'vitest';
import type { GnmAsset } from '../src/gnm/load';
import type { GarmentLayer } from '../src/wardrobe/build';
import { buildContinuousHem, poseContinuousHem, sportHemSurface } from '../src/wardrobe/sportContinuousHem';

function fixture() {
  const n=12, data:number[]=[], faces:number[][]=[];
  for (const y of [.89,.926,.946,.974,1.02]) for (let i=0;i<n;i++) {
    const angle=2*Math.PI*i/n;
    data.push(.18*Math.cos(angle),y+.010*Math.sin(3*angle),.14*Math.sin(angle));
  }
  const positions=Float32Array.from(data);
  for(let level=0;level<4;level++) for(let i=0;i<n;i++) {
    const a=level*n+i,b=level*n+(i+1)%n;
    faces.push([a,a+n,b],[b,a+n,b+n]);
  }
  const asset={
    positions,parts:{skin:Uint32Array.from(faces.flat())},manifest:{jointNames:['hips','spine_1']},
    jointBind:Float32Array.of(0,.895,0,0,.995,0),jointMorphs:{test:new Float32Array(6)},
  } as unknown as GnmAsset;
  const make=(name:string,threshold:number,above:boolean,scale:number) => {
    const chosen=faces.filter(t=>{
      const h=t.reduce((sum,i)=>sum+positions[i*3+1],0)/3;
      return above?h>threshold:h<threshold;
    });
    const src=Array.from(new Set(chosen.flat())).sort((a,b)=>a-b);
    const idx=new Map(src.map((s,i)=>[s,i]));
    const layer={
      name,sources:Int32Array.from(src),indices:Uint32Array.from(chosen.flat(),i=>idx.get(i)!),
      positions:Float32Array.from(src.flatMap(i=>[scale*positions[3*i],positions[3*i+1],scale*positions[3*i+2]])),
    } as GarmentLayer;
    return {layer,posed:layer.positions};
  };
  return {asset,top:make('top',.94,true,1.08),lower:make('bottom',.98,false,1.01)};
}

it('clips a single closed edge without editing physical positions or retaining loose vertices',()=>{
  const {asset,top,lower}=fixture(), original=top.posed.slice(), inner=lower.posed.slice();
  const plan=buildContinuousHem(asset,top.layer,lower.layer);
  expect(plan.cuts.length).toBeGreaterThanOrEqual(12);
  const out=poseContinuousHem(plan,top.posed,lower.posed);
  const firstGenerated=top.posed.length/3+plan.ext.length;
  for(let i=0;i<plan.displayRows.length;i++) if(plan.displayRows[i]>=firstGenerated) {
    expect(out.positions[3*i+1]).toBeCloseTo(.94,6);
  }
  expect(new Set(out.indices).size).toBe(out.positions.length/3);
  expect(sportHemSurface(asset,'sport_set',[top,lower])).toEqual(out);
  expect(sportHemSurface({...asset,jointMorphs:undefined},'sport_set',[top,lower])).toBeUndefined();
  expect(sportHemSurface(asset,'casual_tee_jeans',[top,lower])).toBeUndefined();
  expect(top.posed).toEqual(original);expect(lower.posed).toEqual(inner);
});

it('follows the same translated material without swimming the cut through the torso',()=>{
  const {asset,top,lower}=fixture();
  const plan=buildContinuousHem(asset,top.layer,lower.layer), a=poseContinuousHem(plan,top.posed,lower.posed);
  const delta=[.10,.22,-.15];
  const moved=(p:Float32Array)=>Float32Array.from(p,(v,i)=>v+delta[i%3]);
  const b=poseContinuousHem(plan,moved(top.posed),moved(lower.posed));
  expect(b.indices).toEqual(a.indices);
  for(let i=0;i<a.positions.length;i++) expect(b.positions[i]).toBeCloseTo(a.positions[i]+delta[i%3],6);
});
