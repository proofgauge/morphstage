// Isolated deterministic foot-contact/two-bone experiment, not Studio's renderer.
export type V3 = [number, number, number];
export type M3 = [V3, V3, V3];
const FLOOR = 0.012, PERIOD = 1.08, STEP = 0.56, TOE_OFF = 0.60, HEEL_FLAT = 0.10, HEEL_RISE = 0.42, CLEARANCE = 0.045, MAX_KNEE = 150;
const add = (a: V3, b: V3): V3 => [a[0]+b[0], a[1]+b[1], a[2]+b[2]];
const sub = (a: V3, b: V3): V3 => [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
const mul = (a: V3, x: number): V3 => [a[0]*x, a[1]*x, a[2]*x];
const dot = (a: V3, b: V3) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const norm = (v: V3) => Math.hypot(...v);
const cross = (a: V3, b: V3): V3 => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
function unit(v: V3): V3 {
  const n = norm(v);
  if (!Number.isFinite(n) || n <= 1e-9) throw new Error('Degenerate IK direction');
  return mul(v, 1/n);
}
function smooth(t: number) {
  t = clamp(t, 0, 1);
  return t**3 * (10+t*(-15+6*t));
}
function rx(a: number): M3 {
  const c = Math.cos(a), s = Math.sin(a);
  return [[1,0,0],[0,c,-s],[0,s,c]];
}
function transform(r: M3, v: V3): V3 { return [dot(r[0],v), dot(r[1],v), dot(r[2],v)]; }
function align(source: V3, target: V3): M3 {
  const a = unit(source), b = unit(target), d = clamp(dot(a,b),-1,1);
  if (d < -1+1e-8) {
    const basis: V3[] = [[1,0,0],[0,1,0],[0,0,1]];
    const i = a.reduce((best,v,j)=>Math.abs(v)<Math.abs(a[best])?j:best,0);
    const axis = unit(cross(a,basis[i]));
    return axis.map((v,j)=>axis.map((w,k)=>2*v*w-(j===k?1:0))) as unknown as M3;
  }
  const [x,y,z] = cross(a,b), k: M3 = [[0,-z,y],[z,0,-x],[-y,x,0]];
  return k.map((row,i)=>row.map((v,j)=>(i===j?1:0)+v+(row[0]*k[0][j]+row[1]*k[1][j]+row[2]*k[2][j])/(1+d))) as unknown as M3;
}
export function solveTwoBone(hip: V3, ankle: V3, a: number, b: number, pole: V3 = [0,0,1], maxFlex = MAX_KNEE) {
  if (![...hip,...ankle,a,b,maxFlex].every(Number.isFinite)||Math.min(a,b)<=0||maxFlex<=0||maxFlex>=180) throw new Error('Invalid IK geometry or knee range');
  const d = sub(ankle,hip), length = norm(d);
  const minLength = Math.sqrt(Math.max(0,a*a+b*b+2*a*b*Math.cos(maxFlex*Math.PI/180)));
  if (length<minLength-1e-8||length>a+b+1e-8||length<=1e-9) throw new Error('Unreachable ankle target within knee range');
  const axis = mul(d,1/length), plane = unit(sub(pole,mul(axis,dot(pole,axis))));
  const along = (a*a-b*b+length*length)/(2*length), height = Math.sqrt(Math.max(0,a*a-along*along));
  const knee = add(add(hip,mul(axis,along)),mul(plane,height));
  const flex = Math.acos(clamp((length*length-a*a-b*b)/(2*a*b),-1,1))*180/Math.PI;
  if (flex>maxFlex+1e-6) throw new Error('Knee range exceeded');
  return {knee,flex};
}
export interface FootGeometry {
  hip: V3; knee: V3; ankle: V3; toe: V3; heel: V3; forefoot: V3; toeTip: V3; lengths: [number,number]; flat: number;
}
export function footGeometry(hip: V3,knee: V3,ankle: V3,toe: V3,heel: V3,forefoot: V3,toeTip: V3): FootGeometry {
  if ([hip,knee,ankle,toe,heel,forefoot,toeTip].some(v=>v.length!==3||!v.every(Number.isFinite))) throw new Error('Invalid bind landmarks');
  const lengths: [number,number] = [norm(sub(knee,hip)),norm(sub(ankle,knee))];
  if (Math.min(...lengths)<=1e-6||toeTip[2]-heel[2]<=1e-6||toe[2]-ankle[2]<=1e-6) throw new Error('Invalid leg/forward foot landmarks');
  return {hip,knee,ankle,toe,heel,forefoot,toeTip,lengths,flat:Math.atan2(toeTip[1]-heel[1],toeTip[2]-heel[2])};
}
function footPoints(g: FootGeometry,angle: number,toeAngle: number) {
  const r=rx(angle), tr=rx(angle+toeAngle), toe=transform(r,sub(g.toe,g.ankle));
  const points={heel:transform(r,sub(g.heel,g.ankle)),forefoot:transform(r,sub(g.forefoot,g.ankle)),toe:add(toe,transform(tr,sub(g.toeTip,g.toe)))};
  return {r,tr,toe,points};
}
export type Side = 'left'|'right';
export function planFoot(g: FootGeometry,time: number,side: Side,period=PERIOD,step=STEP,floor=FLOOR,clearance=CLEARANCE,toeRollDeg=20) {
  if ((side!=='left'&&side!=='right')||![time,period,step,floor,clearance,toeRollDeg].every(Number.isFinite)||time<0||Math.min(period,step,clearance)<=0||toeRollDeg<=0||toeRollDeg>60) throw new Error('Invalid direct walk time or parameters');
  const offset=side==='left'?0:.5, absolute=time/period+offset, slot=Math.floor(absolute+1e-10), phase=Math.max(0,absolute-slot);
  const neutral=g.flat, flat=footPoints(g,neutral,0).points;
  function stance(cycle: number,u: number) {
    let tilt=0,toeAngle=0,contact:'heel'|'toe'='heel';
    if(u<=HEEL_FLAT) tilt=-12*Math.PI/180*(1-smooth(u/HEEL_FLAT));
    else if(u>=HEEL_RISE) { tilt=toeRollDeg*Math.PI/180*smooth((u-HEEL_RISE)/(TOE_OFF-HEEL_RISE)); toeAngle=-tilt; contact='toe'; }
    const angle=neutral+tilt;
    const shape=footPoints(g,angle,toeAngle);
    const target=add(add(g.ankle,[0,0,2*step*(cycle-offset)+step/2]),flat[contact]);
    target[1]=floor;
    return {ankle:sub(target,shape.points[contact]),angle,toeAngle,contact,target,...shape};
  }
  let ankle:V3, angle:number,toeAngle:number,contact:'heel'|'toe'|null,target:V3|null,shape:ReturnType<typeof footPoints>;
  if(phase<=TOE_OFF+1e-10){
    const r=stance(slot,Math.min(phase,TOE_OFF));
    ({ankle,angle,toeAngle,contact,target}=r);
    shape=r;
  }else{
    const a=stance(slot,TOE_OFF),b=stance(slot+1,0),u=(phase-TOE_OFF)/(1-TOE_OFF),w=smooth(u);
    angle=a.angle+w*(b.angle-a.angle);
    toeAngle=a.toeAngle+w*(b.toeAngle-a.toeAngle);
    shape=footPoints(g,angle,toeAngle);
    ankle=add(a.ankle,mul(sub(b.ankle,a.ankle),w));
    ankle[1]=Math.max(ankle[1],floor-Math.min(...Object.values(shape.points).map(v=>v[1])))+clearance*16*u*u*(1-u)*(1-u);
    contact=null;target=null;
  }
  return {phase,ankle,footRotation:shape.r,toeRotation:shape.tr,toeJoint:add(ankle,shape.toe),contact,target,
          landmarks:{heel:add(ankle,shape.points.heel),forefoot:add(ankle,shape.points.forefoot),toe:add(ankle,shape.points.toe)},footAngle:angle,toeRelativeAngle:toeAngle};
}
export type FootPlan = ReturnType<typeof planFoot>;
export function solveWalkTargets(legs:Record<Side,FootGeometry>,time:number,plans:Record<Side,FootPlan>,ankles:Record<Side,V3>,period=PERIOD,step=STEP) {
  const sides: Side[]=['left','right'];
  if (sides.some(s=>ankles[s].length!==3||!ankles[s].every(Number.isFinite))) throw new Error('Invalid adjusted ankle target');
  const phase=(time/period)%1,root:V3=[-.018*Math.sin(2*Math.PI*phase+Math.PI/6),0,2*step*time/period];
  let lower=-Infinity,upper=Infinity;
  for(const side of sides){
    const g=legs[side],h=add(g.hip,root),ankle=ankles[side],horizontal2=(h[0]-ankle[0])**2+(h[2]-ankle[2])**2;
    const [a,b]=g.lengths,maxD=a+b-.002,minD2=a*a+b*b+2*a*b*Math.cos(MAX_KNEE*Math.PI/180);
    if(horizontal2>maxD**2) throw new Error('Unreachable simultaneous contact: horizontal leg reach');
    lower=Math.max(lower,ankle[1]-h[1]+Math.sqrt(Math.max(0,minD2-horizontal2)));
    upper=Math.min(upper,ankle[1]-h[1]+Math.sqrt(Math.max(0,maxD**2-horizontal2)));
  }
  if(lower>upper) throw new Error('Unreachable simultaneous contact: incompatible hip-height interval');
  root[1]=clamp(-.015+.018*(.5-.5*Math.cos(4*Math.PI*phase)),lower,upper);
  function leg(side:Side){
    const g=legs[side],p=plans[side],hip=add(g.hip,root),ankle=ankles[side],{knee,flex}=solveTwoBone(hip,ankle,...g.lengths),shift=sub(ankle,p.ankle);
    return {...p,ankle,toeJoint:add(p.toeJoint,shift),landmarks:{heel:add(p.landmarks.heel,shift),forefoot:add(p.landmarks.forefoot,shift),toe:add(p.landmarks.toe,shift)},hip,knee,kneeFlex:flex,upperRotation:align(sub(g.knee,g.hip),sub(knee,hip)),lowerRotation:align(sub(g.ankle,g.knee),sub(ankle,knee))};
  }
  return {root,legs:{left:leg('left'),right:leg('right')}};
}

export function solveWalk(legs:Record<Side,FootGeometry>,time:number,period=PERIOD,step=STEP,floor=FLOOR,clearance=CLEARANCE,toeRollDeg=20) {
  const plans={left:planFoot(legs.left,time,'left',period,step,floor,clearance,toeRollDeg),right:planFoot(legs.right,time,'right',period,step,floor,clearance,toeRollDeg)};
  return solveWalkTargets(legs,time,plans,{left:plans.left.ankle,right:plans.right.ankle},period,step);
}
