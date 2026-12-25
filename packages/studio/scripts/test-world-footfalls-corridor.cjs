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
const {WorldFootfallPlan,FootfallPlanError,PolylineCorridor,distanceToPolyline,swingCorridor,xzDistance,EPS}=moduleTS(read('packages/studio/src/motion/worldFootfallsPrototype.ts')+'\nexport {PolylineCorridor,distanceToPolyline,swingCorridor,xzDistance,EPS};',{'./routeTrajectoryPrototype':routeModule});
const fixture=JSON.parse(read('tests/fixtures/world_footfalls_v1.json')),rounded=fixture.cases.find(c=>c.id==='rounded');
const ROUTE={...fixture.route_settings,...rounded.route_settings},FOOT={...fixture.foot_settings,...rounded.foot_settings};
// Appending test-only exports to a memory transpile leaves production exports unchanged.
const assert=(v,label)=>{if(!v)throw new Error(label||'contract');};
function canonical(v){
  if(v===null||typeof v==='string'||typeof v==='boolean')return v;
  if(typeof v==='number')return Math.floor(v*1e7+.5);
  if(Array.isArray(v))return v.map(canonical);
  return Object.fromEntries(Object.keys(v).sort().map(k=>[k,canonical(v[k])]));
}
const digest=v=>crypto.createHash('sha256').update(JSON.stringify(canonical(v))).digest('hex');
function next(x,towards){
  if(x===0)return towards>0?Number.MIN_VALUE:-Number.MIN_VALUE;
  const bytes=new DataView(new ArrayBuffer(8));bytes.setFloat64(0,x);
  const bit=bytes.getBigUint64(0),increase=(towards>0)===(x>0);
  bytes.setBigUint64(0,increase?bit+1n:bit-1n);
  return bytes.getFloat64(0);
}
const near=x=>[next(x,-1),x,next(x,1)];
let rng=0x5eed;
function uniform(a,b){rng=(Math.imul(1664525,rng)+1013904223)>>>0;return a+(b-a)*rng/4294967296;}
const hashes={straight:'d2e55d001b404693e276e6ae833cde07249bb08ea80f80d40c340f7f50924c1c',
stop_restart:'95a7c55a8c9fa7d8a629dc49723af2ca8abc0f50edd789a79d2ce42037672540',
sharp_turn:'6341f73b667d747359f02ad473beec1c8971d96d7482f6bf04e287071680561c',
rounded:'5921cc30e9f7860b2c1881ea4180b18a2349d4bfc4dc7769c57e2640245b576f',
uturn:'5341b188ad2964e22129f9600c08c13d0320bcf2f0dc784cfebbc8bd3120f422',
self_cross:'21ce454a694c69a1777a2ebd5c101f1836163c8eb4b1f3e3981ea330b4e328f2'};
let minimumChecks=0,swingChecks=0,fallbackChecks=0;
for(const c of fixture.cases){
  const route=new RouteTrajectory(c.waypoints,{...fixture.route_settings,...c.route_settings}),
    plan=new WorldFootfallPlan(route,{...fixture.foot_settings,...c.foot_settings}),idx=new PolylineCorridor(route);
  assert(digest({record:plan.record(),samples:Array.from({length:101},(_,i)=>plan.at(route.duration_s*i/100))})===hashes[c.id],'existing hash '+c.id);
  for(let i=0;i<500;i++){
    const p=[uniform(-5,5),0,uniform(-5,5)],margin=uniform(0,.2),val=distanceToPolyline(p,route)+margin;
    for(const limit of [...near(val),uniform(0,8)]){
      assert(idx.within(p,margin,limit)===(val<=limit),'min witness');
      assert(idx.within(p,margin,limit,true)===!(val>limit),'landing witness');minimumChecks+=2;
    }
  }
  for(let i=0;i<150;i++){
    const a=[uniform(-2,4),0,uniform(-2,4)],b=[a[0]+uniform(-1.5,1.5),0,a[2]+uniform(-1.5,1.5)],
      length=xzDistance(a,b),count=Math.max(1,Math.ceil(length/.02));
    let bound=0;
    for(let k=0;k<=count;k++){const u=k/count,p=[a[0]+u*(b[0]-a[0]),0,a[2]+u*(b[2]-a[2])];bound=Math.max(bound,distanceToPolyline(p,route));}
    const allowed=bound+length/(2*count)-EPS;
    for(const limit of [...near(allowed),uniform(.01,1)]){
      assert(swingCorridor(route,a,b,limit,idx)===swingCorridor(route,a,b,limit),'swing minimax');swingChecks++;
    }
  }
  assert(!swingCorridor(route,[0,0,0],[20,0,0],1,idx),'count cap');
  const p=[1e101,0,-1e101],dist=distanceToPolyline(p,route);
  assert(!idx.eligible(p),'fallback eligible');
  for(const limit of near(dist)){
    assert(idx.within(p,0,limit)===(dist<=limit),'fallback point');
    assert(idx.within(p,0,limit,true)===!(dist>limit),'fallback landing');
    assert(swingCorridor(route,p,p,limit,idx)===swingCorridor(route,p,p,limit),'fallback swing');fallbackChecks+=3;
  }
}
for(const c of fixture.reject){
  let error;
  try{new WorldFootfallPlan(new RouteTrajectory(c.waypoints,{...fixture.route_settings,...c.route_settings}),{...fixture.foot_settings,...c.foot_settings});}
  catch(e){error=e;}
  assert(error&&error.message.includes(c.message),'prior refusal '+c.id+': '+String(error));
}
const straight=new RouteTrajectory(fixture.cases[0].waypoints,fixture.route_settings);
class Subclass extends RouteTrajectory{}
const subclass=new Subclass(fixture.cases[0].waypoints,fixture.route_settings),subindex=new PolylineCorridor(subclass);
assert(!subindex.eligible([0,0,0])&&subindex.within([0,0,0],.05,.1),'subclass fallback');
console.log(JSON.stringify({minimumChecks,swingChecks,fallbackChecks,priorHashes:Object.keys(hashes).length,priorRefusals:fixture.reject.length}));
