import { it } from 'vitest';
import fixtureText from '../../../tests/fixtures/civil_world_route_v1.json?raw';
// Vite's JSON-to-JS transform can reinterpret __proto__ as a prototype
// setter and drop the hostile OWN key. Test the actual parsed JSON bytes.
const fixture=JSON.parse(fixtureText) as {cases:unknown;reject:unknown};
import { CivilWorldRouteError,planCivilWorldRoute } from '../src/motion/civilWorldRoute';
import { RouteTrajectory } from '../src/motion/routeTrajectoryPrototype';
import type { RouteWaypoint,RouteSettings } from '../src/motion/routeTrajectoryPrototype';
import { WorldFootfallPlan } from '../src/motion/worldFootfallsPrototype';

type Case={id:string;spec:Record<string,unknown>;expected:{pivot_count:number;total_steps:number;turn?:boolean;rounded?:boolean;hold_s?:number}};
type Rejection={id:string;patch:Record<string,unknown>;code:string};
const cases=fixture.cases as unknown as Case[],rejects=fixture.reject as unknown as Rejection[];
const SIDES=['left','right'] as const;
const check=(x:unknown,msg='assertion')=>{if(!x)throw new Error(msg)};
const equal=(a:unknown,b:unknown)=>JSON.stringify(a)===JSON.stringify(b);
const close=(a:number,b:number)=>Math.abs(a-b)<=1e-7;
function rejection(spec:unknown,code:string,id:string){
  try{planCivilWorldRoute(spec);}
  catch(e){check(e instanceof CivilWorldRouteError&&e.code===code,id+': '+String(e));return;}
  throw new Error('Unexpected accepted '+id);
}

it('strict independent map-like straight, turn, stop and rounded cases',()=>{
  for(const c of cases){
    const x=planCivilWorldRoute(c.spec),goal=c.expected,rec=x.footfalls;
    check(x.scope.planned_world_sole_references_only);
    check(!Object.entries(x.scope).some(([k,v])=>k!=='planned_world_sole_references_only'&&v));
    check(rec.total_steps===goal.total_steps,c.id);
    check(rec.events.filter(e=>e.kind==='pivot').length===goal.pivot_count,c.id);
    check(x.start.footfall.support==='double'&&x.end.footfall.support==='double');
    check(x.start.route.position[1]===0&&x.end.route.position[1]===0);
    check(x.route.peak_speed_mps>0&&x.route.peak_speed_mps<=2+1e-7);
    const ints=x.route.intervals;
    check(ints[0].start_time_s===0&&ints.at(-1)!.end_time_s===x.route.duration_s);
    for(let i=1;i<ints.length;i++){
      check(ints[i-1].end_time_s===ints[i].start_time_s);
      check(close(ints[i-1].end_station_m,ints[i].start_station_m));
    }
    if(goal.turn){
      const turn=ints.filter(e=>e.state==='turn');
      check(turn.length===1&&turn[0].start_station_m===turn[0].end_station_m);
      const q=turn[0],mid=(q.start_time_s+q.end_time_s)/2;
      const a=planCivilWorldRoute({...c.spec,sample_times_s:[q.start_time_s,mid,q.end_time_s]}).samples.map(s=>s.route);
      check(equal(a[0].position,a[1].position)&&equal(a[1].position,a[2].position));
      check(a.every(r=>r.speed_mps===0));
      check(close(Math.abs(a[2].heading_rad-a[0].heading_rad),Math.PI/2));
    }
    if(goal.hold_s){
      const hold=ints.filter(e=>e.state==='hold');
      check(hold.length===1&&close(hold[0].end_time_s-hold[0].start_time_s,goal.hold_s));
      const ss=planCivilWorldRoute({...c.spec,sample_times_s:[hold[0].start_time_s+.01,hold[0].end_time_s-.01]}).samples;
      check(ss.every(q=>q.footfall.support==='double'&&q.route.speed_mps===0));
      check(equal(ss[0].footfall.feet,ss[1].footfall.feet));
    }
    if(goal.rounded){
      check(x.route.corners[0].mode==='round');
      const arc=x.route.centerline.filter(p=>p.kind==='arc');
      check(arc.length===1&&close(arc[0].radius_m!,.8));
      check(arc[0].speed_cap_mps**2/arc[0].radius_m!<=1.5+1e-7);
      check(arc[0].speed_cap_mps/arc[0].radius_m!<=1.5+1e-7);
    }
  }
});
it('immutable exact world anchors at lift/land and repeated/backward absolute clock',()=>{
  for(const c of cases){
    const x=planCivilWorldRoute(c.spec),rec=x.footfalls,duration=x.route.duration_s;
    const times=[0,duration,0,...Array.from({length:101},(_,i)=>i===100?duration:duration*i/100)];
    for(const e of rec.events)
      times.push(e.lift_time_s-1e-6,e.lift_time_s,(e.lift_time_s+e.land_time_s)/2,e.land_time_s-1e-6,e.land_time_s);
    const y=planCivilWorldRoute({...c.spec,sample_times_s:times});
    check(equal(y.samples[0],y.samples[2])&&equal(y.footfalls,rec));
    for(let k=0;k<times.length;k++){
      const t=times[k],{route:r,footfall:f}=y.samples[k];
      check(r.time_s===t&&f.time_s===t&&r.distance_m===f.distance_m&&r.speed_mps<=2+1e-7);
      for(const side of SIDES){
        let anchor=rec.initial[side],swing:typeof rec.events[number]|undefined;
        for(const e of rec.events){
          if(e.side!==side)continue;
          if(t<e.lift_time_s)break;
          if(t<e.land_time_s){swing=e;break;}
          anchor=e.target;
        }
        const q=f.feet[side];
        if(!swing)check(q.state==='stance'&&equal(q.anchor,anchor));
        else check(q.state==='swing'&&equal(q.from,swing.previous)&&equal(q.target,swing.target));
      }
    }
    for(const e of rec.events){
      const side=e.side;
      const before=y.samples[times.indexOf(e.lift_time_s-1e-6)].footfall.feet[side];
      const at=y.samples[times.indexOf(e.lift_time_s)].footfall.feet[side];
      const land=y.samples[times.indexOf(e.land_time_s)].footfall.feet[side];
      check(equal(before.anchor,e.previous)&&at.state==='swing'&&at.progress===0);
      check(land.state==='stance'&&equal(land.anchor,e.target));
    }
  }
});
it('rejects non-JSON shapes, malformed inputs, run and budgets before planning',()=>{
  const base=cases[0].spec;
  for(const r of rejects){
    if(r.id==='prototype_key'){
      check(Object.hasOwn(r.patch,'__proto__'),'fixture own __proto__ key must survive loading');
      check(Object.getPrototypeOf(r.patch)===Object.prototype,'fixture must still have ordinary JSON prototype');
      check(Object.hasOwn({...base,...r.patch},'__proto__'),'spread must preserve hostile own key');
    }
    rejection({...base,...r.patch},r.code,r.id);
  }
  for(const patch of [
    {sample_times_s:[NaN]},{sample_times_s:[Infinity]},{sample_times_s:[true]},
    {sample_times_s:Array(257).fill(0)},{waypoints:Array.from({length:65},(_,i)=>({x:i,z:0}))},
    {waypoints:[{x:1e100,z:0},{x:1,z:0}]},{foot_corridor_m:null},
    {route_settings:{corridor_m:'0.1'}},{route_settings:JSON.parse('{"__proto__":{}}')},JSON.parse('{"__proto__":{"polluted":true}}'),
    {waypoints:[{x:0,z:0,constructor:0},{x:0,z:4}]},{sample_times_s:new Array(2)},
  ])rejection({...base,...patch},'INVALID_INPUT','direct malformed');
  let getterInvoked=false;
  const getter={...base};
  Object.defineProperty(getter,'waypoints',{enumerable:true,get(){getterInvoked=true;throw Error('must not execute');}});
  rejection(getter,'INVALID_INPUT','accessor');
  check(!getterInvoked);
  const inherited=Object.assign(Object.create({version:'inherited'}),base);
  rejection(inherited,'INVALID_INPUT','non-plain object');
  const missing={...base};delete missing.foot_corridor_m;rejection(missing,'INVALID_INPUT','missing corridor');
});
it('detached record equals direct unchanged prototype',()=>{
  for(const c of cases){
    const waypoints=c.spec.waypoints as RouteWaypoint[],cfg=c.spec.route_settings as Partial<RouteSettings>;
    const route=new RouteTrajectory(waypoints,cfg),lead=(c.spec.lead_foot??'left') as typeof SIDES[number];
    const p=new WorldFootfallPlan(route,{foot_corridor_m:c.spec.foot_corridor_m as number,lead_foot:lead,mode:'walk'});
    const x=planCivilWorldRoute(c.spec);
    check(equal(p.record(),x.footfalls));
    check(equal((c.spec.sample_times_s as number[]).map(t=>({route:route.at(t),footfall:p.at(t)})),x.samples));
    const original=JSON.stringify(x);
    (x.footfalls.initial.left.position as unknown as number[])[0]=999;
    x.samples[0].footfall.feet.left.anchor=null;
    check(JSON.stringify(planCivilWorldRoute(c.spec))===original);
  }
});


it('independent world corridor, reach, velocity, stationary yaw and reference chord bounds',()=>{
  const xz=(a:readonly number[],b:readonly number[])=>Math.hypot(a[0]-b[0],a[2]-b[2]);
  function corridor(point:readonly number[],way:readonly RouteWaypoint[]){
    let best=Infinity;
    for(let i=0;i+1<way.length;i++){
      const a=way[i],b=way[i+1],dx=b.x-a.x,dz=b.z-a.z;
      const u=Math.max(0,Math.min(1,((point[0]-a.x)*dx+(point[2]-a.z)*dz)/(dx*dx+dz*dz)));
      best=Math.min(best,Math.hypot(point[0]-a.x-u*dx,point[2]-a.z-u*dz));
    }
    return best;
  }
  for(const c of cases){
    const x=planCivilWorldRoute(c.spec),r=x.route,rec=x.footfalls,settings=x.footfall_settings,cfg=r.settings;
    const way=r.waypoints,T=r.duration_s,allowed=settings.foot_corridor_m-settings.foot_margin_m;
    const live={...rec.initial};
    for(const a of Object.values(live))check(corridor(a.position,way)<=allowed+1e-7);
    for(const e of rec.events){
      const a=e.previous,b=e.target,side=e.side,other=side==='left'?'right':'left';
      check(corridor(b.position,way)<=allowed+1e-7);
      check(xz(a.position,b.position)<=settings.max_swing_reach_m+1e-7);
      check(Math.abs(a.yaw_rad-b.yaw_rad)<=settings.max_foot_yaw_rad+1e-7);
      check(xz(live[other].position,b.position)<=settings.max_stance_span_m+1e-7);
      const chord=Math.max(...Array.from({length:101},(_,k)=>corridor(
        a.position.map((v,j)=>v+(b.position[j]-v)*k/100),way)));
      check(chord+xz(a.position,b.position)/200<=allowed+1e-7);
      live[side]=b;
    }
    const times=Array.from({length:101},(_,i)=>i===100?T:T*i/100);
    for(const interval of r.intervals)if(interval.state==='turn')times.push(interval.start_time_s,interval.end_time_s);
    const samples=planCivilWorldRoute({...c.spec,sample_times_s:times}).samples;
    for(const s of samples){
      const rr=s.route,f=s.footfall;
      check(rr.acceleration_mps2>=-cfg.decel_mps2-1e-7&&rr.acceleration_mps2<=cfg.accel_mps2+1e-7);
      check(corridor(rr.position,way)<=cfg.corridor_m+1e-7);
      for(const q of Object.values(f.feet))if(q.state==='stance')
        check(xz(rr.position,q.anchor!.position)<=settings.max_root_reach_m+1e-7);
      if(rr.state==='move'){
        const p=r.centerline.filter(p=>p.start_station_m-1e-7<=rr.distance_m&&rr.distance_m<=p.end_station_m+1e-7);
        check(p.length>0&&rr.speed_mps<=Math.max(...p.map(a=>a.speed_cap_mps))+1e-7);
        for(const a of p)if(a.kind==='arc'){
          check(rr.speed_mps**2/a.radius_m!<=cfg.lateral_accel_mps2+1e-7);
          check(rr.speed_mps/a.radius_m!<=cfg.yaw_rate_rad_s+1e-7);
        }
      }
    }
    for(const interval of r.intervals)if(interval.state==='turn'){
      const a=samples[times.indexOf(interval.start_time_s)].route,b=samples[times.indexOf(interval.end_time_s)].route;
      check(1.5*Math.abs(b.heading_rad-a.heading_rad)/(b.time_s-a.time_s)<=cfg.yaw_rate_rad_s+1e-7);
    }
  }
});
