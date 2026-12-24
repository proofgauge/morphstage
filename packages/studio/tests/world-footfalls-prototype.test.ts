import { describe, expect, it } from 'vitest';
import fixture from '../../../tests/fixtures/world_footfalls_v1.json';
import { RouteTrajectory, type RouteSettings, type RouteWaypoint } from '../src/motion/routeTrajectoryPrototype';
import { WorldFootfallPlan, FootfallPlanError, type FootfallSettings } from '../src/motion/worldFootfallsPrototype';

type Expected = { total_steps?:number; pivot_count:number; first_land_time_s?:number; first_land_distance_m?:number;
  first_left_reference?:number[]; hold_s?:number; turn_angle_rad?:number; rounded?:boolean };
type Case = { id:string; waypoints:RouteWaypoint[]; route_settings?:Partial<RouteSettings>; foot_settings?:Partial<FootfallSettings>;
  expected?:Expected; message?:string };
const SIDES=['left','right'] as const,TOL=1e-8;
const close=(a:number,b:number,tol=TOL)=>expect(Math.abs(a-b)).toBeLessThanOrEqual(tol);
const dist=(a:readonly number[],b:readonly number[])=>Math.hypot(a[0]-b[0],a[2]-b[2]);
function quantized(value:unknown):unknown{
  if(value===null||typeof value==='boolean'||typeof value==='string')return value;
  if(typeof value==='number')return Math.floor(value*1e7+.5);
  if(Array.isArray(value))return value.map(quantized);
  const object=value as Record<string,unknown>;
  return Object.fromEntries(Object.keys(object).sort().map(key=>[key,quantized(object[key])]));
}
function build(c:Case):[RouteTrajectory,WorldFootfallPlan]{
  const route=new RouteTrajectory(c.waypoints,{...fixture.route_settings,...c.route_settings});
  return [route,new WorldFootfallPlan(route,{...fixture.foot_settings,...c.foot_settings})];
}
function corridor(p:readonly number[],points:RouteWaypoint[]){
  let best=Infinity;
  for(let i=0;i<points.length-1;i++){
    const a=points[i],b=points[i+1],dx=b.x-a.x,dz=b.z-a.z,l2=dx*dx+dz*dz;
    if(l2<=0)continue;
    const u=Math.max(0,Math.min(1,((p[0]-a.x)*dx+(p[2]-a.z)*dz)/l2));
    best=Math.min(best,Math.hypot(p[0]-a.x-u*dx,p[2]-a.z-u*dz));
  }
  return best;
}
describe('isolated world sole-reference footfall events',()=>{
  for(const item of fixture.cases as Case[])it(item.id,async()=>{
    const [route,plan]=build(item),c=plan.settings,record=plan.record(),expected=item.expected!;
    expect(fixture.version).toBe(1);
    if(expected.total_steps!==undefined)expect(record.total_steps).toBe(expected.total_steps);
    expect(plan.events.filter(e=>e.kind==='pivot')).toHaveLength(expected.pivot_count);
    if(expected.rounded)expect(route.primitives.some(p=>p.kind==='arc')).toBe(true);
    if(item.id==='straight'){
      const first=plan.events[0];
      expect(first.side).toBe('left');
      close(first.land_time_s,expected.first_land_time_s!);
      close(first.land_distance_m,expected.first_land_distance_m!);
      first.target.position.forEach((x,i)=>close(x,expected.first_left_reference![i]));
    }
    expect(plan.at(0).support).toBe('double');
    expect(plan.at(route.duration_s).support).toBe('double');
    expect(plan.at(-10)).toEqual(plan.at(0));
    expect(plan.at(route.duration_s+10)).toEqual(plan.at(route.duration_s));
    let lastLand=0,oldSide:string|null=null;
    const sole={...record.initial};
    for(const event of record.events){
      const side=event.side,previous=event.previous,target=event.target,lift=event.lift_time_s,land=event.land_time_s;
      expect(side).not.toBe(oldSide);expect(previous).toEqual(sole[side]);
      expect(lift-lastLand).toBeGreaterThanOrEqual(c.double_support_s-TOL);
      expect(land-lift).toBeGreaterThanOrEqual(c.min_swing_s-TOL);
      expect(land-lift).toBeLessThanOrEqual(c.max_swing_s+TOL);
      close(route.at(lift).distance_m,event.lift_distance_m);
      close(route.at(land).distance_m,event.land_distance_m);
      close(target.yaw_rad,route.at(land).heading_rad);close(target.position[1],0);
      expect(Math.abs(target.yaw_rad-previous.yaw_rad)).toBeLessThanOrEqual(c.max_foot_yaw_rad+TOL);
      expect(dist(previous.position,target.position)).toBeLessThanOrEqual(c.max_swing_reach_m+TOL);
      expect(corridor(target.position,item.waypoints)+c.foot_margin_m).toBeLessThanOrEqual(c.foot_corridor_m+TOL);
      for(let k=0;k<=40;k++){
        const p=previous.position.map((a,i)=>a+(target.position[i]-a)*k/40);
        expect(corridor(p,item.waypoints)+c.foot_margin_m).toBeLessThanOrEqual(c.foot_corridor_m+TOL);
      }
      const other=side==='left'?'right':'left';
      expect(dist(sole[other].position,target.position)).toBeLessThanOrEqual(c.max_stance_span_m+TOL);
      for(const u of [0,.1,.5,.9]){
        const sample=plan.at(lift+(land-lift)*u),foot=sample.feet[side];
        expect(sample.support).toBe(other);
        expect(sample.feet[other].anchor).toEqual(sole[other]);
        expect(foot.state).toBe('swing');expect(foot.anchor).toBeNull();
        expect(foot.from).toEqual(previous);expect(foot.target).toEqual(target);close(foot.progress!,u);
      }
      expect(plan.at(land).support).toBe('double');
      expect(plan.at(land).feet[side].anchor).toEqual(target);
      sole[side]=target;lastLand=land;oldSide=side;
    }
    const times=[...new Set([0,route.duration_s,...Array.from({length:Math.floor(route.duration_s*60)+1},(_,i)=>i/60),
      ...plan.events.flatMap(q=>[q.lift_time_s,q.land_time_s])])].sort((a,b)=>a-b);
    const before=times.map(t=>plan.at(t));let previous=before[0];
    before.forEach((out,i)=>{
      const t=times[i],planted=SIDES.filter(s=>out.feet[s].state==='stance');
      expect(out.step_phase+TOL).toBeGreaterThanOrEqual(previous.step_phase);
      expect(planted.length).toBeGreaterThan(0);
      for(const side of planted){
        const foot=out.feet[side],old=previous.feet[side];
        expect(dist(foot.anchor!.position,route.at(t).position)).toBeLessThanOrEqual(c.max_root_reach_m+TOL);
        if(old.state==='stance'&&!plan.events.some(e=>e.side===side&&previous.time_s<e.land_time_s&&e.land_time_s<=t))
          expect(foot.anchor).toEqual(old.anchor);
      }
      previous=out;
    });
    for(const e of route.timeline){
      if(e.state==='hold'){
        const held=[e.t0,(e.t0+e.t1)/2,e.t1].map(t=>plan.at(t));
        expect(held.every(h=>h.support==='double')).toBe(true);
        expect(held[0].feet).toEqual(held[1].feet);expect(held[1].feet).toEqual(held[2].feet);
        close(held[0].step_phase,held[1].step_phase);close(held[1].step_phase,held[2].step_phase);
      }else if(e.state==='turn'){
        const pivots=plan.events.filter(q=>q.kind==='pivot'&&e.t0<=q.lift_time_s&&q.lift_time_s<q.land_time_s&&q.land_time_s<=e.t1+TOL);
        expect(pivots.length).toBeGreaterThan(0);
        const start=plan.at(e.t0);
        for(const p of pivots){
          const sample=plan.at((p.lift_time_s+p.land_time_s)/2);
          expect(route.at(sample.time_s).position).toEqual(route.at(e.t0).position);
          close(sample.distance_m,start.distance_m);close(sample.step_phase,start.step_phase);
          expect(sample.support).not.toBe('double');
        }
        expect(plan.at(e.t1).support).toBe('double');
      }
    }
    expect(times.map(t=>plan.at(t))).toEqual(before);
    expect([...times].reverse().map(t=>plan.at(t)).reverse()).toEqual(before);
    for(let k=0;k<=Math.floor(route.duration_s*6);k++){
      const a=plan.at(k/6);
      expect(plan.at(4*k/24)).toEqual(a);expect(plan.at(5*k/30)).toEqual(a);expect(plan.at(10*k/60)).toEqual(a);
    }
    const parity={record,samples:Array.from({length:101},(_,i)=>plan.at(route.duration_s*i/100))};
    const bytes=new TextEncoder().encode(JSON.stringify(quantized(parity)));
    const digest=Array.from(new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',bytes)))
      .map(value=>value.toString(16).padStart(2,'0')).join('');
    console.log('FOOTFALL_PARITY',item.id,plan.events.length,digest);
    const mutable=record.events[0].target as {yaw_rad:number};
    mutable.yaw_rad+=100;
    expect(plan.record().events[0].target.yaw_rad).not.toBe(mutable.yaw_rad);
  });
  for(const item of fixture.reject as Case[])it('reject '+item.id,()=>{
    expect(()=>build(item)).toThrow(item.message!);
  });
  it('reject missing corridor, bad swing and null mode/lead',()=>{
    const [route]=build((fixture.cases as Case[])[0]);
    for(const config of [{},{foot_corridor_m:.4,min_swing_s:.9,max_swing_s:.1},
      {foot_corridor_m:.4,lead_foot:null},{foot_corridor_m:.4,mode:null}]){
      expect(()=>new WorldFootfallPlan(route,config as FootfallSettings)).toThrow(FootfallPlanError);
    }
  });
  it('reject extreme finite controls that cannot represent an event count or swing',()=>{
    const [straight]=build((fixture.cases as Case[])[0]);
    expect(()=>new WorldFootfallPlan(straight,{foot_corridor_m:.4,min_step_m:Number.MIN_VALUE})).toThrow('Non-finite bounded step count');
    expect(()=>new WorldFootfallPlan(straight,{foot_corridor_m:.4,min_swing_s:Number.MIN_VALUE,swing_fraction:Number.MIN_VALUE})).toThrow('Insufficient time');
    const [turn]=build((fixture.cases as Case[]).find(c=>c.id==='sharp_turn')!);
    expect(()=>new WorldFootfallPlan(turn,{foot_corridor_m:.4,pivot_yaw_rad:Number.MIN_VALUE})).toThrow('Pivot budget');
  });
});
