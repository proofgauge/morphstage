import type { GnmAsset } from '../gnm/load';
import { recomputeNormals } from '../gnm/lbs';
import { BODY_CLEARANCE } from './collide';
import type { GarmentLayer } from './build';
import { sportNeckCutMask } from './sportPattern';

// A fitted binding, not a new garment topology or a reduced collision threshold.
export const COLLAR_TARGET_M = BODY_CLEARANCE + .004;
type Edge = [number, number];
type Entry = [number, number];

function orderedEdge(a: number, b: number): Edge {
  return a < b ? [a,b] : [b,a];
}
function edgeId(a: number,b: number,count: number): number {
  const [lo,hi]=orderedEdge(a,b);return lo*count+hi;
}

/** The single closed boundary that actually borders the neutral head/neck cut. */
export function collarSources(asset: GnmAsset, selected: Uint8Array): Int32Array {
  if(selected.length!==asset.indices.length/3)throw new Error('Sport collar face mask does not match the neutral mesh');
  const cut=sportNeckCutMask(asset),skin=asset.masks.skin,count=asset.positions.length/3;
  const boundaries=new Map<number,{edge:Edge,count:number}>();
  const cutEdges=new Set<number>();
  for(let i=0;i<asset.indices.length;i+=3) {
    const a=asset.indices[i],b=asset.indices[i+1],c=asset.indices[i+2];
    if (!skin[a]||!skin[b]||!skin[c]) continue;
    const edges:Edge[]=[[a,b],[b,c],[c,a]];
    if(selected[i/3]){
      for(const [u,v] of edges){
        const key=edgeId(u,v,count),record=boundaries.get(key);
        if(record) record.count+=1;
        else boundaries.set(key,{edge:orderedEdge(u,v),count:1});
      }
    }else if(cut[a]||cut[b]||cut[c]){
      for(const [u,v] of edges) cutEdges.add(edgeId(u,v,count));
    }
  }
  const graph=new Map<number,Set<number>>();
  let edgeCount=0;
  for(const [key,{edge:[a,b],count:n}] of boundaries){
    if(n!==1||!cutEdges.has(key))continue;
    if(!graph.has(a))graph.set(a,new Set());if(!graph.has(b))graph.set(b,new Set());
    graph.get(a)!.add(b);graph.get(b)!.add(a);edgeCount++;
  }
  const vertices=[...graph.keys()].sort((a,b)=>a-b);
  if(edgeCount<3||vertices.length!==edgeCount||vertices.some(v=>graph.get(v)!.size!==2))return new Int32Array(0);
  const seen=new Set<number>(),todo=[vertices[0]];
  while(todo.length){const i=todo.pop()!;if(!seen.has(i)){seen.add(i);for(const j of graph.get(i)!)if(!seen.has(j))todo.push(j);}}
  return seen.size===vertices.length?Int32Array.from(vertices):new Int32Array(0);
}

export class DistanceQueue {
  private heap: Entry[]=[];
  private before(a:Entry,b:Entry):boolean {return a[0]<b[0]||(a[0]===b[0]&&a[1]<b[1]);}
  get size():number{return this.heap.length;}
  push(entry:Entry):void {
    const h=this.heap;let i=h.length;h.push(entry);
    while(i>0){const p=(i-1)>>1;if(!this.before(h[i],h[p]))break;[h[i],h[p]]=[h[p],h[i]];i=p;}
  }
  pop():Entry {
    const h=this.heap,first=h[0],last=h.pop()!;if(!h.length)return first;h[0]=last;let i=0;
    while(true){const left=2*i+1,right=left+1;let k=i;
      if(left<h.length&&this.before(h[left],h[k]))k=left;
      if(right<h.length&&this.before(h[right],h[k]))k=right;
      if(k===i)break;[h[i],h[k]]=[h[k],h[i]];i=k;
    }
    return first;
  }
}

interface CollarProfile {
  selected:Uint8Array; sources:Int32Array; indices:Uint32Array;
  width:number; blend:Float32Array; normalFaces:Uint32Array;
  positions:Float32Array; bodyIndices:Uint32Array; skinIndex:Uint16Array; skinWeight:Float32Array;
  skin:Uint8Array; head:Uint8Array;
}
const neutralProfiles=new WeakMap<GnmAsset,CollarProfile>();
function normalsForBand(asset:GnmAsset,src:Int32Array,blend:Float32Array):Uint32Array{
  const used=new Uint8Array(asset.positions.length/3);
  src.forEach((s,i)=>{if(blend[i]>0)used[s]=1;});
  const out:number[]=[];
  // Original order preserves full-mesh normal accumulation for the fitted sources.
  for(let i=0;i<asset.indices.length;i+=3){const a=asset.indices[i],b=asset.indices[i+1],c=asset.indices[i+2];
    if(used[a]||used[b]||used[c])out.push(a,b,c);
  }
  return Uint32Array.from(out);
}
function sameArray(a: ArrayLike<number>,b:ArrayLike<number>):boolean{
  if(a.length!==b.length)return false;for(let i=0;i<a.length;i++)if(a[i]!==b[i])return false;return true;
}

/** A stable geodesic falloff, cached only for the same immutable neutral asset,
 * selected face mask, exact material sources/indices and physical width.
 */
export function collarBlend(asset:GnmAsset,layer:GarmentLayer,selected:Uint8Array,width:number):Float32Array {
  const src=layer.sources;if(!src||!(width>0))return new Float32Array(layer.positions.length/3);
  const previous=neutralProfiles.get(asset);
  if(previous&&previous.width===width&&previous.positions===asset.positions&&previous.bodyIndices===asset.indices
    &&previous.skinIndex===asset.skinIndex&&previous.skinWeight===asset.skinWeight
    &&previous.skin===asset.masks.skin&&previous.head===asset.masks.head
    &&sameArray(previous.selected,selected)&&sameArray(previous.sources,src)&&sameArray(previous.indices,layer.indices)) {
    return previous.blend.slice();
  }
  const seeds=collarSources(asset,selected),lookup=new Map<number,number>();
  src.forEach((s,i)=>lookup.set(s,i));
  const blend=new Float32Array(src.length);
  if(!seeds.length||seeds.some(s=>!lookup.has(s)))return blend;
  const adj:Entry[][]=Array.from({length:src.length},()=>[]),seenEdges=new Set<number>();
  for(let i=0;i<layer.indices.length;i+=3){
    const a=layer.indices[i],b=layer.indices[i+1],c=layer.indices[i+2];
    for(const [u,v] of [[a,b],[b,c],[c,a]] as Edge[]){
      const key=edgeId(u,v,src.length);if(seenEdges.has(key))continue;seenEdges.add(key);
      const p=3*src[u],q=3*src[v];
      const d=Math.hypot(asset.positions[p]-asset.positions[q],asset.positions[p+1]-asset.positions[q+1],asset.positions[p+2]-asset.positions[q+2]);
      adj[u].push([d,v]);adj[v].push([d,u]);
    }
  }
  const distance=new Float64Array(src.length);distance.fill(Infinity);
  const queue=new DistanceQueue();
  for(const seed of seeds){const i=lookup.get(seed)!;distance[i]=0;queue.push([0,i]);}
  while(queue.size>0){const [d,a]=queue.pop();if(d!==distance[a]||d>=width)continue;
    for(const [step,b] of adj[a]){const nd=d+step;if(nd<width&&nd<distance[b]){distance[b]=nd;queue.push([nd,b]);}}
  }
  for(let i=0;i<blend.length;i++){const u=Math.min(distance[i]/width,1);blend[i]=1-u*u*(3-2*u);}
  // Loader assets are treated as immutable; keep only the last profile per asset.
  if(asset.manifest.schema==='morphstage.gnm.v1') neutralProfiles.set(asset,{width,selected:selected.slice(),sources:src.slice(),indices:layer.indices.slice(),blend:blend.slice(),normalFaces:normalsForBand(asset,src,blend),
    positions:asset.positions,bodyIndices:asset.indices,skinIndex:asset.skinIndex,skinWeight:asset.skinWeight,skin:asset.masks.skin,head:asset.masks.head});
  return blend;
}

/** Taper shell ease and folds near the anatomical opening, without moving
 * the skin or changing the existing source mapping. The bisector provides
 * clearance against both the authored and actual morphed surface normals.
 */
export function fitSportCollar(asset:GnmAsset,rest:Float32Array,layer:GarmentLayer,selected:Uint8Array,offset:number):Float32Array {
  const blend=collarBlend(asset,layer,selected,2*offset),src=layer.sources;
  if(!src||!blend.some(w=>w>0))return layer.positions;
  const profile=neutralProfiles.get(asset);
  const normalFaces=profile?.normalFaces??normalsForBand(asset,src,blend);
  const geom=recomputeNormals(rest,normalFaces),out=layer.positions.slice();
  for(let i=0;i<blend.length;i++){
    const a=blend[i];if(!(a>0))continue;
    const k=3*src[i],p=3*i;
    const body=[rest[k],rest[k+1],rest[k+2]],orig=[layer.positions[p],layer.positions[p+1],layer.positions[p+2]];
    const n=[asset.normals[k],asset.normals[k+1],asset.normals[k+2]],g=[geom[k],geom[k+1],geom[k+2]];
    const ln=Math.hypot(...n),lg=Math.hypot(...g);if(ln<=1e-8||lg<=1e-8)continue;
    for(let j=0;j<3;j++){n[j]/=ln;g[j]/=lg;}
    const cosine=n.reduce((sum,v,j)=>sum+v*g[j],0);if(cosine<.5)continue;
    const dir=n.map((v,j)=>v+g[j]),ld=Math.hypot(...dir);if(!(ld>1e-10))continue;
    for(let j=0;j<3;j++)dir[j]/=ld;
    const agree=Math.min(n.reduce((sum,v,j)=>sum+v*dir[j],0),g.reduce((sum,v,j)=>sum+v*dir[j],0));
    const length=COLLAR_TARGET_M/Math.max(agree,1e-10);
    if(!(length<Math.hypot(...orig.map((v,j)=>v-body[j]))))continue;
    for(let j=0;j<3;j++)out[p+j]=(1-a)*orig[j]+a*(body[j]+dir[j]*length);
  }
  return out;
}
