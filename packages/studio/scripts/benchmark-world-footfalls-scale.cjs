// Manual CPU-only benchmark. Run from repository root with existing Studio dev dependencies.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {performance}=require('node:perf_hooks');
const root=process.cwd(),studio=path.join(root,'packages/studio');
const ts=require(path.join(studio,'node_modules/typescript'));
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
function moduleTS(source,imports={}) {
  const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
  const mod={exports:{}};
  new Function('require','module','exports',compiled)(name=>{if(!(name in imports))throw new Error('Unknown module '+name);return imports[name]},mod,mod.exports);
  return mod.exports;
}
const routeModule=moduleTS(read('packages/studio/src/motion/routeTrajectoryPrototype.ts'));
const {RouteTrajectory}=routeModule;
const {WorldFootfallPlan}=moduleTS(read('packages/studio/src/motion/worldFootfallsPrototype.ts'),{'./routeTrajectoryPrototype':routeModule});
const fixture=JSON.parse(read('tests/fixtures/world_footfalls_v1.json')),rounded=fixture.cases.find(c=>c.id==='rounded');
const ROUTE={...fixture.route_settings,...rounded.route_settings},FOOT={...fixture.foot_settings,...rounded.foot_settings};
const SEED=0x5eed;
function waypoints(blocks){
  const segment=(4+.65*(2-Math.PI/2))/2,out=[{x:0,z:0,speed_mps:.8}];let x=0,z=0;
  for(let i=0;i<blocks;i++){
    if(i%2===0)z+=segment;else x+=segment;
    out.push({x,z,speed_mps:.8,round_radius_m:.65});
    if(i%2===0)x+=segment;else z+=segment;
    out.push({x,z,speed_mps:.8,stop:true,hold_s:i%3===0?.25:.125});
  }
  return out;
}
function canonical(v,q=false){
  if(v===null||typeof v==='string'||typeof v==='boolean')return v;
  if(typeof v==='number'){if(!Number.isFinite(v))throw new Error('nonfinite');return q?Math.floor(v*1e7+.5):v;}
  if(Array.isArray(v))return v.map(x=>canonical(x,q));
  return Object.fromEntries(Object.keys(v).sort().map(k=>[k,canonical(v[k],q)]));
}
const digest=(v,q=false)=>crypto.createHash('sha256').update(JSON.stringify(canonical(v,q))).digest('hex');
function times(duration){
  let state=SEED,ticks=Math.round(duration*1000);const result=[0,duration];
  for(let i=0;i<1000;i++){state=(Math.imul(1664525,state)+1013904223)>>>0;result.push((state%ticks)/1000);}
  return result;
}
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const assert=(v,label)=>{if(!v)throw new Error(label||'contract');};
function validate(route,plan,rec,blocks){
  assert(rec.events.length===10*blocks&&rec.total_steps===10*blocks,'exact events');
  assert(route.primitives.length===3*blocks&&route.primitives.filter(p=>p.kind==='arc').length===blocks,'exact primitives');
  assert(Math.abs(route.distance_m-4*blocks)<1e-8,'distance');
  const sole={...rec.initial},c=plan.settings;let prevLand=0,prevSide=null;
  for(const e of rec.events){
    const side=e.side,other=side==='left'?'right':'left';
    assert(side!==prevSide&&e.kind==='move','alternation');assert(eq(e.previous,sole[side]),'anchor continuity');
    assert(e.lift_time_s-prevLand>=c.double_support_s-1e-8,'DS');
    assert(c.min_swing_s-1e-8<=e.land_time_s-e.lift_time_s&&e.land_time_s-e.lift_time_s<=c.max_swing_s+1e-8,'swing');
    assert(Math.abs(route.at(e.land_time_s).distance_m-e.land_distance_m)<=1e-7,'land');
    assert(Math.abs(route.at(e.lift_time_s).distance_m-e.lift_distance_m)<=1e-7,'lift');
    for(const u of [0,.5,.9]){
      const s=plan.at(e.lift_time_s+u*(e.land_time_s-e.lift_time_s)),f=s.feet[side];
      assert(s.support===other&&eq(s.feet[other].anchor,sole[other]),'world support');
      assert(f.state==='swing'&&f.anchor===null&&eq(f.from,e.previous)&&eq(f.target,e.target),'swing contract');
      assert(Math.abs(f.progress-u)<=1e-8,'swing progress');
    }
    const at=plan.at(e.land_time_s);
    assert(at.support==='double'&&eq(at.feet[side].anchor,e.target)&&eq(at.feet[other].anchor,sole[other]),'landing anchors');
    sole[side]=e.target;prevLand=e.land_time_s;prevSide=side;
  }
  const holds=route.timeline.filter(e=>e.state==='hold');assert(holds.length===blocks,'hold count');
  for(const e of holds){
    const v=[e.t0,(e.t0+e.t1)/2,e.t1].map(t=>plan.at(t));
    assert(v.every(x=>x.support==='double'&&eq(x.feet,v[0].feet)&&x.step_phase===v[0].step_phase),'hold anchors');
  }
  assert(eq(plan.at(-1),plan.at(0))&&eq(plan.at(route.duration_s+1),plan.at(route.duration_s)),'clamp');
  return holds.length;
}
const cpu=()=>{const q=process.cpuUsage();return (q.user+q.system)/1e6;};
function run(blocks){
  const points=waypoints(blocks),rss0=process.resourceUsage().maxRSS,w0=performance.now(),c0=cpu(),route=new RouteTrajectory(points,ROUTE),
    w1=performance.now(),c1=cpu(),plan=new WorldFootfallPlan(route,FOOT),
    w2=performance.now(),c2=cpu(),rss2=process.resourceUsage().maxRSS,
    seek=times(route.duration_s),samples=seek.map(t=>plan.at(t)),w3=performance.now(),c3=cpu(),
    rec=plan.record(),holds=validate(route,plan,rec,blocks),parity={record:rec,samples};
  assert(eq(samples,seek.slice().reverse().map(t=>plan.at(t)).reverse()),'reverse seek');
  assert(eq(samples,seek.map(t=>plan.at(t))),'repeat seek');
  return {steps:rec.total_steps,segments:route.primitives.length,holds,distance_m:route.distance_m,duration_s:route.duration_s,
    wall_s:[(w1-w0)/1e3,(w2-w1)/1e3,(w3-w2)/1e3],cpu_s:[c1-c0,c2-c1,c3-c2],
    rss_start_kib:rss0,rss_plan_peak_kib:rss2,rss_end_peak_kib:process.resourceUsage().maxRSS,
    raw_runtime_hash:digest(parity),parity_hash:digest(parity,true),seek_samples:seek.length};
}
const requested=process.env.WORLD_BENCH_BLOCKS?[Number(process.env.WORLD_BENCH_BLOCKS)]:[10,100];
for(const blocks of requested){assert([10,100].includes(blocks),'Expected 10 or 100 blocks');console.log(JSON.stringify(run(blocks)));}
