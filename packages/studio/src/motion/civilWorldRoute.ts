/* Independent bounded civilian world-route and sole-reference contract.
 * JSON-compatible data only. No actor, IK, cloth or production caller. */
import { RouteTrajectory } from './routeTrajectoryPrototype';
import type { RouteWaypoint, RouteSettings } from './routeTrajectoryPrototype';
import { WorldFootfallPlan } from './worldFootfallsPrototype';
import type { SoleReference } from './worldFootfallsPrototype';

export const CIVIL_WORLD_ROUTE_VERSION='morphstage.civil_world_route.v1';
const SPACE='local_xz_m', MAX_WAYPOINTS=64, MAX_POLYLINE_M=100, MAX_DURATION_S=180,
      MAX_SAMPLES=256, MAX_EVENTS=1024, MAX_XZ_M=10000, MAX_WALK_SPEED_MPS=2, EPS=1e-7;
const SIDES=['left','right'] as const;
type Side=typeof SIDES[number];
const TOP_KEYS=new Set(['version','coordinate_space','mode','waypoints','foot_corridor_m',
                        'lead_foot','route_settings','sample_times_s']);
const POINT_KEYS=new Set(['x','z','speed_mps','hold_s','stop','round_radius_m']);
const ROUTE_RANGES: Record<string,readonly [number,number]>={
  accel_mps2:[.1,3],decel_mps2:[.1,3],yaw_rate_rad_s:[.2,3],
  lateral_accel_mps2:[.1,3],corridor_m:[0,2],
};
type ErrorCode='INVALID_INPUT'|'INFEASIBLE'|'INVARIANT';
export class CivilWorldRouteError extends Error {
  constructor(public readonly code: ErrorCode,message:string){super(message);this.name='CivilWorldRouteError';}
}
function fail(message:string,code:ErrorCode='INVALID_INPUT'):never{
  throw new CivilWorldRouteError(code,message);
}
function obj(value:unknown,keys:Set<string>,label:string):Record<string,unknown>{
  if(!value||typeof value!=='object'||Array.isArray(value)||
     ![Object.prototype,null].includes(Object.getPrototypeOf(value)))
    fail('Invalid '+label+' object or unknown field');
  // Only own JSON data properties: do not read accessors or inherited keys.
  const result:Record<string,unknown>=Object.create(null);
  for(const k of Reflect.ownKeys(value)){
    if(typeof k!=='string'||!keys.has(k))fail('Invalid '+label+' object or unknown field');
    const d=Object.getOwnPropertyDescriptor(value,k);
    if(!d||!('value' in d)||!d.enumerable)fail('Invalid '+label+' data property');
    result[k]=d.value;
  }
  return result;
}
function num(x:unknown,label:string,lo:number,hi:number):number{
  if(typeof x!=='number'||!Number.isFinite(x)||x<lo||x>hi)fail('Invalid bounded '+label);
  return x;
}
function seq(x:unknown,label:string,lo:number,hi:number):unknown[]{
  if(!Array.isArray(x)||Object.getPrototypeOf(x)!==Array.prototype||x.length<lo||x.length>hi)
    fail('Invalid bounded '+label+' array');
  if(Reflect.ownKeys(x).length!==x.length+1)fail('Invalid '+label+' array fields');
  const values:unknown[]=[];
  for(let i=0;i<x.length;i++){
    const d=Object.getOwnPropertyDescriptor(x,String(i));
    if(!d||!('value' in d)||!d.enumerable)fail('Invalid '+label+' array element');
    values.push(d.value);
  }
  return values;
}
const get=(s:Record<string,unknown>,k:string,fallback:unknown)=>Object.hasOwn(s,k)?s[k]:fallback;
function normalize(spec:unknown){
  const s=obj(spec,TOP_KEYS,'civil route');
  if(s.version!==CIVIL_WORLD_ROUTE_VERSION||s.coordinate_space!==SPACE||s.mode!=='walk')
    fail('Explicit civil world route v1 / local XZ metres / walk required');
  const way=seq(s.waypoints,'waypoints',2,MAX_WAYPOINTS);
  const cfg:Partial<RouteSettings>={};
  for(const [k,v] of Object.entries(obj(get(s,'route_settings',{}),new Set(Object.keys(ROUTE_RANGES)),'route settings'))){
    cfg[k as keyof RouteSettings]=num(v,k,...ROUTE_RANGES[k]);
  }
  const foot=num(s.foot_corridor_m,'foot corridor metres',.15,5);
  const lead=get(s,'lead_foot','left');
  if(lead!=='left'&&lead!=='right')fail('Invalid lead foot');
  const points:Required<RouteWaypoint>[]=[];
  let distance=0,holdTotal=0;
  for(let i=0;i<way.length;i++){
    const p=obj(way[i],POINT_KEYS,'waypoint');
    const x=num(p.x,'X metres',-MAX_XZ_M,MAX_XZ_M),z=num(p.z,'Z metres',-MAX_XZ_M,MAX_XZ_M);
    const v=num(get(p,'speed_mps',1.4),'waypoint speed',.1,MAX_WALK_SPEED_MPS);
    const hold=num(get(p,'hold_s',0),'hold seconds',0,60),radius=num(get(p,'round_radius_m',0),'corner radius metres',0,5);
    const stop=get(p,'stop',false);
    if(typeof stop!=='boolean')fail('Waypoint stop must be boolean');
    if(radius>0&&(i===0||i===way.length-1||stop||hold>0||(cfg.corridor_m??0)<=0))
      fail('A rounded interior corner requires an explicit corridor and no stop/hold');
    if(points.length){
      const last=points[points.length-1],d=Math.hypot(x-last.x,z-last.z);
      if(d<.01)fail('Adjacent waypoints must be at least one centimetre apart');
      distance+=d;
    }
    holdTotal+=hold;
    if(distance>MAX_POLYLINE_M||holdTotal>120)fail('Route input exceeds distance or hold budget');
    points.push({x,z,speed_mps:v,hold_s:hold,stop,round_radius_m:radius});
  }
  const times=seq(get(s,'sample_times_s',[0]),'sample times',1,MAX_SAMPLES)
    .map(t=>num(t,'absolute sample seconds',0,MAX_DURATION_S));
  return {points,cfg,foot,lead:lead as Side,times,distance};
}
function finiteTree(x:unknown):void{
  if(typeof x==='number'){if(!Number.isFinite(x))fail('Nonfinite output','INVARIANT');}
  else if(Array.isArray(x)){for(const v of x)finiteTree(v);}
  else if(x&&typeof x==='object'){for(const v of Object.values(x))finiteTree(v);}
}
function invariant(found:boolean,label:string):void{
  if(!found)fail('Invalid planned sole contract: '+label,'INVARIANT');
}
const same=(a:number,b:number)=>Math.abs(a-b)<=EPS;
const equalReference=(a:SoleReference,b:SoleReference)=>
  a.position.every((x,i)=>x===b.position[i])&&a.station_m===b.station_m&&
  a.land_time_s===b.land_time_s&&a.yaw_rad===b.yaw_rad;
function validatePlan(route:RouteTrajectory,record:ReturnType<WorldFootfallPlan['record']>){
  invariant(record.events.length<=MAX_EVENTS,'event budget');
  const anchors={...record.initial};let lastLand=0,lastSide:Side|null=null;
  for(const e of record.events){
    const side=e.side;
    invariant(SIDES.includes(side)&&side!==lastSide&&(e.kind==='move'||e.kind==='pivot'),'alternating event');
    const t0=e.lift_time_s,t1=e.land_time_s;
    invariant(t0-lastLand>=.04-EPS&&0<=t0&&t0<t1&&t1<=route.duration_s+EPS,'double-support or clock');
    invariant(.14-EPS<=t1-t0&&t1-t0<=.8+EPS,'swing bounds');
    invariant(equalReference(e.previous,anchors[side]),'immutable previous world anchor');
    const target=e.target;
    invariant(target.position[1]===0&&same(target.land_time_s,t1)&&same(target.station_m,e.land_distance_m),'flat target reference');
    invariant(same(route.at(t0).distance_m,e.lift_distance_m)&&same(route.at(t1).distance_m,e.land_distance_m),'fixed route station/time');
    if(e.kind==='pivot')invariant(same(e.lift_distance_m,e.land_distance_m),'stationary pivot');
    const mid=route.at((t0+t1)/2);
    invariant(mid.state===(e.kind==='pivot'?'turn':'move'),'route/foot event assignment');
    anchors[side]=target;lastLand=t1;lastSide=side;
  }
  return anchors;
}
function sample(route:RouteTrajectory,plan:WorldFootfallPlan,t:number){
  const r=route.at(t),f=plan.at(t);
  invariant(same(r.time_s,t)&&same(f.time_s,t)&&same(r.distance_m,f.distance_m)&&same(r.heading_rad,f.heading_rad),'route/sample clock');
  invariant(r.position[1]===0&&0<=r.speed_mps&&r.speed_mps<=MAX_WALK_SPEED_MPS+EPS,'flat root / walk speed');
  const states=SIDES.filter(s=>f.feet[s].state==='stance');
  invariant(states.length>0&&f.support===(states.length===2?'double':states[0]),'no flight exact support');
  if(r.state==='hold'||r.state==='end')invariant(f.support==='double'&&r.speed_mps===0,'stationary double support');
  for(const s of SIDES){
    const q=f.feet[s];
    if(q.state==='stance')invariant(q.anchor!==null&&q.anchor.position[1]===0&&q.from===null&&q.target===null&&q.progress===null,'stance data');
    else invariant(q.state==='swing'&&q.anchor===null&&q.from!==null&&q.target!==null&&q.progress!==null&&0<=q.progress&&q.progress<1,'swing references only');
  }
  return {route:r,footfall:f};
}

export function planCivilWorldRoute(spec:unknown){
  const {points,cfg,foot,lead,times,distance}=normalize(spec);
  let route:RouteTrajectory,plan:WorldFootfallPlan;
  try{
    route=new RouteTrajectory(points,cfg);
    if(!(0<route.duration_s&&route.duration_s<=MAX_DURATION_S))fail('Route exceeds duration budget','INFEASIBLE');
    if(points.slice(1,-1).some((p,i)=>p.round_radius_m>0&&route.corners[i].mode!=='round'))
      fail('Requested rounded corner was not feasible','INFEASIBLE');
    if(times.some(t=>t>route.duration_s))fail('Sample outside exact route duration');
    plan=new WorldFootfallPlan(route,{foot_corridor_m:foot,lead_foot:lead,mode:'walk'});
  }catch(e){
    if(e instanceof CivilWorldRouteError)throw e;
    throw new CivilWorldRouteError('INFEASIBLE',e instanceof Error?e.message:'Invalid planned route');
  }
  const record=plan.record(),final=validatePlan(route,record);
  const peak=Math.max(...route.timeline.filter(e=>e.state==='move').map(e=>Math.max(e.v0,e.v0+e.a*(e.t1-e.t0))));
  invariant(0<peak&&peak<=MAX_WALK_SPEED_MPS+EPS,'planned peak speed');
  const intervals=route.timeline.map(e=>{
    const t0=e.t0,t1=e.t1;
    if(e.state==='hold')sample(route,plan,(t0+t1)/2);
    return {state:e.state,start_time_s:t0,end_time_s:t1,start_station_m:route.at(t0).distance_m,end_station_m:route.at(t1).distance_m};
  });
  const start=sample(route,plan,0),end=sample(route,plan,route.duration_s);
  invariant(SIDES.every(s=>end.footfall.feet[s].anchor!==null&&equalReference(end.footfall.feet[s].anchor!,final[s])),'terminal exact anchors');
  const shapes=route.primitives.map(p=>({kind:p.kind,start_xz_m:[...p.p0],end_xz_m:[...p.p1],
    start_station_m:p.s0,end_station_m:p.s1,speed_cap_mps:p.cap,
    heading_start_rad:p.h0,heading_end_rad:p.h1,center_xz_m:p.kind==='arc'?[...p.center!]:null,
    radius_m:p.radius_m??null}));
  const out={version:CIVIL_WORLD_ROUTE_VERSION,coordinate_space:SPACE,mode:'walk',
    scope:{planned_world_sole_references_only:true,actual_gnm_ik_accepted:false,natural_human_gait_accepted:false,
      terrain_or_swept_body_accepted:false,garment_physics_accepted:false,production_actor_integration:false},
    route:{distance_m:route.distance_m,duration_s:route.duration_s,input_polyline_length_m:distance,peak_speed_mps:peak,
      settings:{...route.settings},waypoints:points.map(p=>({...p})),corners:route.corners.map(x=>({...x})),centerline:shapes,intervals},
    footfall_settings:{...plan.settings,mode:'walk',lead_foot:lead},footfalls:record,start,end,samples:times.map(t=>sample(route,plan,t))};
  finiteTree(out);
  return out;
}
