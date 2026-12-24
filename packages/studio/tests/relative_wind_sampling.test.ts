import { describe, it, expect } from 'vitest';
import { sampleRootVelocity, windForce, resolveWind } from '../src/weather/fx';
import { evaluateAnimation } from '../src/motion/engine';

describe('authored relative wind', () => {
  const root = (t: number): [number,number,number] => [0.2*t,0.1*t,1.2*t];
  for (const t of [0, .001, .4, 1]) {
    it(`fixed derivative at ${t}`, () => {
      const v = sampleRootVelocity(root,t,root(t));
      [0.2,0.1,1.2].forEach((expected,i) => expect(v[i]).toBeCloseTo(expected,7));
      const still = resolveWind({strength:0,turbulence:.8});
      const force = windForce(still,t,v);
      [-.07,-.035,-.42].forEach((expected,i) => expect(force[i]).toBeCloseTo(expected,7));
      expect(windForce(still,t,[0,0,0])).toEqual([0,0,0]);
    });
  }
  it('caps motion and rejects invalid time/root',()=>{
    const fast = (t:number):[number,number,number] => [0,0,12*t];
    [0,0,3].forEach((v,i)=>expect(sampleRootVelocity(fast,.4,fast(.4))[i]).toBeCloseTo(v,7));
    expect(()=>sampleRootVelocity(root,-.1,root(0))).toThrow();
    expect(()=>sampleRootVelocity(()=>[0,0,NaN],.4,root(.4))).toThrow();
    expect(()=>sampleRootVelocity(()=>[0,0,0],.4,[1e308,0,0])).toThrow();
    const extreme=sampleRootVelocity(()=>[0,0,0],.4,[1e306,0,0]);
    expect(extreme.every(Number.isFinite)).toBe(true);
    expect(extreme[0]).toBeCloseTo(3,7);
  });
  it('same time regardless of 24/30/60 sampling or backwards seek',()=>{
    const walk = (t:number)=>evaluateAnimation('walk',t).root;
    const wind=resolveWind({direction_deg:40,strength:.4,gust:.3,turbulence:.25});
    const force=(t:number)=>windForce(wind,t,sampleRootVelocity(walk,t,walk(t)));
    const ref=force(.5);
    for(const fps of [24,30,60]){
      for(let i=0;i<fps;i++) force(i/fps);
      expect(force(.5)).toEqual(ref);
      expect(force(.5)).toEqual(ref);
    }
  });
  it('matches the complete reference wind formula including vertical velocity',()=>{
    const t=.7, angle=40*Math.PI/180;
    const wind=resolveWind({direction_deg:40,strength:.4,gust:.3,turbulence:.25});
    const strength=.4*(.65+.3*(.55+.45*Math.sin(t*1.7)+.2*Math.sin(t*3.3+.8)));
    const e=[Math.sin(angle)*strength-.07,.08*.25*Math.sin(t*2.4)*strength-.035,Math.cos(angle)*strength-.42];
    windForce(wind,t,[.2,.1,1.2]).forEach((value,i)=>expect(value).toBeCloseTo(e[i],7));
  });
});
