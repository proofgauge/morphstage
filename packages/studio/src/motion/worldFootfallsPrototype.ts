/* Independent world-space sole-reference event planner. No body or IK. */
import { RouteTrajectory } from './routeTrajectoryPrototype';

type Side = 'left' | 'right';
type Vec = readonly [number, number, number];
export interface SoleReference {
  readonly position: Vec; readonly yaw_rad: number; readonly station_m: number; readonly land_time_s: number;
}
export interface FootfallEvent {
  readonly side: Side; readonly kind: 'move' | 'pivot';
  readonly lift_time_s: number; readonly land_time_s: number;
  readonly lift_distance_m: number; readonly land_distance_m: number;
  readonly previous: SoleReference; readonly target: SoleReference;
}
const EPS = 1e-8, TAU = 2 * Math.PI, MAX_PRIMITIVES = 512, MAX_EVENTS = 4096, MAX_TRIALS = 24;
const DEFAULTS = { min_step_m: .25, max_step_m: .65, preferred_step_m: .5,
  lateral_m: .10, min_swing_s: .14, max_swing_s: .8, double_support_s: .04,
  swing_fraction: .75, max_swing_reach_m: 1.45, max_stance_span_m: .9,
  max_root_reach_m: .95, max_foot_yaw_rad: 1.2, pivot_yaw_rad: .9, foot_margin_m: .05, max_walk_speed_mps: 2 };
type Config = typeof DEFAULTS & { foot_corridor_m: number };
export type FootfallSettings = Partial<typeof DEFAULTS> & { foot_corridor_m: number; mode?: string; lead_foot?: Side };
type Feet = Record<Side, SoleReference>;
type MoveJob = {kind:'move'; t0:number; t1:number; s0:number; s1:number};
type PivotJob = {kind:'pivot'; t0:number; t1:number; s:number; delta:number};
type Job = MoveJob | PivotJob;
type Block = {s0:number; s1:number; steps:number; phase0:number};
type FootState = { state:'stance'|'swing'; anchor:SoleReference|null; from:SoleReference|null; target:SoleReference|null; progress:number|null };
export class FootfallPlanError extends Error {}
const other = (side: Side): Side => side === 'left' ? 'right' : 'left';
const xzDistance = (a: Vec, b: Vec) => Math.hypot(a[0]-b[0],a[2]-b[2]);
function config(settings: FootfallSettings): [Config,Side] {
  if (!settings || typeof settings!=='object' || !('foot_corridor_m' in settings)) throw new FootfallPlanError('An explicit world foot corridor is required');
  if ((('mode' in settings)?settings.mode:'walk')!=='walk') throw new FootfallPlanError('Run flight is a separate unsupported contact contract');
  const out: Config={...DEFAULTS,foot_corridor_m:settings.foot_corridor_m};
  for (const key of Object.keys(DEFAULTS) as (keyof typeof DEFAULTS)[]) if(key in settings) out[key]=settings[key]!;
  for(const [key,v] of Object.entries(out)) if(typeof v!=='number'||!Number.isFinite(v)||v<=0) throw new FootfallPlanError('Invalid '+key);
  if(!(out.min_step_m<=out.preferred_step_m&&out.preferred_step_m<=out.max_step_m))throw new FootfallPlanError('Invalid step interval');
  if(out.min_swing_s>out.max_swing_s||out.swing_fraction>1)throw new FootfallPlanError('Invalid swing interval');
  if(out.foot_corridor_m<=out.foot_margin_m)throw new FootfallPlanError('No room for foot margin');
  const lead=('lead_foot' in settings)?settings.lead_foot:'left';
  if(lead!=='left'&&lead!=='right')throw new FootfallPlanError('Invalid lead foot');
  return [out,lead];
}
function distanceToPolyline(point:Vec,route:RouteTrajectory) {
  const x=point[0],z=point[2];let best=Infinity;
  for(let i=0;i<route.points.length-1;i++){
    const a=route.points[i].xz,b=route.points[i+1].xz,dx=b[0]-a[0],dz=b[1]-a[1],length2=dx*dx+dz*dz;
    if(length2<=0)continue;
    const u=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/length2));
    best=Math.min(best,Math.hypot(x-a[0]-u*dx,z-a[1]-u*dz));
  }
  return best;
}

/** Exact Boolean radius queries. A prior witness changes only search order. */
class PolylineCorridor {
  private last=0;
  private readonly safe: boolean;
  constructor(private readonly route:RouteTrajectory){
    this.safe=Object.getPrototypeOf(route)===RouteTrajectory.prototype&&
      route.points.every(p=>p.xz.every(v=>Math.abs(v)<=1e100));
  }
  eligible(point:Vec){
    return this.safe&&Math.abs(point[0])<=1e100&&Math.abs(point[2])<=1e100;
  }
  within(point:Vec,margin:number,limit:number,landing=false){
    // Preserve the old full-distance arithmetic outside the finite fast domain,
    // including its distinction between a landing rejection and swing acceptance.
    if(!this.eligible(point)){
      const value=distanceToPolyline(point,this.route)+margin;
      return landing?!(value>limit):value<=limit;
    }
    const [x,,z]=point,points=this.route.points,n=points.length-1;
    for(let offset=0;offset<n;offset++){
      const i=(this.last+offset)%n;
      const a=points[i].xz,b=points[i+1].xz,dx=b[0]-a[0],dz=b[1]-a[1],length2=dx*dx+dz*dz;
      if(length2<=0)continue;
      const u=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/length2));
      if(Math.hypot(x-a[0]-u*dx,z-a[1]-u*dz)+margin<=limit){
        this.last=i;return true;
      }
    }
    return false;
  }
}
function swingCorridor(route:RouteTrajectory,old:Vec,target:Vec,allowed:number,polyline?:PolylineCorridor) {
  const length=xzDistance(old,target),count=Math.max(1,Math.ceil(length/.02));
  if(count>512)return false;
  if(polyline&&!(polyline.eligible(old)&&polyline.eligible(target)))polyline=undefined;
  let bound=0;
  for(let i=0;i<=count;i++){
    const u=i/count,point:Vec=[old[0]+u*(target[0]-old[0]),0,old[2]+u*(target[2]-old[2])];
    if(!polyline)bound=Math.max(bound,distanceToPolyline(point,route));
    else if(!polyline.within(point,length/(2*count),allowed+EPS))return false;
  }
  return polyline?true:bound+length/(2*count)<=allowed+EPS;
}
function maxRootReach(route:RouteTrajectory,anchor:Vec,a:number,b:number) {
  let worst=0;
  for(const q of route.primitives){
    const lo=Math.max(a,q.s0),hi=Math.min(b,q.s1);
    if(hi<lo)continue;
    for(const s of [lo,hi])worst=Math.max(worst,xzDistance(route.atDistance(s).position,anchor));
    if(q.kind==='arc'){
      const [x,z]=q.center!,dx=anchor[0]-x,dz=anchor[2]-z,start=Math.atan2(q.p0[1]-z,q.p0[0]-x);
      const opposite=Math.atan2(dz,dx)+Math.PI,phi=q.sign!*(opposite-start),angle=(phi%TAU+TAU)%TAU;
      if((lo-q.s0)/q.radius_m!-EPS<=angle&&angle<=(hi-q.s0)/q.radius_m!+EPS)
        worst=Math.max(worst,Math.hypot(dx,dz)+q.radius_m!);
    }
  }
  return worst;
}
const copyReference=(q:SoleReference):SoleReference=>({...q,position:[...q.position] as Vec});
const copyEvent=(q:FootfallEvent):FootfallEvent=>({...q,previous:copyReference(q.previous),target:copyReference(q.target)});

export class WorldFootfallPlan {
  readonly route: RouteTrajectory;
  readonly settings: Config;
  readonly events: readonly FootfallEvent[];
  private readonly initial: Feet;
  private readonly blocks: Block[]=[];
  private readonly totalSteps: number;
  private readonly perSide: Record<Side,FootfallEvent[]>;
  private readonly polyline: PolylineCorridor;

  constructor(route:RouteTrajectory,settings:FootfallSettings){
    if(!(route instanceof RouteTrajectory)||route.primitives.length>MAX_PRIMITIVES)throw new FootfallPlanError('Expected bounded ordered route prototype');
    this.route=route;this.polyline=new PolylineCorridor(route);
    const [c,lead]=config(settings);this.settings=c;
    const peak=Math.max(...route.timeline.filter(e=>e.state==='move').map(e=>Math.max(e.v0,e.v0+e.a*(e.t1-e.t0))));
    if(peak>c.max_walk_speed_mps+EPS)throw new FootfallPlanError('Route exceeds configured walk speed; explicit flight contract required');
    const deviation=Math.max(0,...route.corners.map(q=>q.deviation_m));
    if(deviation+c.lateral_m+c.foot_margin_m>c.foot_corridor_m+EPS)throw new FootfallPlanError('Insufficient explicit corridor for the lateral sole references');
    if(2*c.lateral_m>c.max_stance_span_m+EPS)throw new FootfallPlanError('Initial stance is too wide');
    this.initial={left:this.reference('left',0,0),right:this.reference('right',0,0)};
    let feet={...this.initial},nextSide=lead,phase=0;
    const events:FootfallEvent[]=[];
    for(const job of this.jobs()){
      if(job.kind==='move'){
        const [steps,newEvents,newFeet,next]=this.moveBlock(job,feet,nextSide,MAX_EVENTS-events.length);
        this.blocks.push({s0:job.s0,s1:job.s1,steps,phase0:phase});phase+=steps;
        events.push(...newEvents);feet=newFeet;nextSide=next;
      }else{
        const [newEvents,newFeet,next]=this.pivot(job,feet,nextSide,MAX_EVENTS-events.length);
        events.push(...newEvents);feet=newFeet;nextSide=next;
      }
      if(events.length>MAX_EVENTS)throw new FootfallPlanError('Footfall budget exceeded');
    }
    this.events=Object.freeze(events.map(e=>Object.freeze(e)));this.totalSteps=phase;
    this.perSide={left:events.filter(e=>e.side==='left'),right:events.filter(e=>e.side==='right')};
    this.validateStance();
  }

  private jobs():Job[]{
    const moves=new Map<number,{t0:number;t1:number}[]>(),jobs:Job[]=[];
    for(const event of this.route.timeline){
      if(event.state==='move'){
        const list=moves.get(event.primitive)??[];list.push(event);moves.set(event.primitive,list);
      }else if(event.state==='turn')jobs.push({kind:'pivot',t0:event.t0,t1:event.t1,s:event.s,delta:event.delta});
    }
    let first=0;
    for(let i=0;i<this.route.primitives.length;i++){
      const q=this.route.primitives[i];if(!q.stop_after)continue;
      const a=moves.get(first),b=moves.get(i);if(!a||!b)throw new FootfallPlanError('Missing movement interval');
      jobs.push({kind:'move',t0:a[0].t0,t1:b[b.length-1].t1,s0:this.route.primitives[first].s0,s1:q.s1});
      first=i+1;
    }
    return jobs.sort((a,b)=>a.t0-b.t0);
  }

  private reference(side:Side,t:number,s:number):SoleReference{
    const sample=this.route.at(t);
    if(Math.abs(sample.distance_m-s)>1e-7)throw new FootfallPlanError('Landing time/distance mismatch');
    const p=sample.position,yaw=sample.heading_rad,lateral=this.settings.lateral_m*(side==='left'?1:-1);
    const position=Object.freeze([p[0]+lateral*Math.cos(yaw),0,p[2]-lateral*Math.sin(yaw)] as const);
    if(!this.polyline.within(position,this.settings.foot_margin_m,this.settings.foot_corridor_m+EPS,true))
      throw new FootfallPlanError('Landing reference outside explicit corridor');
    return Object.freeze({position,yaw_rad:yaw,station_m:s,land_time_s:t});
  }

  private distanceTime(job:MoveJob,s:number){
    if(s<=job.s0)return job.t0;if(s>=job.s1)return job.t1;
    let lo=job.t0,hi=job.t1;
    for(let i=0;i<64;i++){const mid=(lo+hi)/2;if(this.route.at(mid).distance_m<s)lo=mid;else hi=mid;}
    return (lo+hi)/2;
  }

  private event(feet:Feet,side:Side,kind:'move'|'pivot',previousTime:number,touch:number,s:number):FootfallEvent{
    const c=this.settings,interval=touch-previousTime;
    const swing=Math.min(c.max_swing_s,interval*c.swing_fraction,interval-c.double_support_s);
    const lift=touch-swing;
    if(![interval,swing,lift].every(Number.isFinite)||swing<=0||swing<c.min_swing_s-EPS||!(previousTime<lift&&lift<touch))
      throw new FootfallPlanError('Insufficient time for swing and double support');
    const target=this.reference(side,touch,s),old=feet[side],opposite=feet[other(side)];
    if(xzDistance(old.position,target.position)>c.max_swing_reach_m+EPS)throw new FootfallPlanError('Sole target exceeds configured swing reach');
    if(Math.abs(target.yaw_rad-old.yaw_rad)>c.max_foot_yaw_rad+EPS)throw new FootfallPlanError('Sole target yaw exceeds configured step-turn bound');
    if(xzDistance(opposite.position,target.position)>c.max_stance_span_m+EPS)throw new FootfallPlanError('Double-support span exceeds configured limit');
    if(!swingCorridor(this.route,old.position,target.position,c.foot_corridor_m-c.foot_margin_m,this.polyline))throw new FootfallPlanError('Conservative swing chord leaves approved corridor');
    feet[side]=target;
    return {side,kind,lift_time_s:lift,land_time_s:touch,lift_distance_m:this.route.at(lift).distance_m,
      land_distance_m:s,previous:old,target};
  }

  private moveBlock(job:MoveJob,feet:Feet,lead:Side,remaining:number):[number,FootfallEvent[],Feet,Side]{
    const c=this.settings,length=job.s1-job.s0;
    const counts=[length/c.max_step_m,length/c.min_step_m,length/c.preferred_step_m];
    if(!counts.every(Number.isFinite))throw new FootfallPlanError('Non-finite bounded step count');
    const lo=Math.max(1,Math.ceil(counts[0]-EPS)),hi=Math.min(remaining,Math.floor(counts[1]+EPS));
    if(lo>hi)throw new FootfallPlanError('Stop-to-stop distance cannot fit bounded steps');
    const preferred=Math.floor(counts[2]+.5);
    const candidates=Array.from({length:hi-lo+1},(_,i)=>lo+i).sort((a,b)=>Math.abs(a-preferred)-Math.abs(b-preferred)||a-b).slice(0,MAX_TRIALS);
    let firstError:string|undefined;
    for(const n of candidates){
      let side=lead,previous=job.t0;const trialFeet={...feet},trial:FootfallEvent[]=[];
      try{
        for(let k=1;k<=n;k++){
          const station=k===n?job.s1:job.s0+length*k/n,touch=this.distanceTime(job,station);
          trial.push(this.event(trialFeet,side,'move',previous,touch,station));previous=touch;side=other(side);
        }
        return [n,trial,trialFeet,side];
      }catch(error){
        if(!(error instanceof FootfallPlanError))throw error;
        firstError??=error.message;
      }
    }
    throw new FootfallPlanError('No feasible bounded walk schedule: '+(firstError??'no candidate'));
  }

  private pivot(job:PivotJob,feet:Feet,side:Side,remaining:number):[FootfallEvent[],Feet,Side]{
    const turns=Math.abs(job.delta)/this.settings.pivot_yaw_rad;
    if(!Number.isFinite(turns)||turns>remaining)throw new FootfallPlanError('Pivot budget exceeded');
    const count=Math.max(2,2*Math.ceil(turns));
    if(count>remaining)throw new FootfallPlanError('Pivot budget exceeded');
    let previous=job.t0;const trial:FootfallEvent[]=[];feet={...feet};
    for(let k=1;k<=count;k++){
      const target=k/count;let lo=0,hi=1;
      for(let i=0;i<64;i++){const u=(lo+hi)/2;if(u*u*(3-2*u)<target)lo=u;else hi=u;}
      const touch=k===count?job.t1:job.t0+(job.t1-job.t0)*(lo+hi)/2;
      trial.push(this.event(feet,side,'pivot',previous,touch,job.s));previous=touch;side=other(side);
    }
    return [trial,feet,side];
  }

  private validateStance(){
    for(const side of ['left','right'] as const){
      let anchor=this.initial[side],start=0;
      for(const event of this.perSide[side]){
        this.stanceSpan(anchor,start,event.lift_time_s);anchor=event.target;start=event.land_time_s;
      }
      this.stanceSpan(anchor,start,this.route.duration_s);
    }
  }
  private stanceSpan(anchor:SoleReference,start:number,end:number){
    const a=this.route.at(start).distance_m,b=this.route.at(end).distance_m;
    if(maxRootReach(this.route,anchor.position,a,b)>this.settings.max_root_reach_m+EPS)
      throw new FootfallPlanError('World stance reference outside configured root reach');
  }
  private phase(distance:number){
    let phase=0;
    for(const b of this.blocks){
      if(distance>=b.s1)phase=b.phase0+b.steps;
      else if(distance>=b.s0){phase=b.phase0+b.steps*(distance-b.s0)/(b.s1-b.s0);break;}
    }
    return phase;
  }

  at(time_s:number){
    const route=this.route.at(time_s),t=route.time_s,feet={} as Record<Side,FootState>;
    for(const side of ['left','right'] as const){
      let anchor=this.initial[side],state:FootState|undefined;
      for(const event of this.perSide[side]){
        if(t<event.lift_time_s)break;
        if(t<event.land_time_s){
          state={state:'swing',anchor:null,from:copyReference(event.previous),target:copyReference(event.target),
            progress:(t-event.lift_time_s)/(event.land_time_s-event.lift_time_s)};break;
        }
        anchor=event.target;
      }
      feet[side]=state??{state:'stance',anchor:copyReference(anchor),from:null,target:null,progress:null};
    }
    const planted=(['left','right'] as const).filter(side=>feet[side].state==='stance');
    if(!planted.length)throw new Error('Walk planner must not produce flight');
    const step_phase=this.phase(route.distance_m);
    return {time_s:t,distance_m:route.distance_m,heading_rad:route.heading_rad,route_state:route.state,
      step_phase,phase_cycles:step_phase/2,support:planted.length===2?'double':planted[0],feet};
  }
  record(){
    return {initial:{left:copyReference(this.initial.left),right:copyReference(this.initial.right)},
      events:this.events.map(copyEvent),blocks:this.blocks.map(b=>({...b})),total_steps:this.totalSteps};
  }
}
