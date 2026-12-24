import { describe, expect, it } from 'vitest';
import fixture from '../../../tests/fixtures/walk_ik.json';
import { footGeometry, planFoot, solveTwoBone, solveWalk, type V3 } from '../src/motion/walkIK';

const v = (a:number[]):V3 => [a[0],a[1],a[2]];
const close = (a:V3,b:V3) => a.forEach((x,i)=>expect(x).toBeCloseTo(b[i],8));
const distance=(a:V3,b:V3)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const legs = {
  left: footGeometry(v(fixture.left.hip),v(fixture.left.knee),v(fixture.left.ankle),v(fixture.left.toe),v(fixture.left.heel),v(fixture.left.forefoot),v(fixture.left.toe_tip)),
  right: footGeometry(v(fixture.right.hip),v(fixture.right.knee),v(fixture.right.ankle),v(fixture.right.toe),v(fixture.right.heel),v(fixture.right.forefoot),v(fixture.right.toe_tip)),
};
const {period,step,floor}=fixture;

describe('shared deterministic walk IK synthetic geometry',()=>{
  it('solves the same knee circle and rejects reach/plane failure',()=>{
    const i=fixture.ik;
    const {knee,flex}=solveTwoBone(v(i.hip),v(i.ankle),i.upper,i.lower);
    close(knee,v(i.expected_knee));
    expect(flex).toBeGreaterThan(0);
    expect(flex).toBeLessThan(150);
    expect(()=>solveTwoBone(v(i.hip),v(i.unreachable),i.upper,i.lower)).toThrow(/Unreachable/);
    expect(()=>solveTwoBone(v(i.hip),v(i.ankle),i.upper,i.lower,[0,-1,0])).toThrow(/Degenerate/);
    expect(()=>solveWalk(legs,0,period,2)).toThrow(/Unreachable/);
  });
  it('keeps exact heel and toe pivots, swing clearance, and both leg lengths',()=>{
    const start=planFoot(legs.left,0,'left'),flat=planFoot(legs.left,period*.25,'left'),late=planFoot(legs.left,period*.55,'left'),swing=planFoot(legs.left,period*.8,'left');
    close(start.target!,[.1,floor,.21]);
    expect(start.contact).toBe('heel');
    expect(start.landmarks.toe[1]).toBeGreaterThan(floor);
    expect(flat.landmarks.heel[1]).toBeCloseTo(floor,8);
    expect(flat.landmarks.toe[1]).toBeCloseTo(floor,8);
    close(late.target!,[.1,floor,.47]);
    close(late.landmarks.toe,late.target!);
    expect(late.landmarks.heel[1]).toBeGreaterThan(floor);
    expect(late.toeRelativeAngle).toBeLessThan(0);
    expect(swing.contact).toBeNull();
    expect(Math.min(...Object.values(swing.landmarks).map(p=>p[1]))).toBeGreaterThanOrEqual(floor+.045-1e-9);
    const next=planFoot(legs.left,period,'left');
    close(next.target!,[.1,floor,.21+2*step]);
    const both=solveWalk(legs,period*.05).legs;
    expect(both.left.contact).toBe('heel');
    expect(both.right.contact).toBe('toe');
    for(const u of fixture.phases){
      const p=solveWalk(legs,period*u).legs;
      for(const side of ['left','right'] as const){
        expect(distance(p[side].knee,p[side].hip)).toBeCloseTo(legs[side].lengths[0],8);
        expect(distance(p[side].ankle,p[side].knee)).toBeCloseTo(legs[side].lengths[1],8);
        const contact=p[side].contact;
        if(contact) close(p[side].landmarks[contact],p[side].target!);
      }
    }
  });
  it('has no state carry and scheduled ankle motion is continuous',()=>{
    const a=solveWalk(legs,.83);
    solveWalk(legs,5);solveWalk(legs,0);
    expect(solveWalk(legs,.83)).toEqual(a);
    for(const u of [.10,.42,.60,1]){
      const before=planFoot(legs.left,period*(u-1e-5),'left');
      const after=planFoot(legs.left,period*(u+1e-5),'left');
      expect(distance(before.ankle,after.ankle)).toBeLessThan(1e-4);
    }
  });
});
