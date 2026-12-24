/** A fixed continuous material cut for a fitted sport tee; never a collision input. */
import type { GnmAsset } from '../gnm/load';
import type { GarmentLayer } from './build';

type Layer = {layer: GarmentLayer; posed: Float32Array};
interface Plan {
  ext: number[]; donors: number[][]; lowerDonors: number[][]; weights: number[][];
  cuts: [number,number,number][]; displayRows: number[]; indices: Uint32Array;
}
const plans = new WeakMap<GnmAsset, {positions: Float32Array; skin: Uint32Array; top: Int32Array;
  lower: Int32Array; triangles: Uint32Array; plan: Plan}>();

function same(a: ArrayLike<number>, b: ArrayLike<number>) {
  if (a.length !== b.length) return false;
  for (let i=0; i<a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}
const faceKey = (a:number,b:number,c:number) => [a,b,c].sort((u,v)=>u-v).join(':');
const edgeKey = (a:number,b:number) => a<b ? a+':'+b : b+':'+a;

/** Validate consistent manifold incidence and enumerate directed boundary rings. */
function boundaries(faces: number[][]) {
  const edges = new Map<string,{from:number;to:number;count:number}>();
  for (const t of faces) {
    if (new Set(t).size !== 3) throw new Error('Degenerate sport shirt face');
    for (let i=0; i<3; i++) {
      const a=t[i], b=t[(i+1)%3], key=edgeKey(a,b), old=edges.get(key);
      if (!old) edges.set(key,{from:a,to:b,count:1});
      else {
        if (old.count!==1 || old.from!==b || old.to!==a) throw new Error('Invalid sport shirt winding');
        old.count++;
      }
    }
  }
  const next=new Map<number,number>(), targets=new Set<number>();
  for (const {from,to,count} of edges.values()) if (count===1) {
    if (next.has(from)||targets.has(to)) throw new Error('Branched sport shirt boundary');
    next.set(from,to); targets.add(to);
  }
  const pending=new Set(next.keys()), loops:number[][]=[];
  while (pending.size) {
    const start=pending.values().next().value!, loop:number[]=[];
    let row=start;
    while (pending.has(row)) {
      loop.push(row); pending.delete(row);
      const n=next.get(row); if(n===undefined) throw new Error('Open sport shirt boundary'); row=n;
    }
    if(row!==start||loop.length<3) throw new Error('Invalid sport shirt ring');
    loops.push(loop);
  }
  return loops;
}

export function buildContinuousHem(asset:GnmAsset, top:GarmentLayer, lower:GarmentLayer):Plan {
  const ts=top.sources!, bs=lower.sources!, pos=asset.positions;
  const tm=new Map<number,number>(), bm=new Map<number,number>();
  ts.forEach((s,i)=>tm.set(s,i)); bs.forEach((s,i)=>bm.set(s,i));
  const tris:number[][]=[];
  for(let i=0;i<top.indices.length;i+=3) tris.push([top.indices[i],top.indices[i+1],top.indices[i+2]]);
  const loops=boundaries(tris), waists=loops.filter(l=>l.every(i=>bm.has(ts[i])));
  if (waists.length!==1) throw new Error('Expected one supported sport waist opening');
  const waist=new Set(waists[0].map(i=>ts[i]));
  const names=asset.manifest.jointNames, j=asset.jointBind;
  const hip=j[3*names.indexOf('hips')+1], spine=j[3*names.indexOf('spine_1')+1];
  const threshold=hip+.45*(spine-hip);
  const before=new Set(tris.map(t=>faceKey(ts[t[0]],ts[t[1]],ts[t[2]])));
  const patch:number[][]=[]; const raw=asset.parts.skin;
  for(let i=0;i<raw.length;i+=3) {
    const a=raw[i], b=raw[i+1], c=raw[i+2];
    if (!waist.has(a)&&!waist.has(b)&&!waist.has(c)) continue;
    const sides=Number(pos[a*3+1]>=threshold)+Number(pos[b*3+1]>=threshold)+Number(pos[c*3+1]>=threshold);
    if(sides>0&&sides<3&&!before.has(faceKey(a,b,c))) patch.push([a,b,c]);
  }
  const missing=Array.from(new Set(patch.flat().filter(s=>!tm.has(s)))).sort((a,b)=>a-b);
  const overlap=Array.from(ts).filter(s=>bm.has(s)).sort((a,b)=>a-b);
  if (overlap.length<4 || missing.some(s=>!bm.has(s))) throw new Error('Missing lower material support');
  const ext=missing.map(s=>bm.get(s)!);
  const donors:number[][]=[], lowerDonors:number[][]=[], weights:number[][]=[];
  for (const s of missing) {
    const nearest=overlap.map(g=>({g, d:Math.hypot(pos[3*g]-pos[3*s],pos[3*g+1]-pos[3*s+1],pos[3*g+2]-pos[3*s+2])}))
      .sort((a,b)=>a.d-b.d||a.g-b.g).slice(0,4);
    const w=nearest.map(x=>1/(Math.max(1e-8,x.d)**2)); const total=w.reduce((a,b)=>a+b,0);
    donors.push(nearest.map(x=>tm.get(x.g)!)); lowerDonors.push(nearest.map(x=>bm.get(x.g)!));
    weights.push(w.map(v=>v/total));
  }
  const full=[...ts,...missing], index=new Map(full.map((s,i)=>[s,i]));
  // Python's physical source extractor sorts retained source IDs; Studio's
  // uses face traversal order. Canonicalize only this display surface, not
  // either engine's existing physical arrays or material weights.
  const rowOrder=(a:number,b:number) => {
    const group=(i:number) => i<ts.length?0:i<full.length?1:2;
    const ga=group(a),gb=group(b);
    return ga!==gb?ga-gb:ga===2?a-b:full[a]-full[b];
  };
  const fullFaces=[...tris,...patch.map(t=>t.map(s=>index.get(s)!))];
  const cuts:[number,number,number][]=[], records=new Map<string,number>(), faces:number[][]=[];
  for (const tri of fullFaces) {
    const above=tri.map(i=>pos[3*full[i]+1]>=threshold);
    if(above.every(Boolean)) {faces.push(tri);continue;}
    if(!above.some(Boolean)) continue;
    const polygon:number[]=[];
    for (let k=0;k<3;k++) {
      const prev=(k+2)%3, u=tri[prev], v=tri[k];
      if(above[prev]!==above[k]) {
        const [a,b]=rowOrder(u,v)<0?[u,v]:[v,u], key=edgeKey(a,b); let id=records.get(key);
        if(id===undefined) {
          id=full.length+cuts.length;records.set(key,id);
          const y0=pos[3*full[a]+1], y1=pos[3*full[b]+1]; cuts.push([a,b,(threshold-y0)/(y1-y0)]);
        }
        polygon.push(id);
      }
      if(above[k])polygon.push(v);
    }
    for(let k=1;k+1<polygon.length;k++)faces.push([polygon[0],polygon[k],polygon[k+1]]);
  }
  const opening=boundaries(faces);
  if(opening.length!==loops.length || opening.filter(l=>l.every(i=>i>=full.length)).length!==1) {
    throw new Error('The continuous cut did not make one waist opening');
  }
  const displayRows=Array.from(new Set(faces.flat())).sort(rowOrder);
  const compact=new Map(displayRows.map((row,i)=>[row,i]));
  return {ext,donors,lowerDonors,weights,cuts,displayRows,indices:Uint32Array.from(faces.flat(),i=>compact.get(i)!)};
}

export function poseContinuousHem(p:Plan, top:Float32Array, lower:Float32Array) {
  const count=top.length/3+p.ext.length;
  const staging=new Float64Array(3*(count+p.cuts.length));
  staging.set(top);
  p.ext.forEach((source,k)=>{
    for(let c=0;c<3;c++) {
      let difference=0;
      for(let j=0;j<4;j++) difference+=p.weights[k][j]*Math.fround(top[3*p.donors[k][j]+c]-lower[3*p.lowerDonors[k][j]+c]);
      staging[top.length+3*k+c]=lower[3*source+c]+difference;
    }
  });
  p.cuts.forEach(([a,b,mix],k)=>{
    for(let c=0;c<3;c++)staging[3*(count+k)+c]=(1-mix)*staging[3*a+c]+mix*staging[3*b+c];
  });
  const positions=new Float32Array(3*p.displayRows.length);
  p.displayRows.forEach((r,i)=>positions.set(staging.subarray(3*r,3*r+3),3*i));
  return {positions,indices:p.indices};
}

export function sportHemSurface(asset:GnmAsset, preset:string, resolved:Layer[]) {
  if(preset!=='sport_set'||!asset.jointMorphs||!Object.keys(asset.jointMorphs).length) return undefined;
  const top=resolved.find(i=>i.layer.name==='top'), lower=resolved.find(i=>i.layer.name==='bottom');
  if(!top?.layer.sources||!lower?.layer.sources) return undefined;
  let record=plans.get(asset);
  if(!record||record.positions!==asset.positions||record.skin!==asset.parts.skin||
     !same(record.top,top.layer.sources)||!same(record.lower,lower.layer.sources)||!same(record.triangles,top.layer.indices)) {
    const plan=buildContinuousHem(asset,top.layer,lower.layer);
    record={positions:asset.positions,skin:asset.parts.skin,top:top.layer.sources.slice(),
      lower:lower.layer.sources.slice(),triangles:top.layer.indices.slice(),plan};plans.set(asset,record);
  }
  return poseContinuousHem(record.plan,top.posed,lower.posed);
}
