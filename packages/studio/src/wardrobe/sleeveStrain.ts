/** Stateless, bounded local fitting for the business upper-arm shell. */
const PASSES = 10, STEP = 0.002, LIMIT = 0.020, BAND = 0.03, EPS = 1e-5, MOVED = 1e-7;
type Point = [number, number, number];
type Points = Float32Array | Float64Array;
const pt = (p: Points, i: number): Point => [p[3*i], p[3*i+1], p[3*i+2]];
const sub = (a: Point, b: Point): Point => [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
const dot = (a: Point, b: Point): number => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const norm = (a: Point): number => Math.hypot(...a);
const dist = (a: Point, b: Point): number => norm(sub(a,b));
const cross = (a: Point, b: Point): Point => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
const clamp = (v: number, lo: number, hi: number): number => Math.max(lo, Math.min(hi,v));
const smooth = (v: number): number => { const t=clamp(v,0,1); return t*t*(3-2*t); };
const cap = (v: Point, lim: number): Point => { const f=Math.min(1,lim/Math.max(norm(v),1e-12)); return [v[0]*f,v[1]*f,v[2]*f]; };

export function raisedUpperArmMobility(
  skinIndex: Uint16Array, skinWeight: Float32Array, joints?: Float32Array, names?: string[],
): Float64Array {
  const mobility = new Float64Array(skinIndex.length/4);
  if (!joints || !names) return mobility;
  const neck=names.indexOf('neck'), hips=names.indexOf('hips');
  if (neck<0 || hips<0) return mobility;
  const torso=sub(pt(joints,neck),pt(joints,hips)), torsoLength=norm(torso);
  if (!Number.isFinite(torsoLength) || torsoLength<1e-8) return mobility;
  for (const side of ['left','right']) {
    const shoulder=names.indexOf(`${side}_shoulder`), arm=names.indexOf(`${side}_arm`), elbow=names.indexOf(`${side}_elbow`);
    if (shoulder<0 || arm<0 || elbow<0) continue;
    const span=sub(pt(joints,elbow),pt(joints,arm)), length=norm(span);
    if (!Number.isFinite(length) || length<1e-8) continue;
    const elevation=Math.acos(clamp(-dot(torso,span)/(torsoLength*length),-1,1))*180/Math.PI;
    const raised=smooth((elevation-90)/30);
    if (raised<=0) continue;
    for (let i=0;i<mobility.length;i+=1) {
      let weight=0;
      for (let k=0;k<4;k+=1) if (skinIndex[4*i+k]===shoulder || skinIndex[4*i+k]===arm) weight+=skinWeight[4*i+k];
      mobility[i]=Math.max(mobility[i],raised*smooth((weight-0.5)/0.5));
    }
  }
  return mobility;
}

function uniqueEdges(indices: Uint32Array, mobility: Float64Array): [number,number][] {
  const edges=new Map<string,[number,number]>();
  for (let i=0;i<indices.length;i+=3) {
    for (const [a,b] of [[indices[i],indices[i+1]],[indices[i+1],indices[i+2]],[indices[i+2],indices[i]]]) {
      if (a===b || (mobility[a]===0 && mobility[b]===0)) continue;
      const lo=Math.min(a,b), hi=Math.max(a,b);
      edges.set(`${lo}:${hi}`,[lo,hi]);
    }
  }
  return Array.from(edges.values()).sort((a,b)=>a[0]-b[0] || a[1]-b[1]);
}

/**
 * The pre-collision posed edge lengths are the reference, not bind lengths or
 * a single diagnostic path. All accepted changes preserve the old safety
 * baseline; failure to find a guarded improvement returns that baseline.
 */
export function relaxSleeveStrain(
  reference: Float32Array, baseline: Float32Array, indices: Uint32Array, mobility: Float64Array,
  vertexOk: (index: number, old: Point, next: Point) => boolean,
  sampleOk: (old: Point, next: Point) => boolean,
): Float32Array {
  if (!indices.length || !mobility.some(v=>v>0) || !baseline.every(Number.isFinite) || !reference.every(Number.isFinite)) return baseline;
  const old=Float64Array.from(baseline), ref=Float64Array.from(reference), current=old.slice();
  const edges=uniqueEdges(indices,mobility).map(([a,b])=>{
    const target=dist(pt(ref,a),pt(ref,b)), prior=dist(pt(old,a),pt(old,b));
    const low=target*(1-BAND), high=target*(1+BAND);
    return {a,b,target,low,high,safeLow:Math.min(prior,low),safeHigh:Math.max(prior,high),denom:Math.max(mobility[a]+mobility[b],1e-12)};
  });
  for (let pass=0;pass<PASSES;pass+=1) {
    const push=new Float64Array(old.length), count=new Float64Array(mobility.length);
    for (const {a,b,target,low,high,denom} of edges) {
      const vector=sub(pt(current,b),pt(current,a)), length=norm(vector);
      const error=length-clamp(length,low,high);
      if (Math.abs(error)<=1e-8 || target<=1e-8 || length<=1e-8) continue;
      const amount=0.6*error/Math.max(length,1e-12);
      for (let k=0;k<3;k+=1) {
        push[3*a+k]+=vector[k]*amount*mobility[a]/denom;
        push[3*b+k]-=vector[k]*amount*mobility[b]/denom;
      }
      count[a]+=1; count[b]+=1;
    }
    for (let i=0;i<mobility.length;i+=1) {
      const delta: Point=[0,0,0];
      for (let k=0;k<3;k+=1) {
        const at=3*i+k;
        delta[k]=push[at]/Math.max(count[i],1)+(ref[at]-current[at])*0.12*mobility[i];
      }
      const d=cap(delta,STEP);
      for (let k=0;k<3;k+=1) current[3*i+k]+=d[k];
      const bounded=cap(sub(pt(current,i),pt(old,i)),LIMIT);
      for (let k=0;k<3;k+=1) current[3*i+k]=old[3*i+k]+bounded[k];
    }
  }
  const objective=(points: Points): number=>{
    let energy=0;
    for (const {a,b,low,high} of edges) {
      const length=dist(pt(points,a),pt(points,b)), error=length-clamp(length,low,high);
      energy+=error*error;
    }
    for (let i=0;i<mobility.length;i+=1) if (mobility[i]>0) {
      const delta=sub(pt(points,i),pt(ref,i));
      energy+=0.1*dot(delta,delta);
    }
    return energy;
  };
  const baselineEnergy=objective(old);
  const revert=(out: Float32Array, i: number)=>{ out[3*i]=old[3*i]; out[3*i+1]=old[3*i+1]; out[3*i+2]=old[3*i+2]; };
  const mid=(a: Point,b: Point): Point=>[(a[0]+b[0])*0.5,(a[1]+b[1])*0.5,(a[2]+b[2])*0.5];
  const center=(a: Point,b: Point,c: Point): Point=>[(a[0]+b[0]+c[0])/3,(a[1]+b[1]+c[1])/3,(a[2]+b[2]+c[2])/3];
  for (const scale of [1,0.5,0.25,0.125]) {
    // Safety is checked on the actual Float32 result, not a double-precision
    // proposal that could round through a boundary on delivery.
    const out=Float32Array.from(old,(v,k)=>v+scale*(current[k]-v));
    for (let i=0;i<mobility.length;i+=1) if (dist(pt(old,i),pt(out,i))>MOVED && !vertexOk(i,pt(old,i),pt(out,i))) revert(out,i);
    for (let pass=0;pass<8;pass+=1) {
      const moved=mobility.map((_v,i)=>dist(pt(old,i),pt(out,i))>MOVED?1:0);
      if (!moved.some(v=>v!==0)) break;
      const rejected=new Set<number>();
      for (const {a,b,safeLow,safeHigh} of edges) {
        const length=dist(pt(out,a),pt(out,b));
        if (length<safeLow-EPS || length>safeHigh+EPS) {
          if (moved[a]) rejected.add(a);
          if (moved[b]) rejected.add(b);
        }
      }
      if (rejected.size) {
        for (const i of rejected) revert(out,i);
        continue;
      }
      for (let t=0;t<indices.length;t+=3) {
        const ids=[indices[t],indices[t+1],indices[t+2]];
        if (!ids.some(i=>moved[i])) continue;
        const [a,b,c]=ids.map(i=>pt(old,i)), [x,y,z]=ids.map(i=>pt(out,i));
        const oldCross=cross(sub(b,a),sub(c,a)), newCross=cross(sub(y,x),sub(z,x));
        const oldArea=norm(oldCross);
        if (oldArea>1e-10 && (dot(oldCross,newCross)<=0 || norm(newCross)<oldArea*0.5)) {
          for (const i of ids) rejected.add(i);
          continue;
        }
        const samples: [Point,Point][]=[
          [center(a,b,c),center(x,y,z)],[mid(a,b),mid(x,y)],[mid(b,c),mid(y,z)],[mid(c,a),mid(z,x)],
        ];
        if (samples.some(([before,after])=>dist(before,after)>MOVED && !sampleOk(before,after))) for (const i of ids) rejected.add(i);
      }
      if (rejected.size) {
        for (const i of rejected) revert(out,i);
        continue;
      }
      if (objective(out)<baselineEnergy-1e-12) return out;
      break;
    }
  }
  return baseline;
}
