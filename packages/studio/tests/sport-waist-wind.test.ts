import { describe, expect, it } from 'vitest';
import { materialWindYBounds, type GarmentLayer } from '../src/wardrobe/build';
import { linearBlendSkin } from '../src/gnm/lbs';
import { applyWindGarment } from '../src/weather/fx';

describe('waist ease uses the same original material envelope',()=>{
  it('reconstructs posed bounds from just the changed material rows',()=>{
    const bind=new Float32Array([0,0,0]), joints=new Float32Array([.12,.31,-.2]);
    const rot=[new Float32Array([1,0,0,0,1,0,0,0,1])];
    const old=new Float32Array([0,0,.1,.16,.8,-.1,.21,1,.11]);
    const positions=old.slice();positions[1]-=.02;positions[2]+=.014;
    const layer:GarmentLayer={
      name:'top',positions,indices:new Uint32Array([0,1,2]),
      skinIndex:new Uint16Array(12),skinWeight:new Float32Array([1,0,0,0,1,0,0,0,1,0,0,0]),
      colorKey:'primary',material:'fabric',
      windReference:{rows:new Int32Array([0]),positions:old.slice(0,3)},
    };
    const skin=(p:Float32Array)=>linearBlendSkin(p,bind,layer.skinIndex,layer.skinWeight,joints,rot);
    const prior=skin(old), posed=skin(positions);
    const ref=materialWindYBounds(layer,posed,joints,rot,bind);
    expect(ref).toEqual([prior[1],prior[7]]);
    const force:[number,number,number]=[.5,0,.2];
    const a=applyWindGarment(prior,force,.36,.2,1);
    const b=applyWindGarment(posed,force,.36,.2,1,ref);
    expect(b.slice(3)).toEqual(a.slice(3));
    expect(b.slice(0,3)).not.toEqual(a.slice(0,3));
    const raised=posed.slice();raised[1]=(ref?.[1]??0)+.01;
    expect([...applyWindGarment(raised,force,.36,.2,1,ref)].every(Number.isFinite)).toBe(true);
    expect(materialWindYBounds({...layer,windReference:undefined},posed,joints,rot,bind)).toBeUndefined();
  });
});
